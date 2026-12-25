"""gui/widgets.py — Small building blocks of the HUD: metric bars, the activity log, file drop, camera preview.

Split out of ui.py in Mark LVII; behaviour unchanged."""
from __future__ import annotations

import json
import math
import os
import platform
import random
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil

from PyQt6.QtCore import (
    QEvent,
    QEasingCurve, QLineF, QMimeData, QObject, QParallelAnimationGroup, QPointF,
    QPoint, QPropertyAnimation, QRect, QRectF, QSize, QSizeF, Qt, QTimer,
    QUrl, pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush, QColor, QConicalGradient, QCursor, QDragEnterEvent, QDropEvent, QFont,
    QFontDatabase, QKeySequence, QLinearGradient, QMovie, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient, QRegion, QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMenu, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QGraphicsScene, QGraphicsView, QGraphicsPixmapItem,
    QStackedWidget, QTextEdit, QVBoxLayout, QWidget, QProgressBar, QSlider,
)

from gui.theme import (
    ASSETS_DIR,
    C,
    LOGO_IMAGE_EXTS,
    LOGO_LABEL,
    _OS,
    qcol,
    resolve_logo_path,
)

try:
    from PyQt6.QtSvg import QSvgRenderer
except Exception:      # pragma: no cover — SVG is optional, raster still works
    QSvgRenderer = None

from collections import deque

from PyQt6.QtGui import QPolygonF, QTextBlockFormat, QTextCharFormat

from gui.style import (CORNER_R, blend, btn_css, chamfer, hud_font, px_font, scroll_css, with_alpha)


class MetricBar(QWidget):

    def __init__(self, label: str, color: str = C.PRI, parent=None):
        super().__init__(parent)
        self._label = label
        self._color = color
        self._value = 0.0
        self._text  = "--"
        self.setFixedHeight(38)
        self.setMinimumWidth(80)

    def set_value(self, pct: float, text: str):
        v = max(0.0, min(100.0, pct))
        if v == self._value and text == self._text:
            return
        self._value = v
        self._text  = text
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()

        p.setBrush(QBrush(qcol(C.PANEL2)))
        p.setPen(QPen(qcol(C.BORDER_A), 1))
        p.drawRoundedRect(QRectF(1, 1, W - 2, H - 2), 4, 4)

        bar_h   = 4
        bar_y   = H - bar_h - 5
        bar_w   = W - 12
        bar_x   = 6
        fill_w  = int(bar_w * self._value / 100)

        p.setBrush(QBrush(qcol(C.BAR_BG)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 2, 2)

        if self._value > 85:
            bar_col = qcol(C.RED)
        elif self._value > 65:
            bar_col = qcol(C.ACC)
        else:
            bar_col = qcol(self._color)

        if fill_w > 0:
            p.setBrush(QBrush(bar_col))
            p.drawRoundedRect(QRectF(bar_x, bar_y, fill_w, bar_h), 2, 2)

        p.setFont(hud_font(7, QFont.Weight.Bold))
        p.setPen(QPen(qcol(C.TEXT_DIM), 1))
        p.drawText(QRectF(8, 5, 50, 14), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._label)

        p.setFont(hud_font(9, QFont.Weight.Bold))
        p.setPen(QPen(bar_col if self._text != "--" else qcol(C.TEXT_DIM), 1))
        p.drawText(QRectF(0, 4, W - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, self._text)

        p.end()


class _ChatBubble(QLabel):
    """One message in the chat stream, drawn as a rounded glass bubble.

    The fill reads LOOK.glass / LOOK.glow and the palette at paint time, so
    the appearance sliders and the live colour change repaint it for free;
    the text colour is a palette hex in the stylesheet, which the live
    re-theme replaces like everywhere else."""

    def __init__(self, tag: str, parent=None):
        super().__init__(parent)
        self._tag = tag
        self.setWordWrap(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.setFont(px_font(13))
        self.setContentsMargins(12, 8, 12, 8)
        colour = {"you": C.WHITE, "ai": C.TEXT, "err": C.RED,
                  "file": C.TEXT, "sys": C.TEXT_MED}.get(tag, C.TEXT)
        self.setStyleSheet(f"color: {colour}; background: transparent;")

    def setText(self, text):
        # A no-op setText still invalidates the label's geometry and wakes
        # the whole chat layout — skip it while the stream repeats a prefix.
        if text == self.text():
            return
        super().setText(text)

    def paintEvent(self, e):
        p = QPainter(self)
        if p.isActive():
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            from gui.look import LOOK
            ga, gl = LOOK.glass, LOOK.glow
            path = QPainterPath()
            path.addRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1),
                                12.0, 12.0)
            if self._tag == "you":
                p.fillPath(path, with_alpha(C.PRI, min(0.30, 0.10 + 0.10 * ga)))
                edge = with_alpha(C.PRI, 0.55)
            elif self._tag == "err":
                p.fillPath(path, with_alpha(C.RED, 0.10))
                edge = with_alpha(C.RED, 0.50)
            elif self._tag == "file":
                p.fillPath(path, with_alpha(C.GREEN, 0.07))
                edge = with_alpha(C.GREEN_D, 0.55)
            elif self._tag == "sys":
                p.fillPath(path, with_alpha(C.BG, min(0.85, 0.30 + 0.30 * ga)))
                edge = with_alpha(C.PRI, 0.12)
            else:                                   # the assistant
                p.fillPath(path, with_alpha(C.BG, min(0.92, 0.40 + 0.35 * ga)))
                p.fillPath(path, with_alpha(C.PRI, min(0.08, 0.035 * gl)))
                edge = with_alpha(C.PRI, 0.25)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(edge, 1))
            p.drawPath(path)
            p.end()
        super().paintEvent(e)


class _ChatMessage(QWidget):
    """A meta line (speaker · time) above one bubble. The user's messages
    sit on the right, the assistant's and the system's on the left."""

    def __init__(self, tag: str, label: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self.tag = tag
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        meta = QLabel(f"{label}  ·  {time.strftime('%H:%M:%S')}")
        meta.setFont(px_font(9, QFont.Weight.DemiBold, spacing=1.4))
        col = {"you": C.WHITE, "ai": C.PRI, "err": C.RED,
               "file": C.GREEN}.get(tag, C.TEXT_DIM)
        meta.setStyleSheet(f"color: {col}; background: transparent;")
        right = tag == "you"
        meta.setAlignment(Qt.AlignmentFlag.AlignRight if right
                          else Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(meta)
        self.bubble = _ChatBubble(tag)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        if right:
            row.addStretch(1)
            row.addWidget(self.bubble)
        else:
            row.addWidget(self.bubble)
            row.addStretch(1)
        lay.addLayout(row)


class LogWidget(QWidget):
    """The conversational chat stream: modern glass bubbles instead of the
    old flat transcript. Keeps the transcript's whole public surface —
    thread-safe append_log(), the typing effect, `_ai_name_lc` and the same
    speaker/tag splitting — so every caller keeps working unchanged."""

    _sig = pyqtSignal(str)
    _TAGS = {"sys": "SYS", "err": "ERR", "file": "FILE", "quiz": "KUIS"}
    _MAX_MESSAGES = 240
    # The typing effect advances in small batches on a calm tick instead of
    # one character every 6 ms: the same reading speed, a fraction of the
    # layout passes, so the stream grows smoothly instead of vibrating.
    _TYPE_INTERVAL_MS = 30
    _SCROLL_GLIDE_MS = 140
    # One short re-check after each scroll: word-wrapped bubbles can grow a
    # second time when the layout settles (height-for-width), and the final
    # maximum only exists then.
    _SCROLL_SETTLE_MS = 60
    # Auto-follow re-engages when the reader is this close to the bottom,
    # not only when they sit on the exact last pixel.
    _NEAR_BOTTOM_PX = 28

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }" + scroll_css())
        self._scroll.viewport().setStyleSheet("background: transparent;")
        self._body = QWidget()
        self._body.setStyleSheet("background: transparent;")
        self._bl = QVBoxLayout(self._body)
        self._bl.setContentsMargins(2, 2, 8, 2)
        self._bl.setSpacing(8)
        self._bl.addStretch(1)
        self._scroll.setWidget(self._body)
        lay.addWidget(self._scroll)

        self._messages: list[_ChatMessage] = []
        self._queue: list[str] = []
        self._typing  = False
        self._text    = ""
        self._pos     = 0
        self._tag     = "sys"
        self._ai_name_lc = "latoel nexus"
        self._cap_w   = -1
        self._tmr = QTimer(self)
        self._tmr.timeout.connect(self._step)
        self._sig.connect(self._enqueue)

        # Auto-scroll: follow the bottom while the reader stays there. The
        # glide animates the scrollbar towards the new maximum AFTER the
        # layout reports it (rangeChanged), so it never aims at a stale
        # bottom; any hands-on scroll cancels it and pauses the following
        # until the reader returns to the bottom themselves.
        bar = self._scroll.verticalScrollBar()
        self._follow_bottom  = True
        self._auto_moving    = False
        self._scroll_pending = False
        self._settle_pending = False
        self._glide = QPropertyAnimation(bar, b"value", self)
        self._glide.setDuration(self._SCROLL_GLIDE_MS)
        self._glide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._glide.finished.connect(self._glide_done)
        bar.rangeChanged.connect(self._on_range_changed)
        bar.valueChanged.connect(self._on_bar_value)
        bar.actionTriggered.connect(self._on_bar_action)
        bar.sliderPressed.connect(self._on_slider_pressed)
        bar.sliderReleased.connect(self._on_slider_released)

    def append_log(self, text: str):
        # Raw WhatsApp Bridge logs belong inside the WA Bridge panel, never in chat.
        tl = str(text or "").lower()
        if "[wa-bridge]" in tl:
            return
        self._sig.emit(text)

    def _enqueue(self, text: str):
        self._queue.append(text)
        if not self._typing:
            self._next()

    def _split(self, text: str) -> tuple[str, str, str]:
        head, sep, rest = text.partition(":")
        tl = text.lower()
        if tl.startswith("you:") or tl.startswith("anda:"):
            return "you", "ANDA", rest.strip()
        if sep and tl.startswith(f"{self._ai_name_lc}:"):
            return "ai", head.strip().upper(), rest.strip()
        key = head.strip().lower()
        if sep and key in self._TAGS:
            tag = key if key in ("err", "file") else "sys"
            return tag, self._TAGS[key], rest.strip()
        return ("err" if key in ("err", "error") else "sys"), "SYS", text.strip()

    def _next(self):
        if not self._queue:
            self._typing = False
            return
        self._typing = True
        tag, label, words = self._split(self._queue.pop(0))
        if tag == "you":
            # The reader just spoke: their own message must be visible even
            # if they had scrolled up to re-read something earlier.
            self._follow_bottom = True
        self._tag, self._text, self._pos = tag, words, 0
        msg = _ChatMessage(tag, label)
        msg.bubble.setMaximumWidth(self._bubble_cap())
        self._bl.insertWidget(self._bl.count() - 1, msg)
        self._messages.append(msg)
        while len(self._messages) > self._MAX_MESSAGES:
            old = self._messages.pop(0)
            self._bl.removeWidget(old)
            old.deleteLater()
        self._request_scroll()
        from gui.look import LOOK
        if LOOK.motion <= 0:
            self._pos = len(self._text)
            msg.bubble.setText(self._text)
            self._request_scroll()
            QTimer.singleShot(0, self._next)
            return
        self._tmr.start(self._TYPE_INTERVAL_MS)

    def _step(self):
        if self._pos < len(self._text):
            # A few characters per tick reads at the old 1-char/6 ms pace
            # (~166 chars/s) but relayouts the stream ~5× less often; long
            # replies scale up so the queue never falls far behind speech.
            step = max(5, len(self._text) // 240)
            self._pos = min(len(self._text), self._pos + step)
            if self._messages:
                self._messages[-1].bubble.setText(self._text[:self._pos])
            # No scroll here: rangeChanged fires once the layout has the
            # bubble's new height, and _on_range_changed glides down to it.
        else:
            self._tmr.stop()
            # The stream just finished: make sure the very last line is on
            # screen even if the final height landed after the last glide.
            self._request_scroll()
            QTimer.singleShot(20, self._next)

    # --- smooth auto-scroll -------------------------------------------------

    def resume_bottom(self):
        """Qt thread: re-engage auto-follow and glide to the newest message.

        Called when the reader sends a message — their own words must be on
        screen even if they had scrolled up to re-read something."""
        self._follow_bottom = True
        self._request_scroll()

    def _request_scroll(self):
        """One coalesced scroll per event-loop turn, never one per character."""
        if self._scroll_pending or not self._follow_bottom:
            return
        self._scroll_pending = True
        QTimer.singleShot(0, self._scroll_bottom)

    def _scroll_bottom(self):
        self._scroll_pending = False
        self._aim_bottom()
        # Word-wrapped bubbles can grow again when the layout settles, so
        # re-check once shortly after — coalesced, never a timer per tick.
        if self._follow_bottom and not self._settle_pending:
            self._settle_pending = True
            QTimer.singleShot(self._SCROLL_SETTLE_MS, self._scroll_settle)

    def _scroll_settle(self):
        self._settle_pending = False
        self._aim_bottom()

    def _aim_bottom(self):
        if not self._follow_bottom:
            return
        # Force the pending layout passes NOW so maximum() already includes
        # the new bubble's height; aiming at a stale maximum is how the
        # stream ended up parked one message above the newest one.
        self._bl.activate()
        scroll_lay = self._scroll.layout()
        if scroll_lay is not None:
            scroll_lay.activate()
        bar = self._scroll.verticalScrollBar()
        target = bar.maximum()
        if target <= bar.value():
            return
        if target - bar.value() <= 2:
            self._auto_moving = True
            bar.setValue(target)
            self._auto_moving = False
            return
        # Retarget from wherever the glide is now: position stays continuous,
        # so repeated updates read as one smooth drift, not a staircase.
        self._glide.stop()
        self._auto_moving = True
        self._glide.setStartValue(bar.value())
        self._glide.setEndValue(target)
        self._glide.start()

    def _glide_done(self):
        self._auto_moving = False
        bar = self._scroll.verticalScrollBar()
        self._follow_bottom = bar.value() >= bar.maximum() - self._NEAR_BOTTOM_PX

    def _on_range_changed(self, _mn, _mx):
        # The layout just grew (or trimmed): the maximum is fresh, so this is
        # the one moment where scrolling to it cannot lag behind the text.
        if self._follow_bottom:
            self._request_scroll()

    def _on_bar_value(self, value):
        if self._auto_moving:
            return
        bar = self._scroll.verticalScrollBar()
        self._follow_bottom = value >= bar.maximum() - self._NEAR_BOTTOM_PX

    def _on_bar_action(self, _action):
        # Wheel, keys, page clicks: hand control to the reader immediately.
        self._glide.stop()
        self._auto_moving = False

    def _on_slider_pressed(self):
        self._glide.stop()
        self._auto_moving = False
        self._follow_bottom = False

    def _on_slider_released(self):
        bar = self._scroll.verticalScrollBar()
        self._follow_bottom = bar.value() >= bar.maximum() - self._NEAR_BOTTOM_PX

    # --- bubble widths --------------------------------------------------------

    def _bubble_cap(self) -> int:
        w = max(160, int(self._scroll.viewport().width() * 0.86))
        self._cap_w = w
        return w

    def _cap_widths(self):
        # setMaximumWidth invalidates a widget's layout even when the value
        # is unchanged — only touch the bubbles when the cap really moved.
        w = max(160, int(self._scroll.viewport().width() * 0.86))
        if w == self._cap_w:
            return
        self._cap_w = w
        for m in self._messages:
            m.bubble.setMaximumWidth(w)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._cap_widths()
        # Re-capped bubbles change height; follow the bottom through it.
        self._request_scroll()


_FILE_ICONS = {
    "image":   ("🖼", "#00d4ff"), "video":   ("🎬", "#ff6b00"),
    "audio":   ("🎵", "#cc44ff"), "pdf":     ("📄", "#ff4444"),
    "word":    ("📝", "#4488ff"), "excel":   ("📊", "#44bb44"),
    "code":    ("💻", "#ffcc00"), "archive": ("📦", "#ff8844"),
    "pptx":    ("📊", "#ff6622"), "text":    ("📃", "#aaaaaa"),
    "data":    ("🔧", "#88ddff"), "unknown": ("📎", "#888888"),
    "folder":  ("📁", "#ffcc00"),
}
_EXT_TO_CAT = {
    **dict.fromkeys(["jpg","jpeg","png","gif","webp","bmp","tiff","svg","ico"], "image"),
    **dict.fromkeys(["mp4","avi","mov","mkv","wmv","flv","webm","m4v"],         "video"),
    **dict.fromkeys(["mp3","wav","ogg","m4a","aac","flac","wma","opus"],        "audio"),
    **dict.fromkeys(["pdf"],                                                     "pdf"),
    **dict.fromkeys(["doc","docx"],                                              "word"),
    **dict.fromkeys(["xls","xlsx","ods"],                                        "excel"),
    **dict.fromkeys(["ppt","pptx"],                                              "pptx"),
    **dict.fromkeys(["py","js","ts","jsx","tsx","html","css","java","c","cpp",
                     "cs","go","rs","rb","php","swift","kt","sh","sql","lua"],   "code"),
    **dict.fromkeys(["zip","rar","tar","gz","7z","bz2","xz"],                   "archive"),
    **dict.fromkeys(["txt","md","rst","log"],                                    "text"),
    **dict.fromkeys(["csv","tsv","json","xml"],                                  "data"),
}

def _file_category(path: Path) -> str:
    if path.is_dir():
        return "folder"
    return _EXT_TO_CAT.get(path.suffix.lower().lstrip("."), "unknown")

def _fmt_size(size: int) -> str:
    if   size < 1024:    return f"{size} B"
    elif size < 1024**2: return f"{size/1024:.1f} KB"
    elif size < 1024**3: return f"{size/1024**2:.1f} MB"
    else:                return f"{size/1024**3:.1f} GB"


_SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "venv", ".venv", "env",
              "__pycache__", ".mypy_cache", ".pytest_cache", "dist", "build",
              ".idea", ".vscode", ".next", "target", ".jarvis_backup"}


def _count_files(folder: Path, cap: int = 5000) -> int:
    import os
    n = 0
    for _root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS]
        n += len(files)
        if n >= cap:
            return cap
    return n


class FileDropZone(QWidget):
    file_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(46)
        self._current_file: str | None = None
        self._folder_files = 0
        self._hovering  = False
        self._drag_over = False
        self._dash_offset = 0.0
        self._anim_tmr = QTimer(self)
        self._anim_tmr.timeout.connect(self._animate)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._canvas = _DropCanvas(self)
        layout.addWidget(self._canvas)

    def _animate(self):
        if not (self._hovering or self._drag_over):
            self._anim_tmr.stop()
            return
        self._dash_offset = (self._dash_offset + 0.8) % 20
        self._canvas.update()

    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._drag_over = True
            if not self._anim_tmr.isActive():
                self._anim_tmr.start(40)
            self._canvas.update()

    def dragLeaveEvent(self, e):
        self._drag_over = False
        if not self._hovering:
            self._anim_tmr.stop()
        self._canvas.update()

    def dropEvent(self, e: QDropEvent):
        self._drag_over = False
        if not self._hovering:
            self._anim_tmr.stop()
        urls = e.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if Path(path).is_file() or Path(path).is_dir():
                self._set_file(path)
        self._canvas.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._browse()

    def enterEvent(self, e):
        self._hovering = True
        if not self._anim_tmr.isActive():
            self._anim_tmr.start(40)
        self._canvas.update()

    def leaveEvent(self, e):
        self._hovering = False
        if not self._drag_over:
            self._anim_tmr.stop()
        self._canvas.update()

    def current_file(self) -> str | None:
        return self._current_file

    def clear_file(self):
        self._current_file = None; self._canvas.update()

    def _browse(self):
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu {{ background: {C.DARK}; color: {C.TEXT}; "
            f"border: 1px solid {C.BORDER_B}; }}"
            f"QMenu::item {{ padding: 6px 18px; }}"
            f"QMenu::item:selected {{ background: {C.PRI_GHO}; }}")
        pick_file = menu.addAction("📄  Pilih file…")
        pick_dir = menu.addAction("📁  Pilih folder…  (koding / simpan hasil)")
        chosen = menu.exec(QCursor.pos())
        if chosen is pick_dir:
            path = QFileDialog.getExistingDirectory(
                self, "Pilih folder proyek untuk Latoel Nexus", str(Path.home()))
            if path:
                self._set_file(path)
            return
        if chosen is not pick_file:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Pilih file untuk Latoel Nexus", str(Path.home()),
            "Semua File (*.*);;"
            "Gambar (*.jpg *.jpeg *.png *.gif *.webp *.bmp *.svg);;"
            "Dokumen (*.pdf *.docx *.txt *.md *.pptx);;"
            "Data (*.csv *.xlsx *.json *.xml);;"
            "Kode (*.py *.js *.ts *.html *.css *.java *.cpp *.go);;"
            "Audio (*.mp3 *.wav *.ogg *.m4a *.aac *.flac);;"
            "Video (*.mp4 *.avi *.mov *.mkv *.wmv *.webm);;"
            "Arsip (*.zip *.rar *.tar *.gz *.7z)",
        )
        if path:
            self._set_file(path)

    def _set_file(self, path: str):
        self._current_file = path
        self._folder_files = _count_files(Path(path)) if Path(path).is_dir() else 0
        self._canvas.update()
        self.file_selected.emit(path)


class _DropCanvas(QWidget):

    def __init__(self, zone: FileDropZone):
        super().__init__(zone)
        self._z = zone

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        z = self._z
        W, H = self.width(), self.height()

        if z._current_file:
            edge, fill = qcol(C.GREEN), blend(C.GREEN, 0.07)
        elif z._drag_over:
            edge, fill = qcol(C.PRI), blend(C.PRI, 0.14)
        elif z._hovering:
            edge, fill = blend(C.PRI, 0.75), blend(C.PRI, 0.08)
        else:
            edge, fill = blend(C.PRI, 0.38), blend(C.PRI, 0.04)
        p.setBrush(QBrush(fill))
        pen = QPen(edge, 1, Qt.PenStyle.SolidLine if z._current_file else Qt.PenStyle.DashLine)
        pen.setDashOffset(z._dash_offset)
        p.setPen(pen)
        p.drawRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), CORNER_R, CORNER_R)

        if z._current_file:
            self._paint_file(p, W, H)
        elif z._drag_over:
            self._paint_drag_over(p, W, H)
        else:
            self._paint_idle(p, W, H, z._hovering)
        p.end()

    def _paint_idle(self, p, W, H, hover):
        cy = H / 2
        p.setPen(QPen(qcol(C.PRI) if hover else blend(C.PRI, 0.8), 1.6))
        p.drawLine(QLineF(14, cy, 26, cy))
        p.drawLine(QLineF(20, cy - 6, 20, cy + 6))
        p.setFont(px_font(11, QFont.Weight.DemiBold, spacing=1.4))
        p.setPen(QPen(qcol(C.TEXT) if hover else qcol(C.TEXT_MED)))
        p.drawText(QRectF(36, 0, W - 44, H), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText("LEPAS FILE / FOLDER",
                                              Qt.TextElideMode.ElideRight, int(W - 44)))

    def _paint_drag_over(self, p, W, H):
        p.setFont(px_font(12, QFont.Weight.DemiBold, spacing=2))
        p.setPen(QPen(qcol(C.PRI)))
        p.drawText(QRectF(0, 0, W, H), Qt.AlignmentFlag.AlignCenter, "LEPASKAN UNTUK MEMUAT")

    def _paint_file(self, p, W, H):
        path = Path(self._z._current_file)
        cat = _file_category(path)
        icon, icon_col = _FILE_ICONS.get(cat, _FILE_ICONS["unknown"])
        try:
            size_str = _fmt_size(path.stat().st_size)
        except OSError:
            size_str = "?"
        ext_str = path.suffix.upper().lstrip(".") or "FILE"
        if cat == "folder":
            n = self._z._folder_files
            ext_str, size_str = "FOLDER", f"{n}{'+' if n >= 5000 else ''} file"

        p.setFont(QFont("Segoe UI Emoji", 13) if _OS == "Windows" else QFont("Arial", 13))
        p.setPen(QPen(qcol(icon_col)))
        p.drawText(QRectF(8, 0, 26, H), Qt.AlignmentFlag.AlignCenter, icon)

        tw = W - 40 - 34
        p.setFont(px_font(12, QFont.Weight.DemiBold))
        p.setPen(QPen(qcol(C.WHITE)))
        name = p.fontMetrics().elidedText(path.name, Qt.TextElideMode.ElideMiddle, int(tw))
        p.drawText(QRectF(40, 2, tw, H / 2 - 1),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, name)
        p.setFont(px_font(10, mono=True))
        p.setPen(QPen(qcol(C.TEXT_DIM)))
        p.drawText(QRectF(40, H / 2 + 1, tw, H / 2 - 3),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, f"{ext_str}  ·  {size_str}")

        p.setPen(QPen(with_alpha(C.RED, 0.8), 1.6))
        xc, yc = W - 17, H / 2
        p.drawLine(QLineF(xc - 5, yc - 5, xc + 5, yc + 5))
        p.drawLine(QLineF(xc + 5, yc - 5, xc - 5, yc + 5))

    def mousePressEvent(self, e):
        z = self._z
        if z._current_file and e.pos().x() > self.width() - 34:
            z.clear_file()
        else:
            z.mousePressEvent(e)


class _CameraPreview(QWidget):
    """Floating overlay that briefly shows what the camera captured."""

    _W, _H = 244, 188

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            _CameraPreview {{
                background: rgba(0, 6, 10, 242);
                border: 1px solid {C.PRI};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._W)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 5, 6, 6)
        lay.setSpacing(4)

        hdr = QHBoxLayout()
        title = QLabel("◈  INPUT VISUAL")
        title.setFont(hud_font(7, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        hdr.addWidget(title)
        hdr.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(16, 16)
        close_btn.setFont(hud_font(8))
        close_btn.setStyleSheet(
            f"color: {C.TEXT_DIM}; background: transparent; border: none;"
        )
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.hide)
        hdr.addWidget(close_btn)
        lay.addLayout(hdr)

        self._img_lbl = QLabel()
        self._img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._img_lbl.setStyleSheet("background: transparent;")
        lay.addWidget(self._img_lbl)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

        self.hide()

    def show_frame(self, img_bytes: bytes) -> None:
        px = QPixmap()
        px.loadFromData(img_bytes)
        if not px.isNull():
            max_w = self._W - 12
            scaled = px.scaled(
                max_w, 160,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._img_lbl.setPixmap(scaled)
            self._img_lbl.setFixedSize(scaled.width(), scaled.height())
            self.adjustSize()
        self.show()
        self.raise_()
        self._timer.start(6_000)


# ═════════════════════════════════════════════════════════════════════════════
#  Mark LVII building blocks
# ═════════════════════════════════════════════════════════════════════════════

class HoloPanel(QWidget):
    HEADER = 30

    def __init__(self, title: str = "", code: str = "", parent=None, pad: int = 10,
                 lean: str = ""):
        super().__init__(parent)
        self._title, self._code = str(title or ""), str(code or "")
        self._lean = ""
        self._header_widgets: list[QWidget] = []
        self._side, self._index = "", 0
        self._reveal, self._flash, self._hover = 1.0, 0.0, False
        self._mask = None
        self.body = QVBoxLayout(self)
        top = self.HEADER + 5 if title else pad
        self.body.setContentsMargins(pad + 2, top, pad + 2, pad + 2)
        self.body.setSpacing(6)

    def set_title(self, text: str) -> None:
        self._title = str(text or "")
        self.update()

    def set_code(self, text: str) -> None:
        text = str(text or "")
        if text != self._code and self._code:
            self._flash_code()
        self._code = text
        self.update()

    def add_header_widget(self, w: QWidget) -> None:
        w.setParent(self)
        self._header_widgets.append(w)
        w.show()
        self._place_header()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place_header()
        if self._mask is not None:
            self._mask.setGeometry(self.rect())

    def _header_right(self) -> float:
        x = self.width() - 14
        for w in self._header_widgets:
            if not w.isHidden():
                x -= w.width() + 6
        return x

    def _place_header(self) -> None:
        x = self.width() - 14
        for w in reversed(self._header_widgets):
            if w.isHidden():
                continue
            x -= w.width()
            w.move(int(x), int((self.HEADER - w.height()) / 2 + 2))
            x -= 6

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        from gui.look import LOOK
        if LOOK.hud:
            self._paint_hud(p, W, H)
            p.end()
            return
        r = QRectF(0.5, 0.5, W - 1, H - 1)

        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0.0, blend(C.PRI, 0.075))
        g.setColorAt(0.35, blend(C.PRI, 0.035))
        g.setColorAt(1.0, blend(C.PRI, 0.018))
        p.fillRect(r, QBrush(g))
        p.setPen(QPen(with_alpha(C.PRI, 0.035), 1))
        y = 2.0
        while y < H:
            p.drawLine(QLineF(1, y, W - 1, y))
            y += 3.0
        p.setPen(QPen(with_alpha(C.PRI, 0.22), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(r)
        k = min(16.0, W / 5, H / 5)
        p.setPen(QPen(qcol(C.PRI), 2))
        for (x, y, dx, dy) in ((1, 1, 1, 1), (W - 1, 1, -1, 1), (1, H - 1, 1, -1), (W - 1, H - 1, -1, -1)):
            p.drawLine(QLineF(x, y, x + dx * k, y))
            p.drawLine(QLineF(x, y, x, y + dy * k))
        if self._title:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(qcol(C.PRI)))
            p.drawPolygon(QPolygonF([QPointF(12, 11), QPointF(17, 16), QPointF(12, 21)]))
            right = self._header_right()
            code_w = 0.0
            if self._code:
                p.setFont(px_font(10, mono=True))
                code_w = p.fontMetrics().horizontalAdvance(self._code) + 8
                p.setPen(QPen(qcol(C.AMB)))
                p.drawText(QRectF(right - code_w, 6, code_w, 20),
                           Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self._code)
            p.setFont(px_font(11, QFont.Weight.DemiBold, spacing=2.2))
            p.setPen(QPen(qcol(C.PRI)))
            room = max(10.0, right - code_w - 26)
            p.drawText(QRectF(23, 6, room, 20), Qt.AlignmentFlag.AlignVCenter,
                       p.fontMetrics().elidedText(self._title, Qt.TextElideMode.ElideRight, int(room)))
            yh = float(self.HEADER)
            x, i = 12.0, 0
            while x < W - 12:
                seg = 10.0 if i % 4 else 22.0
                bright = max(0.10, 0.75 - i * 0.05)
                p.setPen(QPen(with_alpha(C.PRI, bright), 1.4 if i == 0 else 1.0))
                p.drawLine(QLineF(x, yh, min(W - 12, x + seg), yh))
                x += seg + 4
                i += 1
        p.end()

    def set_side(self, side: str, index: int = 0) -> None:
        self._side, self._index = side, int(index)
        self.update()

    def node_point(self) -> QPointF:
        x = self.width() - 4 if self._side != "right" else 4
        return QPointF(x, self.HEADER)

    def start_reveal(self, delay_ms: int = 0) -> None:
        from gui.look import LOOK
        if not (LOOK.hud and LOOK.get("boot", True) and LOOK.motion > 0):
            return
        from PyQt6.QtCore import QVariantAnimation, QEasingCurve as _E
        self._reveal = 0.0
        if self._mask is None:
            self._mask = _RevealMask(self)
        self._mask.setGeometry(self.rect())
        self._mask.show()
        self._mask.raise_()
        a = QVariantAnimation(self)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setDuration(400)
        a.setEasingCurve(_E.Type.OutCubic)
        a.valueChanged.connect(self._on_reveal)
        self._reveal_anim = a
        self.update()
        QTimer.singleShot(max(0, int(delay_ms)), a.start)

    def _on_reveal(self, v) -> None:
        self._reveal = float(v)
        if self._mask is not None:
            if self._reveal >= 0.999:
                self._mask.hide()
            else:
                self._mask.update()
        self.update()

    def _flash_code(self) -> None:
        from gui.look import LOOK
        if not LOOK.hud or LOOK.motion <= 0 or self._reveal < 1.0:
            return
        from PyQt6.QtCore import QVariantAnimation, QEasingCurve as _E
        a = QVariantAnimation(self)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setDuration(300)
        a.setEasingCurve(_E.Type.OutCubic)

        def step(v):
            self._flash = float(v)
            self.update()
        a.valueChanged.connect(step)
        a.finished.connect(lambda: setattr(self, "_flash", 0.0))
        self._flash_anim = a
        a.start()

    def enterEvent(self, e):
        super().enterEvent(e)
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self._hover = False
        self.update()

    def _paint_hud(self, p: QPainter, W: int, H: int) -> None:
        from gui.look import LOOK
        right = self._side == "right"
        floating = not self._side
        o = float(W) if right else 0.0
        s = -1.0 if right else 1.0
        rv = max(0.0, min(1.0, self._reveal))
        hv = 1.35 if self._hover else 1.0
        ga = LOOK.glass
        hdr = float(self.HEADER)

        def X(d):
            return o + s * d

        # Spatial layout: every panel is a softly rounded glass card. The
        # fill still reads PANEL GLASS and the tint still reads the palette,
        # both at paint time, so the appearance sliders repaint it live.
        card = QPainterPath()
        card.addRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), float(CORNER_R), float(CORNER_R))
        if floating:
            p.fillPath(card, with_alpha(C.BG, 0.95))
        else:
            p.fillPath(card, with_alpha(C.BG, min(0.92, 0.42 * ga) * rv))
        p.save()
        p.setClipPath(card)
        lg = QLinearGradient(o, 0, W - o, 0)
        lg.setColorAt(0.0, with_alpha(C.PRI, min(0.22, 0.075 * ga) * rv))
        lg.setColorAt(1.0, with_alpha(C.PRI, min(0.08, 0.012 * ga) * rv))
        p.fillRect(QRectF(0, 0, W, H), QBrush(lg))
        if LOOK.get("scanlines", True):
            p.setPen(QPen(with_alpha(C.PRI, 0.028), 1))
            y = hdr + 3
            while y < H * rv:
                p.drawLine(QLineF(1, y, W - 1, y))
                y += 3.0
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(with_alpha(C.PRI, 0.30 if floating
                                 else min(0.40, 0.14 + 0.12 * ga)), 1))
        p.drawPath(card)

        if self._title:
            if self._index:
                tab = QPolygonF([QPointF(X(0), 7), QPointF(X(30), 7), QPointF(X(36), 23), QPointF(X(0), 23)])
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(with_alpha(C.PRI, 0.9 * rv)))
                p.drawPolygon(tab)
                p.setFont(px_font(9, QFont.Weight.Bold, mono=True))
                p.setPen(QPen(qcol(C.BG)))
                p.drawText(QRectF(min(X(2), X(28)), 7, 26, 16), Qt.AlignmentFlag.AlignCenter,
                           f"{self._index:02d}")
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(qcol(C.PRI)))
                p.drawPolygon(QPolygonF([QPointF(X(12), 10), QPointF(X(19), 15), QPointF(X(12), 20)]))
            title = self._title[:max(0, int(round(len(self._title) * min(1.0, rv * 1.6))))]
            code_w = 0.0
            p.setFont(px_font(10, mono=True))
            fm_code = p.fontMetrics()
            if self._code and rv > 0.6:
                code_w = fm_code.horizontalAdvance(self._code) + 6
            p.setFont(px_font(11, QFont.Weight.DemiBold, spacing=2.6))
            fm = p.fontMetrics()
            if right:
                room = max(10.0, W - 46 - code_w - 16)
                p.setPen(QPen(qcol(C.WHITE)))
                p.drawText(QRectF(W - 46 - room, 5, room, 20),
                           Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                           fm.elidedText(title, Qt.TextElideMode.ElideRight, int(room)))
                if code_w:
                    p.setFont(px_font(10, mono=True))
                    p.setPen(QPen(qcol(C.AMB)))
                    p.drawText(QRectF(12, 5, code_w, 20), Qt.AlignmentFlag.AlignVCenter, self._code)
            else:
                hr = self._header_right()
                tx = 44 if self._index else 26
                room = max(10.0, hr - code_w - tx - 2)
                p.setPen(QPen(qcol(C.WHITE)))
                p.drawText(QRectF(tx, 5, room, 20), Qt.AlignmentFlag.AlignVCenter,
                           fm.elidedText(title, Qt.TextElideMode.ElideRight, int(room)))
                if code_w:
                    p.setFont(px_font(10, mono=True))
                    p.setPen(QPen(qcol(C.AMB)))
                    p.drawText(QRectF(hr - code_w, 5, code_w, 20),
                               Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self._code)

            end = (W - 4) * rv
            hl = QLinearGradient(o, 0, W - o, 0)
            hl.setColorAt(0.0, with_alpha(C.PRI, min(1.0, 0.85 * hv)))
            hl.setColorAt(0.55, with_alpha(C.PRI, 0.30 * hv))
            hl.setColorAt(1.0, with_alpha(C.PRI, 0.55 * hv))
            p.setPen(QPen(QBrush(hl), 1.2))
            p.drawLine(QLineF(X(0), hdr, X(end), hdr))
            if rv >= 1.0 and not floating:
                n = self.node_point()
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(qcol(C.PRI)))
                p.drawEllipse(n, 2.8, 2.8)
                p.setPen(QPen(with_alpha(C.PRI, 0.5), 1))
                p.drawLine(QLineF(n.x(), hdr + 4, n.x(), hdr + 12))
            if self._flash > 0:
                fx = X(W * self._flash)
                fg = QLinearGradient(fx - s * 70, 0, fx, 0)
                fg.setColorAt(0.0, with_alpha(C.WHITE, 0.0))
                fg.setColorAt(1.0, with_alpha(C.WHITE, 0.9 * (1 - self._flash)))
                p.setPen(QPen(QBrush(fg), 2))
                p.drawLine(QLineF(fx - s * 70, hdr, fx, hdr))

        top, bot = hdr + 6 if self._title else 6.0, H - 6.0
        bot_r = top + (bot - top) * rv
        ex = X(1)
        p.setPen(QPen(with_alpha(C.PRI, 0.28 * hv), 1))
        p.drawLine(QLineF(ex, top, ex, bot_r))
        p.setPen(QPen(with_alpha(C.PRI, 0.22), 1))
        y, i = top + 8, 0
        while y < bot_r - 8:
            p.drawLine(QLineF(ex, y, X(4 if i % 4 else 7), y))
            y += 8
            i += 1
        p.setPen(QPen(with_alpha(C.PRI, min(1.0, 0.9 * hv)), 2.4))
        p.drawLine(QLineF(ex, top, ex, min(bot_r, top + 22)))
        if rv >= 1.0:
            p.drawLine(QLineF(ex, bot - 22, ex, bot))
            p.setPen(QPen(with_alpha(C.PRI, 0.45), 1))
            p.drawLine(QLineF(X(CORNER_R), H - 1.5, X(W * 0.36), H - 1.5))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(with_alpha(C.PRI, 0.75)))
            for k in range(3):
                p.drawRect(QRectF(min(X(W * 0.36 + 5 + k * 6), X(W * 0.36 + 8 + k * 6)), H - 3, 3, 3))
            p.setPen(QPen(with_alpha(C.PRI, 0.5), 1.2))
            ix = W - o - s * 1
            p.drawLine(QLineF(ix, H - CORNER_R - 1, ix, H - CORNER_R - 13))
            p.drawLine(QLineF(ix - s * (CORNER_R + 1), H - 1, ix - s * (CORNER_R + 13), H - 1))


class _RevealMask(QWidget):

    def __init__(self, panel):
        super().__init__(panel)
        self._panel = panel
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        W, H = self.width(), self.height()
        top = float(self._panel.HEADER) + 2
        y = top + (H - top) * max(0.0, min(1.0, self._panel._reveal))
        p.fillRect(QRectF(0, y, W, H - y), qcol(C.BG))
        g = QLinearGradient(0, y - 18, 0, y)
        g.setColorAt(0.0, with_alpha(C.PRI, 0.0))
        g.setColorAt(1.0, with_alpha(C.PRI, 0.22))
        p.fillRect(QRectF(0, y - 18, W, 18), QBrush(g))
        p.setPen(QPen(with_alpha(C.WHITE, 0.8), 1.2))
        p.drawLine(QLineF(0, y, W, y))
        p.end()


class PanelText:

    def __init__(self, panel: HoloPanel, which: str = "title"):
        self._panel, self._which = panel, which

    def setText(self, text) -> None:
        (self._panel.set_title if self._which == "title" else self._panel.set_code)(text)

    def text(self) -> str:
        return self._panel._title if self._which == "title" else self._panel._code

    def setStyleSheet(self, *_a) -> None:
        pass

    def setFont(self, *_a) -> None:
        pass


class RingGauge(QWidget):

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self._label = label
        self._v, self._text = 0.0, "--"
        self.setMinimumSize(70, 74)

    def set_value(self, pct: float, text: str) -> None:
        v = max(0.0, min(100.0, float(pct)))
        if v == self._v and text == self._text:
            return
        self._v, self._text = v, text
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        r = min(W - 6, H - 6) / 2
        cx, cy = W / 2, H / 2 - 2
        na = self._text in ("N/A", "--")
        col = blend(C.PRI, 0.45) if na else (qcol(C.AMB) if self._v >= 85 else qcol(C.PRI))
        n, start, sweep = 27, 225.0, 270.0
        step = sweep / n
        lit = 0 if na else round(n * self._v / 100.0)
        box = QRectF(cx - r * 0.82, cy - r * 0.82, r * 1.64, r * 1.64)
        for i in range(n):
            a0 = start - i * step
            on = i < lit
            pen = QPen(col if on else with_alpha(C.PRI, 0.14), max(3.0, r * 0.13))
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            p.setPen(pen)
            p.drawArc(box, int((a0 - 1.2) * 16), int(-(step - 2.4) * 16))
        if lit:
            glow = QPen(with_alpha(col, 0.18), max(6.0, r * 0.30))
            glow.setCapStyle(Qt.PenCapStyle.FlatCap)
            p.setPen(glow)
            p.drawArc(box, int(start * 16), int(-step * lit * 16))
        p.setPen(QPen(with_alpha(C.PRI, 0.30), 1))
        ir = r * 0.58
        p.drawEllipse(QPointF(cx, cy), ir, ir)
        for deg in (225, 135, 45, -45):
            a = math.radians(deg)
            p.drawLine(QLineF(cx + math.cos(a) * r * 0.97, cy - math.sin(a) * r * 0.97,
                              cx + math.cos(a) * r * 1.03, cy - math.sin(a) * r * 1.03))
        p.setFont(px_font(max(9, int(r * 0.34)), QFont.Weight.DemiBold, mono=True))
        p.setPen(QPen(qcol(C.WHITE) if not na else blend(C.PRI, 0.5)))
        p.drawText(QRectF(cx - r, cy - r * 0.32, r * 2, r * 0.64), Qt.AlignmentFlag.AlignCenter, self._text)
        p.setFont(px_font(8, QFont.Weight.DemiBold, spacing=1.5))
        p.setPen(QPen(qcol(C.TEXT_MED)))
        p.drawText(QRectF(0, cy + r * 0.55, W, 14), Qt.AlignmentFlag.AlignCenter, self._label)
        p.end()


class Sparkline(QWidget):

    def __init__(self, samples: int = 60, floor: float = 0.25, parent=None):
        super().__init__(parent)
        self._vals: deque = deque(maxlen=samples)
        self._floor = floor
        self.setMinimumHeight(48)

    def push(self, value: float) -> None:
        self._vals.append(max(0.0, float(value)))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        p.setPen(QPen(blend(C.PRI, 0.10), 1))
        for i in range(1, 4):
            p.drawLine(QLineF(0, H * i / 4, W, H * i / 4))
        for i in range(1, 8):
            p.drawLine(QLineF(W * i / 8, 0, W * i / 8, H))
        vals = list(self._vals)
        if len(vals) < 2:
            p.end()
            return
        top = max(self._floor, max(vals)) * 1.15
        n = self._vals.maxlen or len(vals)
        x0 = W * (n - len(vals)) / max(1, n - 1)
        pts = [QPointF(x0 + W * i / max(1, n - 1), H - 3 - (H - 8) * (v / top)) for i, v in enumerate(vals)]
        path = QPainterPath(pts[0])
        for pt in pts[1:]:
            path.lineTo(pt)
        area = QPainterPath(path)
        area.lineTo(pts[-1].x(), H)
        area.lineTo(pts[0].x(), H)
        area.closeSubpath()
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, with_alpha(C.PRI, 0.35))
        g.setColorAt(1, with_alpha(C.PRI, 0.0))
        p.fillPath(area, QBrush(g))
        p.setPen(QPen(qcol(C.PRI), 1.5))
        p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(qcol(C.WHITE)))
        p.drawEllipse(pts[-1], 2.5, 2.5)
        p.end()


class DataRow(QWidget):

    def __init__(self, key: str, value: str = "--", colour: str | None = None, parent=None):
        super().__init__(parent)
        self._key, self._value, self._colour = key, value, colour
        self.setFixedHeight(20)

    def set_value(self, value: str, colour: str | None = None) -> None:
        if value == self._value and colour == self._colour:
            return
        self._value, self._colour = value, colour
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        W, H = self.width(), self.height()
        p.setFont(px_font(10, QFont.Weight.DemiBold, spacing=1.2))
        p.setPen(QPen(qcol(C.TEXT_DIM)))
        kw = p.fontMetrics().horizontalAdvance(self._key) + 6
        p.drawText(QRectF(0, 0, W, H), Qt.AlignmentFlag.AlignVCenter, self._key)
        p.setFont(px_font(11, QFont.Weight.Medium, mono=True))
        room = max(10, int(W - kw - 12))
        value = p.fontMetrics().elidedText(self._value, Qt.TextElideMode.ElideRight, room)
        vw = p.fontMetrics().horizontalAdvance(value) + 6
        p.setPen(QPen(qcol(_pal(self._colour) or C.TEXT)))
        p.drawText(QRectF(0, 0, W, H), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, value)
        p.setPen(QPen(blend(C.PRI, 0.22), 1, Qt.PenStyle.DotLine))
        if W - vw > kw:
            p.drawLine(QLineF(kw, H / 2 + 3, W - vw, H / 2 + 3))
        p.end()


def paint_icon(p: QPainter, kind: str, r: QRectF, col: QColor) -> None:
    cx, cy = r.center().x(), r.center().y()
    s = min(r.width(), r.height()) / 2
    pen = QPen(col, 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "gear":
        pts = []
        for i in range(32):
            a = math.radians(i * 11.25 - 11.25)
            rad = s * (0.88 if (i % 4) in (1, 2) else 0.62)
            pts.append(QPointF(cx + math.cos(a) * rad, cy + math.sin(a) * rad))
        p.drawPolygon(QPolygonF(pts))
        p.drawEllipse(QPointF(cx, cy), s * 0.26, s * 0.26)
    elif kind == "sliders":
        for i, k in enumerate((0.3, 0.7, 0.45)):
            y = cy - s * 0.55 + i * s * 0.55
            p.drawLine(QLineF(cx - s * 0.8, y, cx + s * 0.8, y))
            p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(cx - s * 0.8 + k * s * 1.6, y), 2.4, 2.4)
            p.setBrush(Qt.BrushStyle.NoBrush)
    elif kind == "expand":
        a, b = s * 0.75, s * 0.32
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, y = cx + sx * a, cy + sy * a
            p.drawLine(QLineF(x, y, x - sx * b, y))
            p.drawLine(QLineF(x, y, x, y - sy * b))
    elif kind in ("mic", "mic_off"):
        path = QPainterPath()
        path.addRoundedRect(QRectF(cx - s * 0.28, cy - s * 0.85, s * 0.56, s * 1.05), s * 0.28, s * 0.28)
        p.drawPath(path)
        p.drawArc(QRectF(cx - s * 0.55, cy - s * 0.55, s * 1.1, s * 1.0), 200 * 16, 140 * 16)
        p.drawLine(QLineF(cx, cy + s * 0.45, cx, cy + s * 0.85))
        if kind == "mic_off":
            p.drawLine(QLineF(cx - s * 0.8, cy - s * 0.8, cx + s * 0.8, cy + s * 0.8))
    elif kind == "stop":
        p.drawRect(QRectF(cx - s * 0.45, cy - s * 0.45, s * 0.9, s * 0.9))
    elif kind == "send":
        p.drawPolygon(QPolygonF([QPointF(cx - s * 0.6, cy - s * 0.7), QPointF(cx + s * 0.75, cy),
                                 QPointF(cx - s * 0.6, cy + s * 0.7), QPointF(cx - s * 0.3, cy)]))
    elif kind == "plus":
        p.drawLine(QLineF(cx - s * 0.6, cy, cx + s * 0.6, cy))
        p.drawLine(QLineF(cx, cy - s * 0.6, cx, cy + s * 0.6))
    elif kind == "close":
        p.drawLine(QLineF(cx - s * 0.5, cy - s * 0.5, cx + s * 0.5, cy + s * 0.5))
        p.drawLine(QLineF(cx + s * 0.5, cy - s * 0.5, cx - s * 0.5, cy + s * 0.5))
    elif kind == "look":
        p.drawEllipse(QPointF(cx, cy), s * 0.75, s * 0.75)
        half = QPainterPath()
        half.moveTo(cx, cy - s * 0.75)
        half.arcTo(QRectF(cx - s * 0.75, cy - s * 0.75, s * 1.5, s * 1.5), 90, 180)
        half.closeSubpath()
        p.fillPath(half, QBrush(col))
    elif kind == "plug":
        p.drawRoundedRect(QRectF(cx - s * 0.5, cy - s * 0.25, s * 1.0, s * 0.6), 2, 2)
        p.drawLine(QLineF(cx - s * 0.22, cy - s * 0.25, cx - s * 0.22, cy - s * 0.75))
        p.drawLine(QLineF(cx + s * 0.22, cy - s * 0.25, cx + s * 0.22, cy - s * 0.75))
        p.drawLine(QLineF(cx, cy + s * 0.35, cx, cy + s * 0.85))
    elif kind == "chip":
        p.drawRect(QRectF(cx - s * 0.5, cy - s * 0.5, s * 1.0, s * 1.0))
        p.drawRect(QRectF(cx - s * 0.2, cy - s * 0.2, s * 0.4, s * 0.4))
        for k in (-0.25, 0.25):
            for a, b, c2, d in ((cx + k * s, cy - s * 0.5, cx + k * s, cy - s * 0.8),
                                (cx + k * s, cy + s * 0.5, cx + k * s, cy + s * 0.8),
                                (cx - s * 0.5, cy + k * s, cx - s * 0.8, cy + k * s),
                                (cx + s * 0.5, cy + k * s, cx + s * 0.8, cy + k * s)):
                p.drawLine(QLineF(a, b, c2, d))
    elif kind == "sound":
        p.drawPolygon(QPolygonF([QPointF(cx - s * 0.8, cy - s * 0.3), QPointF(cx - s * 0.4, cy - s * 0.3),
                                 QPointF(cx, cy - s * 0.7), QPointF(cx, cy + s * 0.7),
                                 QPointF(cx - s * 0.4, cy + s * 0.3), QPointF(cx - s * 0.8, cy + s * 0.3)]))
        p.drawArc(QRectF(cx - s * 0.3, cy - s * 0.5, s * 0.8, s * 1.0), -60 * 16, 120 * 16)
    elif kind == "sound_on":
        # Futuristic angular HUD speaker + dual sonar waves
        body = QPolygonF([
            QPointF(cx - s * 0.84, cy - s * 0.28),
            QPointF(cx - s * 0.44, cy - s * 0.28),
            QPointF(cx - s * 0.02, cy - s * 0.68),
            QPointF(cx - s * 0.02, cy + s * 0.68),
            QPointF(cx - s * 0.44, cy + s * 0.28),
            QPointF(cx - s * 0.84, cy + s * 0.28),
        ])
        p.setBrush(QBrush(blend(col, 0.22)))
        p.drawPolygon(body)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(cx - s * 0.32, cy - s * 0.38, s * 0.76, s * 0.76), -55 * 16, 110 * 16)
        p.drawArc(QRectF(cx - s * 0.28, cy - s * 0.68, s * 1.16, s * 1.36), -52 * 16, 104 * 16)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(col))
        p.drawEllipse(QPointF(cx + s * 0.24, cy), s * 0.11, s * 0.11)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen)
    elif kind == "sound_off":
        # Futuristic angular HUD speaker + crisp tactical mute X
        body = QPolygonF([
            QPointF(cx - s * 0.84, cy - s * 0.28),
            QPointF(cx - s * 0.44, cy - s * 0.28),
            QPointF(cx - s * 0.02, cy - s * 0.68),
            QPointF(cx - s * 0.02, cy + s * 0.68),
            QPointF(cx - s * 0.44, cy + s * 0.28),
            QPointF(cx - s * 0.84, cy + s * 0.28),
        ])
        p.setBrush(QBrush(blend(col, 0.16)))
        p.drawPolygon(body)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QLineF(cx + s * 0.26, cy - s * 0.30, cx + s * 0.84, cy + s * 0.30))
        p.drawLine(QLineF(cx + s * 0.84, cy - s * 0.30, cx + s * 0.26, cy + s * 0.30))
    elif kind == "close_hex":
        # Futuristic hexagonal frame enclosing a crisp glowing X
        hex_pts = []
        for i in range(6):
            a = math.radians(i * 60 - 30)
            hex_pts.append(QPointF(cx + math.cos(a) * s * 0.86, cy + math.sin(a) * s * 0.86))
        p.setBrush(QBrush(blend(col, 0.14)))
        p.drawPolygon(QPolygonF(hex_pts))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QLineF(cx - s * 0.34, cy - s * 0.34, cx + s * 0.34, cy + s * 0.34))
        p.drawLine(QLineF(cx + s * 0.34, cy - s * 0.34, cx - s * 0.34, cy + s * 0.34))
    elif kind == "skill":
        p.drawEllipse(QPointF(cx, cy), s * 0.24, s * 0.24)
        for i in range(6):
            a = math.radians(i * 60 - 90)
            ox = cx + math.cos(a) * s * 0.76
            oy = cy + math.sin(a) * s * 0.76
            p.drawLine(QLineF(cx + math.cos(a) * s * 0.26, cy + math.sin(a) * s * 0.26, ox, oy))
            p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(ox, oy), s * 0.14, s * 0.14)
            p.setBrush(Qt.BrushStyle.NoBrush)
    elif kind == "tasks":
        p.drawRoundedRect(QRectF(cx - s * 0.62, cy - s * 0.72, s * 1.24, s * 1.44), 2, 2)
        for i in (-0.32, 0.05, 0.42):
            y = cy + s * i
            p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(cx - s * 0.34, y), 1.3, 1.3)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawLine(QLineF(cx - s * 0.12, y, cx + s * 0.38, y))
    elif kind == "chat":
        bubble = QPainterPath()
        bx, by, bw, bh = cx - s * 0.72, cy - s * 0.58, s * 1.44, s * 0.96
        bubble.addRoundedRect(QRectF(bx, by, bw, bh), 3, 3)
        p.drawPath(bubble)
        tail = QPolygonF([
            QPointF(cx - s * 0.32, by + bh),
            QPointF(cx - s * 0.52, cy + s * 0.68),
            QPointF(cx - s * 0.02, by + bh),
        ])
        p.drawPolyline(tail)
        p.drawLine(QLineF(cx - s * 0.42, cy - s * 0.24, cx + s * 0.42, cy - s * 0.24))
        p.drawLine(QLineF(cx - s * 0.42, cy + s * 0.06, cx + s * 0.18, cy + s * 0.06))
    elif kind == "info":
        p.drawEllipse(QPointF(cx, cy), s * 0.86, s * 0.86)
        p.setBrush(QBrush(col))
        p.drawEllipse(QPointF(cx, cy - s * 0.42), s * 0.13, s * 0.13)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QLineF(cx, cy - s * 0.06, cx, cy + s * 0.42))
    elif kind == "help":
        p.drawEllipse(QPointF(cx, cy), s * 0.86, s * 0.86)
        q = QPainterPath()
        q.moveTo(cx - s * 0.24, cy - s * 0.24)
        q.cubicTo(cx - s * 0.24, cy - s * 0.56, cx + s * 0.26, cy - s * 0.56, cx + s * 0.26, cy - s * 0.22)
        q.cubicTo(cx + s * 0.26, cy - s * 0.02, cx, cy - s * 0.02, cx, cy + s * 0.14)
        p.drawPath(q)
        p.setBrush(QBrush(col))
        p.drawEllipse(QPointF(cx, cy + s * 0.40), s * 0.11, s * 0.11)
        p.setBrush(Qt.BrushStyle.NoBrush)


class IconButton(QPushButton):

    def __init__(self, kind: str, size: int = 32, text: str = "", colour: str | None = None,
                 parent=None):
        super().__init__(parent)
        self._kind, self._label, self._colour = kind, str(text or ""), colour
        self._compact = not text
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        if self._compact:
            self.setFixedSize(size, size)
        else:
            self.setFixedHeight(size)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet("QPushButton { background: transparent; border: none; }")

    def set_look(self, kind: str | None = None, text: str | None = None,
                 colour: str | None = None) -> None:
        if kind is not None:
            self._kind = kind
        if text is not None:
            self._label = str(text)
        self._colour = colour
        self.update()

    def setText(self, text) -> None:          # noqa: N802
        self._label = str(text or "")
        self.update()

    def text(self) -> str:
        return self._label

    def enterEvent(self, e):
        super().enterEvent(e)
        self.update()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        col = qcol(_pal(self._colour) or C.PRI)
        if not self.isEnabled():
            col = qcol(C.TEXT_DIM)
        hot = self.underMouse() or self.isChecked() or self.isDown()
        p.setBrush(QBrush(blend(col, 0.20 if self.isDown() else 0.15 if hot else 0.06)))
        p.setPen(QPen(blend(col, 0.8 if hot else 0.42), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), CORNER_R, CORNER_R)
        if self._compact:
            paint_icon(p, self._kind, QRectF(W * 0.26, H * 0.26, W * 0.48, H * 0.48), col)
        else:
            paint_icon(p, self._kind, QRectF(11, (H - 15) / 2, 15, 15), col)
            p.setFont(px_font(11, QFont.Weight.DemiBold, spacing=1.6))
            p.setPen(QPen(col))
            room = max(10, W - 44)
            p.drawText(QRectF(34, 0, room, H), Qt.AlignmentFlag.AlignVCenter,
                       p.fontMetrics().elidedText(self._label, Qt.TextElideMode.ElideRight, room))
        p.end()


class ArcLogo(QWidget):
    """The small mark left of the assistant name in the header. Shows the
    active logo — the saved custom path or assets/custom_logo.* (the same
    resolve_logo_path() the centre projector uses), then assets/window_icon.png
    or .ico — and falls back to the painted blue arc emblem when no picture
    can be read. refresh_logo() re-reads the picture and repaints at once;
    the window calls it whenever the logo is changed or reset in ATUR."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(34, 34)
        self._pm = QPixmap()
        self._logo_path = ""
        self._scaled = None
        self._scaled_key = None
        self.refresh_logo()

    def refresh_logo(self) -> None:
        """Re-read the active logo (config → assets/custom_logo.* →
        assets/window_icon.png/.ico) and repaint immediately. Never raises;
        without a readable picture the painted emblem is kept."""
        pm, path = QPixmap(), ""
        try:
            p = resolve_logo_path()
            if p:
                cand = load_logo_pixmap(p)
                if not cand.isNull():
                    pm, path = cand, p
            if pm.isNull():
                for f in (ASSETS_DIR / "window_icon.png",
                          ASSETS_DIR / "window_icon.ico"):
                    if f.is_file():
                        cand = QPixmap(str(f))
                        if not cand.isNull():
                            pm, path = cand, str(f)
                            break
        except Exception:
            pm, path = QPixmap(), ""
        self._pm, self._logo_path = pm, path
        self._scaled = None
        self._scaled_key = None
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx = cy = 17
        if not self._pm.isNull():
            # The active logo, centred with its aspect ratio intact. Scaled
            # once per picture/size, not on every repaint.
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            key = (self._logo_path, self.width(), self.height())
            if self._scaled is None or self._scaled_key != key:
                self._scaled = self._pm.scaled(
                    self.width() - 4, self.height() - 4,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
                self._scaled_key = key
            pm = self._scaled
            p.drawPixmap(QPointF(cx - pm.width() / 2, cy - pm.height() / 2), pm)
            p.end()
            return
        g = QRadialGradient(cx, cy, 16)
        g.setColorAt(0, with_alpha(C.PRI, 0.55))
        g.setColorAt(1, with_alpha(C.PRI, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), 16, 16)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(qcol(C.PRI), 1.6))
        p.drawEllipse(QPointF(cx, cy), 13, 13)
        p.setPen(QPen(blend(C.PRI, 0.7), 2.2))
        for i in range(10):
            a = math.radians(i * 36 + 90)
            p.drawLine(QLineF(cx + math.cos(a) * 7.5, cy + math.sin(a) * 7.5,
                              cx + math.cos(a) * 10.5, cy + math.sin(a) * 10.5))
        p.setBrush(QBrush(qcol(C.WHITE)))
        p.setPen(QPen(qcol(C.PRI), 1))
        p.drawEllipse(QPointF(cx, cy), 4, 4)
        p.end()


class StateChip(QWidget):
    """Status aktivitas asisten di bagian tengah header — satu-satunya badge
    status hidup (MENDENGARKAN / DIBISUKAN / BERBICARA). Di bawah radar,
    HudCanvas hanya melukis subjudul tetap "LATOEL - ASISTEN AI", bukan
    duplikat status ini."""

    _COLOURS = {"LISTENING": "GREEN", "SPEAKING": "ACC", "THINKING": "ACC2",
                "PROCESSING": "ACC2", "MUTED": "MUTED_C"}
    _LABELS = {
        "INITIALISING": "MEMULAI",
        "LISTENING": "MENDENGARKAN",
        "SPEAKING": "BERBICARA",
        "THINKING": "BERPIKIR",
        "PROCESSING": "MEMPROSES",
        "MUTED": "DIBISUKAN",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = "INITIALISING"
        self._wave_t = 0.0
        self._level = 0.0
        self._level_src = None
        self.setFixedSize(372, 36)
        self._wave_tmr = QTimer(self)
        self._wave_tmr.setInterval(45)
        self._wave_tmr.timeout.connect(self._tick_wave)
        self._wave_tmr.start()

    def bind_level_source(self, fn) -> None:
        self._level_src = fn

    def set_level(self, level: float) -> None:
        self._level = max(0.0, min(1.0, float(level or 0.0)))

    def _tick_wave(self) -> None:
        self._wave_t += 0.24
        if callable(self._level_src):
            try:
                raw = max(0.0, min(1.0, float(self._level_src() or 0.0)))
            except Exception:
                raw = 0.0
            # Fast attack, smooth decay so voice peaks feel snappy and alive
            alpha = 0.55 if raw > self._level else 0.22
            self._level += (raw - self._level) * alpha
        if self.isVisible():
            self.update()

    def set_state(self, state: str) -> None:
        state = str(state or "").upper()
        if state != self._state:
            self._state = state
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        cy = H / 2.0
        col = qcol(getattr(C, self._COLOURS.get(self._state, "PRI")))
        display_text = self._LABELS.get(self._state, self._state)
        from gui.look import LOOK
        if LOOK.hud:
            p.setBrush(QBrush(with_alpha(col, 0.06)))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(4, 4, W - 8, H - 8))
            p.setPen(QPen(with_alpha(col, 0.82), 1.3))
            for x, d in ((1.5, 1), (W - 1.5, -1)):
                p.drawLine(QLineF(x, 3, x, H - 3))
                p.drawLine(QLineF(x, 3, x + d * 8, 3))
                p.drawLine(QLineF(x, H - 3, x + d * 8, H - 3))
        else:
            p.setBrush(QBrush(blend(col, 0.10)))
            p.setPen(QPen(blend(col, 0.55), 1))
            p.drawRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), CORNER_R, CORNER_R)

        # Dual LIVE audio-reactive equalizer wings positioned closer to the label
        amp = self._level
        n_bars = 11
        bar_step = 4.6
        bar_w = 2.8
        max_h = H - 10.0
        wing_offset = 42.0
        for i in range(n_bars):
            t_env = math.sin((i + 1) / (n_bars + 1) * math.pi) ** 0.72
            if self._state == "MUTED":
                bh = 2.2
                alpha = 0.34
            else:
                sh1 = 0.5 + 0.5 * math.sin(self._wave_t * (2.6 if self._state == "SPEAKING" else 1.55) + i * 0.85)
                sh2 = 0.5 + 0.5 * math.cos(self._wave_t * 1.9 - i * 0.55)
                idle = 0.22 + 0.14 * sh2
                drive = min(1.0, idle + amp * (1.45 if self._state == "SPEAKING" else 1.25) * (0.45 + 0.55 * sh1))
                bh = max(2.6, max_h * t_env * drive)
                alpha = min(0.96, 0.38 + 0.50 * t_env + amp * 0.20)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(with_alpha(col, alpha)))
            # Left wing equalizer (hugging MENDENGARKAN)
            lx = wing_offset + i * bar_step
            p.drawRoundedRect(QRectF(lx, cy - bh / 2.0, bar_w, bh), 1.4, 1.4)
            # Right wing mirrored equalizer
            rx = W - wing_offset - bar_w - i * bar_step
            p.drawRoundedRect(QRectF(rx, cy - bh / 2.0, bar_w, bh), 1.4, 1.4)

        p.setFont(px_font(12, QFont.Weight.DemiBold, spacing=2.0))
        p.setPen(QPen(col))
        p.drawText(
            QRectF(96, 0, max(10.0, W - 192), H),
            Qt.AlignmentFlag.AlignCenter,
            p.fontMetrics().elidedText(
                display_text, Qt.TextElideMode.ElideRight, max(10, int(W - 192))
            ),
        )
        p.end()


class HeaderBar(QWidget):

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        W, H = self.width(), self.height()
        from gui.look import LOOK
        if LOOK.hud:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            cx = W / 2
            half = 150.0
            base = H - 12.0
            x0, x1 = cx - half, cx + half
            fill = QPolygonF([QPointF(x0 - 22, 0), QPointF(x1 + 22, 0), QPointF(x1 + 22, base),
                              QPointF(x1, H - 1.5), QPointF(x0, H - 1.5), QPointF(x0 - 22, base)])
            fg = QLinearGradient(0, 0, 0, H)
            fg.setColorAt(0.0, with_alpha(C.PRI, 0.0))
            fg.setColorAt(1.0, with_alpha(C.PRI, 0.09))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(fg))
            p.drawPolygon(fill)
            lg = QLinearGradient(0, 0, W, 0)
            lg.setColorAt(0.0, with_alpha(C.PRI, 0.06))
            lg.setColorAt(0.5, with_alpha(C.PRI, 0.6))
            lg.setColorAt(1.0, with_alpha(C.PRI, 0.06))
            p.setPen(QPen(QBrush(lg), 1))
            p.drawPolyline(QPolygonF([QPointF(0, base), QPointF(x0 - 22, base), QPointF(x0, H - 1.5),
                                      QPointF(x1, H - 1.5), QPointF(x1 + 22, base), QPointF(W, base)]))
            p.setPen(QPen(qcol(C.PRI), 2))
            p.drawLine(QLineF(x0 + 10, H - 1.5, x0 + 60, H - 1.5))
            p.drawLine(QLineF(x1 - 60, H - 1.5, x1 - 10, H - 1.5))
            p.setPen(QPen(with_alpha(C.PRI, 0.35), 1))
            for side in (-1, 1):
                for k in range(10):
                    x = cx + side * (half + 40 + k * 7)
                    p.drawLine(QLineF(x, base, x, base - (5 if k % 5 == 0 else 2.5)))
            p.end()
            return
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, blend(C.PRI, 0.06))
        g.setColorAt(1, qcol(C.BG))
        p.fillRect(self.rect(), QBrush(g))
        lg = QLinearGradient(0, 0, W, 0)
        lg.setColorAt(0.0, with_alpha(C.PRI, 0.05))
        lg.setColorAt(0.5, with_alpha(C.PRI, 0.9))
        lg.setColorAt(1.0, with_alpha(C.PRI, 0.05))
        p.setPen(QPen(QBrush(lg), 1))
        p.drawLine(QLineF(0, H - 1.5, W, H - 1.5))
        p.setPen(QPen(qcol(C.PRI), 2))
        p.drawLine(QLineF(W / 2 - 70, H - 1.5, W / 2 + 70, H - 1.5))
        p.end()


class StatusStrip(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(26)
        self._items: list[tuple[str, str]] = []
        self._right = ""

    def set_items(self, items) -> None:
        items = [(str(a), str(b)) for a, b in items]
        if items != self._items:
            self._items = items
            self.update()

    def set_right(self, text: str) -> None:
        self._right = str(text or "")
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        p.fillRect(self.rect(), blend(C.PRI, 0.03))
        p.setPen(QPen(blend(C.PRI, 0.2), 1))
        p.drawLine(QLineF(0, 0.5, W, 0.5))
        p.setFont(px_font(9.5, QFont.Weight.DemiBold, spacing=1.4))
        fm = p.fontMetrics()
        right_w = fm.horizontalAdvance(self._right) + 14
        x = 14.0
        for label, colour in self._items:
            w = fm.horizontalAdvance(label)
            if x + w + 11 > W - right_w - 10:
                break
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(qcol(_pal(colour) or C.PRI)))
            p.drawEllipse(QPointF(x + 3, H / 2), 2.6, 2.6)
            p.setPen(QPen(qcol(C.TEXT_MED)))
            p.drawText(QRectF(x + 11, 0, w + 4, H), Qt.AlignmentFlag.AlignVCenter, label)
            x += w + 34
        p.setPen(QPen(qcol(C.TEXT_DIM)))
        p.drawText(QRectF(0, 0, W - 14, H), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                   self._right)
        p.end()


def _pal(colour):
    if isinstance(colour, str) and colour and not colour.startswith("#"):
        return getattr(C, colour, None)
    return colour


class CommandFrame(QWidget):

    def __init__(self, parent=None, height: int = 40):
        super().__init__(parent)
        self.setFixedHeight(height)
        app = QApplication.instance()
        if app is not None:
            app.focusChanged.connect(self._on_focus)

    def _on_focus(self, *_a):
        try:
            self.update()
        except RuntimeError:
            pass

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        fw = QApplication.focusWidget()
        focus = fw is not None and self.isAncestorOf(fw)
        p.setBrush(QBrush(blend(C.PRI, 0.10 if focus else 0.06)))
        p.setPen(QPen(blend(C.PRI, 0.95 if focus else 0.5), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), CORNER_R, CORNER_R)
        p.end()


class CommandInput(QTextEdit):
    """Kotak ketik multi-baris: Enter mengirim, Shift+Enter menambah baris.

    Word wrap selebar kolom supaya perintah panjang terlihat penuh, bukan
    terpotong seperti QLineEdit satu baris yang lama.
    """

    submitted = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(False)
        self.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTabChangesFocus(True)

    def keyPressEvent(self, e):
        if (e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and not (e.modifiers() & Qt.KeyboardModifier.ShiftModifier)):
            e.accept()
            self.submitted.emit()
            return
        super().keyPressEvent(e)


class RoutineRow(QWidget):

    clicked = pyqtSignal(str)
    toggled = pyqtSignal(str, bool)
    delete_requested = pyqtSignal(str)
    SWITCH_W = 30
    DEL_W = 16

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._routine: dict | None = None

    def set_routine(self, routine: dict | None) -> None:
        self._routine = routine
        self.update()

    def mousePressEvent(self, e):
        r = self._routine
        if not r or e.button() != Qt.MouseButton.LeftButton:
            return
        x = e.position().x()
        if x >= self.width() - self.SWITCH_W - 6:
            self.toggled.emit(r["id"], not r.get("enabled"))
        elif not r.get("system") and x >= self.width() - self.SWITCH_W - self.DEL_W - 8:
            self.delete_requested.emit(r["id"])
        else:
            self.clicked.emit(r["id"])

    def enterEvent(self, e):
        super().enterEvent(e)
        self.update()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self.update()

    def paintEvent(self, _):
        r = self._routine
        p = QPainter(self)
        if not p.isActive() or not r:
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W = self.width()
        on = bool(r.get("enabled"))
        col = qcol(C.GREEN if on else C.TEXT_DIM)
        if self.underMouse():
            p.fillRect(self.rect(), blend(C.PRI, 0.08))

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(col))
        p.drawEllipse(QPointF(5, 11), 3, 3)

        sx = W - self.SWITCH_W
        p.setPen(QPen(blend(col, 0.75 if on else 0.45), 1))
        p.setBrush(QBrush(blend(col, 0.22 if on else 0.05)))
        p.drawRoundedRect(QRectF(sx + 0.5, 4.5, self.SWITCH_W - 1, 13), 6.5, 6.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(col))
        p.drawEllipse(QRectF(sx + self.SWITCH_W - 12 if on else sx + 3, 7, 9, 8))

        # × delete, left of the switch — built-in routines can only be turned
        # off, so they get no delete button at all.
        deletable = not r.get("system")
        if deletable:
            p.setFont(px_font(12, QFont.Weight.DemiBold))
            p.setPen(QPen(qcol(C.RED if self.underMouse() else C.TEXT_DIM)))
            p.drawText(QRectF(W - self.SWITCH_W - self.DEL_W - 4, 1, self.DEL_W, 18),
                       Qt.AlignmentFlag.AlignCenter, "×")

        p.setFont(px_font(11, QFont.Weight.DemiBold))
        p.setPen(QPen(qcol(C.WHITE if on else C.TEXT_DIM)))
        room = max(10, int(W - 14 - self.SWITCH_W - 8 - (self.DEL_W + 4 if deletable else 0)))
        p.drawText(QRectF(14, 1, room, 20), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(r.get("name") or "", Qt.TextElideMode.ElideRight, room))

        p.setFont(px_font(10))
        p.setPen(QPen(qcol(C.TEXT_DIM)))
        p.drawText(QRectF(14, 21, W - 14, 16), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(r.get("_when") or "", Qt.TextElideMode.ElideRight, int(W - 14)))
        p.end()


class TaskRow(QWidget):

    clicked = pyqtSignal(str)
    delete_requested = pyqtSignal(str)
    open_requested = pyqtSignal(str)
    DEL_W = 18
    OPEN_W = 44
    _COLOURS = {"running": "PRI", "queued": "TEXT_DIM", "scheduled": "ACC2",
                "waiting_quota": "ACC", "done": "GREEN", "failed": "RED", "cancelled": "TEXT_DIM"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(46)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._task: dict | None = None

    def set_task(self, task: dict | None) -> None:
        self._task = task
        self.update()

    def _has_openable(self, t: dict | None) -> bool:
        if not t or t.get("status") != "done":
            return False
        return bool(str(t.get("report") or "").strip())

    def mousePressEvent(self, e):
        # A record without an id is neither clickable nor deletable: a row
        # painted from a half-written task file must not take the panel down.
        t = self._task or {}
        tid = str(t.get("id") or "")
        if tid and e.button() == Qt.MouseButton.LeftButton:
            x = e.position().x()
            if x >= self.width() - self.DEL_W - 2:
                self.delete_requested.emit(tid)
            elif self._has_openable(t) and e.position().y() >= 22 and x >= self.width() - self.OPEN_W - 4:
                self.open_requested.emit(str(t.get("report") or ""))
            else:
                self.clicked.emit(tid)

    def enterEvent(self, e):
        super().enterEvent(e)
        self.update()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self.update()

    def _state_text(self, t: dict) -> str:
        # A job the user stopped says DIBATALKAN: the engine puts that on
        # status_label. Plain "BERHENTI" left the user guessing whether the
        # render stopped because it was told to or because it broke.
        label = str(t.get("status_label") or "").strip()
        if label:
            return label
        s = str(t.get("status") or "")
        used = float((t.get("used") or {}).get("seconds") or 0.0) / 60
        budget = int((t.get("budget") or {}).get("minutes") or 0) or 1
        if s == "running":
            return f"{used:.0f}/{budget}mnt"
        if s == "scheduled":
            return time.strftime("%H:%M", time.localtime(t.get("not_before") or 0))
        return {"waiting_quota": "TUNGGU", "queued": "ANTRI", "done": "SELESAI",
                "failed": "GAGAL", "cancelled": "BERHENTI"}.get(s, (s.upper() or "—"))

    def paintEvent(self, _):
        t = self._task
        p = QPainter(self)
        if not p.isActive() or not t:
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        col = qcol(getattr(C, self._COLOURS.get(t.get("status") or "", "PRI")))
        if self.underMouse():
            p.fillRect(self.rect(), blend(C.PRI, 0.08))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(col))
        p.drawEllipse(QPointF(5, 10), 3, 3)

        # The × delete button owns the far right; the status text sits to its
        # left so SELESAI / BERHENTI never overlap it.
        p.setFont(px_font(12, QFont.Weight.DemiBold))
        p.setPen(QPen(qcol(C.RED if self.underMouse() else C.TEXT_DIM)))
        p.drawText(QRectF(W - self.DEL_W, 1, self.DEL_W - 2, 18),
                   Qt.AlignmentFlag.AlignCenter, "×")

        p.setFont(px_font(10, mono=True))
        state = self._state_text(t)
        sw = p.fontMetrics().horizontalAdvance(state) + 4
        p.setPen(QPen(col))
        p.drawText(QRectF(W - self.DEL_W - 4 - sw, 1, sw, 18),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, state)

        p.setFont(px_font(11, QFont.Weight.DemiBold))
        p.setPen(QPen(qcol(C.WHITE)))
        room = max(10, int(W - 16 - sw - self.DEL_W - 10))
        p.drawText(QRectF(14, 1, room, 18), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(t.get("title") or "", Qt.TextElideMode.ElideRight, room))

        budget = max(1.0, float((t.get("budget") or {}).get("minutes") or 1) * 60.0)
        detik = float((t.get("used") or {}).get("seconds") or 0.0)
        frac = 1.0 if t.get("status") == "done" else min(1.0, detik / budget)
        p.fillRect(QRectF(14, 22, W - 14, 3), blend(C.PRI, 0.12))
        if frac > 0:
            p.fillRect(QRectF(14, 22, (W - 14) * frac, 3), col)

        openable = self._has_openable(t)
        last_w = int(W - 14 - (self.OPEN_W + 6 if openable else 0))
        last = ""
        for ev in reversed(t.get("events") or []):
            if ev.get("kind") in ("progress", "tool", "note", "finding") or \
                    t.get("status") in ("failed", "waiting_quota"):
                last = ev.get("text") or ""
                break
        p.setFont(px_font(10))
        p.setPen(QPen(qcol(C.TEXT_DIM)))
        p.drawText(QRectF(14, 27, max(20, last_w), 16), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(last, Qt.TextElideMode.ElideRight, max(20, last_w)))

        if openable:
            br = QRectF(W - self.OPEN_W - 2, 27, self.OPEN_W, 16)
            p.setPen(QPen(qcol(C.PRI), 1.0))
            p.setBrush(QBrush(blend(C.PRI, 0.16 if self.underMouse() else 0.08)))
            p.drawRoundedRect(br, 3, 3)
            p.setFont(px_font(8.5, QFont.Weight.DemiBold, spacing=0.6))
            p.setPen(QPen(qcol(C.WHITE)))
            p.drawText(br, Qt.AlignmentFlag.AlignCenter, "BUKA")
        p.end()


# ── Mark 58 Deck ──────────────────────────────────────────────────────────────

class AppTiles(QWidget):

    picked = pyqtSignal(str)
    COLS, MOST = 2, 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(6)
        self._tiles: list[QPushButton] = []
        for i in range(self.MOST):
            b = QPushButton()
            b.setFixedHeight(30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFont(px_font(9, QFont.Weight.DemiBold, spacing=1.2))
            b.clicked.connect(lambda _=False, i=i: self._click(i))
            b.hide()
            self._grid.addWidget(b, i // self.COLS, i % self.COLS)
            self._tiles.append(b)
        self._names: list[str] = []
        self._empty = QLabel("Tidak ada aplikasi lain yang terbuka.")
        self._empty.setFont(px_font(10))
        self._empty.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        self._grid.addWidget(self._empty, self.MOST, 0, 1, self.COLS)

    def _click(self, i: int) -> None:
        if i < len(self._names):
            self.picked.emit(self._names[i])

    def set_apps(self, apps: list) -> None:
        apps = list(apps)[:self.MOST]
        self._names = [a[0] for a in apps]
        for i, b in enumerate(self._tiles):
            if i < len(apps):
                name, minimized = apps[i]
                room = max(40, (self.width() - self._grid.spacing()) // self.COLS - 18)
                b.setText(b.fontMetrics().elidedText(name.upper(), Qt.TextElideMode.ElideRight, room))
                b.setToolTip(f"{name}{' (diminimalkan)' if minimized else ''} - klik untuk menampilkan ke depan")
                edge = C.TEXT_DIM if minimized else C.BORDER_B
                b.setStyleSheet(
                    f"QPushButton {{ color: {C.WHITE if not minimized else C.TEXT_DIM}; "
                    f"background: {with_alpha(C.PRI, 0.05).name(QColor.NameFormat.HexArgb)}; "
                    f"border: 1px solid {edge}; border-radius: {CORNER_R}px; padding: 0 6px; }}"
                    f"QPushButton:hover {{ border-color: {C.PRI}; color: {C.WHITE}; }}")
                b.show()
            else:
                b.hide()
        self._empty.setVisible(not apps)


class FrameDecor(QWidget):

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        parent.installEventFilter(self)
        self.setGeometry(parent.rect())
        self.raise_()

    def eventFilter(self, obj, event):
        if obj is self.parent() and event.type() in (QEvent.Type.Resize, QEvent.Type.Show,
                                                     QEvent.Type.ChildAdded, QEvent.Type.LayoutRequest):
            self.setGeometry(obj.rect())
            self.raise_()
        return False

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        p.setPen(QPen(with_alpha(C.PRI, 0.030), 1))
        y = 2.0
        while y < H:
            p.drawLine(QLineF(1, y, W - 1, y))
            y += 3.0
        p.setPen(QPen(with_alpha(C.PRI, 0.30), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), CORNER_R, CORNER_R)
        k = min(18.0, W / 8, H / 8)
        r_off = float(CORNER_R) + 1.0
        p.setPen(QPen(qcol(C.PRI), 2.0))
        for (x, y, dx, dy) in ((1, 1, 1, 1), (W - 1, 1, -1, 1), (1, H - 1, 1, -1), (W - 1, H - 1, -1, -1)):
            p.drawLine(QLineF(x + dx * r_off, y, x + dx * (r_off + k), y))
            p.drawLine(QLineF(x, y + dy * r_off, x, y + dy * (r_off + k)))
        top = QLinearGradient(0, 0, W, 0)
        top.setColorAt(0.0, with_alpha(C.PRI, 0.0))
        top.setColorAt(0.5, with_alpha(C.PRI, 0.8))
        top.setColorAt(1.0, with_alpha(C.PRI, 0.0))
        p.setPen(QPen(QBrush(top), 1.4))
        p.drawLine(QLineF(W * 0.25, 1.0, W * 0.75, 1.0))
        p.end()


# ── Spatial layout: the centre column's glass frame and state line ───────────

class _GlassEdge(FrameDecor):
    """The antialiased rounded border of a GlassFrame, painted above its
    children so the HUD's opaque canvas can never cover the frame."""

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        from gui.look import LOOK
        W, H = self.width(), self.height()
        r = QRectF(0.5, 0.5, W - 1, H - 1)
        path = QPainterPath()
        path.addRoundedRect(r, GlassFrame.RADIUS, GlassFrame.RADIUS)
        g = LOOK.glow
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(with_alpha(C.PRI, min(0.20, 0.07 * g)), 3))
        p.drawPath(path)
        p.setPen(QPen(with_alpha(C.PRI, min(0.75, 0.30 + 0.18 * g)), 1.2))
        p.drawPath(path)
        sheen = QLinearGradient(0, 0, W, 0)
        sheen.setColorAt(0.0, with_alpha(C.PRI, 0.0))
        sheen.setColorAt(0.5, with_alpha(C.WHITE, min(0.55, 0.22 * g)))
        sheen.setColorAt(1.0, with_alpha(C.PRI, 0.0))
        p.setPen(QPen(QBrush(sheen), 1.4))
        p.drawLine(QLineF(W * 0.22, 1.5, W * 0.78, 1.5))
        p.end()


class GlassFrame(QWidget):
    """A softly rounded, translucent dark card — the centre column's frame.

    Paint-only glassmorphism: the fill reads the PANEL GLASS slider, the
    sheen reads GLOW, and the colour comes from the palette at paint time,
    so every APPEARANCE change (including the live colour re-theme) shows
    on the next frame without anything being rebuilt. A rounded mask keeps
    the children inside the curve."""

    RADIUS = float(CORNER_R)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._edge = _GlassEdge(self)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, self.width(), self.height()),
                            self.RADIUS, self.RADIUS)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        from gui.look import LOOK
        W, H = self.width(), self.height()
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, W, H), self.RADIUS, self.RADIUS)
        p.fillPath(path, with_alpha(C.BG, min(0.94, 0.45 + 0.35 * LOOK.glass)))
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0.0, with_alpha(C.PRI, min(0.10, 0.05 * LOOK.glow)))
        g.setColorAt(0.4, with_alpha(C.PRI, 0.0))
        p.fillPath(path, QBrush(g))
        p.end()


# ── Mark LVIII: Holographic Logo Projector — the CENTRE "LOGO" mode ───────────

def load_logo_pixmap(path: str) -> QPixmap:
    """Load a logo picture (PNG / JPG / WebP / SVG) into a QPixmap with its
    transparency intact. A null pixmap means 'could not read it'."""
    try:
        p = Path(path)
        if not p.is_file():
            return QPixmap()
        if p.suffix.lower() == ".svg":
            if QSvgRenderer is None:
                return QPixmap()
            renderer = QSvgRenderer(str(p))
            if not renderer.isValid():
                return QPixmap()
            pm = QPixmap(512, 512)
            pm.fill(Qt.GlobalColor.transparent)
            pt = QPainter(pm)
            renderer.render(pt)
            pt.end()
            return pm
        return QPixmap(str(p))
    except Exception:
        return QPixmap()


class LogoCore(QWidget):
    """The holographic logo projector: concentric radar rings turning slowly
    with a degree scale, eight orbital percentage dots, and the custom logo
    (or the painted AL emblem) glowing in the theme colour at the centre.
    The glow breathes with the live audio level HudCanvas feeds via
    set_level(). The picture is chosen in the ATUR → CUSTOMISE modal (or
    dropped straight onto the centre); the radar area itself stays clean —
    only the rings, the logo and the label under it are painted.

    A child of HudCanvas covering the band above the state line, shown only
    while hud_style == 'logo'. Transparent, so the window's ground shows
    through it like every other painted piece."""

    logo_changed = pyqtSignal(str)   # a new logo was imported (its saved path)
    logo_failed  = pyqtSignal(str)   # why an import was refused

    _DOT_BASE = (98, 86, 92, 78, 88, 95, 83, 90)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._level    = 0.0
        self._amp      = 0.0
        self._phase    = 0.0
        self._state    = "INITIALISING"
        self._speaking = False
        self._muted    = False
        self._variant  = "logo"  # "logo" | "gyro" | "crystal" | "holo"
        self._holo_pm  = None
        self._holo_movie = None
        self._holo_movie_path = ""
        self._holo_frames = []
        self._holo_delays = []
        self._holo_idx = 0
        self._holo_dir = 1
        self._holo_acc = 0.0
        self._holo_checked = False
        self._holo_scaled = None
        self._holo_key = None
        self._holo_pts = [(i * 0.6180339 % 1.0, (i * 0.381966 % 1.0), 0.35 + (i % 5) * 0.16, 1.0 + (i % 3) * 0.6) for i in range(36)]
        self._drag_over = False
        self._pm        = QPixmap()
        self._logo_path = ""
        self._scaled     = None
        self._scaled_key = None
        self._step_t = time.time()

        self._scale = 100
        try:
            from memory.config_manager import get_logo_scale
            self._scale = get_logo_scale()
        except Exception:
            pass

        path = resolve_logo_path()
        if path:
            pm = load_logo_pixmap(path)
            if not pm.isNull():
                self._pm, self._logo_path = pm, path

        self._tmr = QTimer(self)
        self._tmr.timeout.connect(self._step)
        self._tmr.start(33)

    # ── feed from HudCanvas (Qt thread) ──────────────────────────────────────
    def set_level(self, level: float) -> None:
        try:
            self._level = max(0.0, min(1.0, float(level)))
        except (TypeError, ValueError):
            pass

    def set_state(self, state: str, speaking: bool, muted: bool) -> None:
        self._state = str(state or "").upper()
        self._speaking = bool(speaking)
        self._muted = bool(muted)

    def set_variant(self, variant: str) -> None:
        v = str(variant or "logo").strip().lower()
        if v not in ("logo", "gyro", "crystal", "holo"):
            v = "logo"
        if v != self._variant:
            self._variant = v
            if self._holo_movie is not None:
                if v == "holo" and self.isVisible():
                    self._holo_movie.setPaused(False)
                else:
                    self._holo_movie.setPaused(True)
            self.update()

    def _step(self):
        if not self.isVisible():
            if self._holo_movie is not None and self._holo_movie.state() == QMovie.MovieState.Running:
                self._holo_movie.setPaused(True)
            self._step_t = time.time()
            return
        if self._variant == "holo" and self._holo_movie is not None:
            if self._holo_movie.state() != QMovie.MovieState.Running:
                self._holo_movie.setPaused(False)
        now = time.time()
        dt = min(0.10, max(0.0, now - self._step_t))
        self._step_t = now
        from gui.look import LOOK
        if self._variant == "holo" and len(self._holo_frames) > 1 and LOOK.motion > 0.0:
            self._holo_acc += dt * LOOK.motion
            delay = self._holo_delays[self._holo_idx]
            guard = 0
            while self._holo_acc >= delay and guard < 6:
                self._holo_acc -= delay
                guard += 1
                nxt = self._holo_idx + self._holo_dir
                if nxt >= len(self._holo_frames):
                    self._holo_dir = -1
                    nxt = max(0, len(self._holo_frames) - 2)
                elif nxt < 0:
                    self._holo_dir = 1
                    nxt = min(len(self._holo_frames) - 1, 1)
                self._holo_idx = nxt
                delay = self._holo_delays[self._holo_idx]
        self._phase += dt * 2.0 * LOOK.motion
        self._amp += (self._level - self._amp) * 0.35
        self.update()

    def core_geometry(self):
        """(cx, cy, r) of the ring stack in this widget's space — HudCanvas
        hands it to the window so the panel connectors land on the rings."""
        W, H = self.width(), self.height()
        avail = max(80.0, H - 16.0)
        r = min(W * 0.38, avail * 0.46)
        return W / 2, avail / 2 + 4.0, r

    # ── upload / replace (driven by the ATUR → CUSTOMISE modal) ──────────────
    def import_logo(self, path: str) -> bool:
        """Validate the picture, copy it into assets/, remember it in the
        config and show it at once. Never raises — failures emit logo_failed."""
        try:
            src = Path(path)
            ext = src.suffix.lower()
            if ext not in LOGO_IMAGE_EXTS:
                self.logo_failed.emit(f"format '{ext or '?'}' tidak didukung")
                return False
            pm = load_logo_pixmap(str(src))
            if pm.isNull():
                self.logo_failed.emit(f"'{src.name}' tidak dapat dibaca sebagai gambar")
                return False
            ASSETS_DIR.mkdir(parents=True, exist_ok=True)
            dest = ASSETS_DIR / ("custom_logo" + (".jpg" if ext == ".jpeg" else ext))
            if src.resolve() != dest.resolve():
                import shutil
                shutil.copyfile(src, dest)
            for old in ASSETS_DIR.glob("custom_logo.*"):
                if old != dest and old.suffix.lower() in LOGO_IMAGE_EXTS:
                    try:
                        old.unlink()
                    except OSError:
                        pass
            from memory.config_manager import save_custom_logo_path
            save_custom_logo_path(str(dest))
            self._pm, self._logo_path = pm, str(dest)
            self._scaled = None
            self.update()
            self.logo_changed.emit(str(dest))
            return True
        except Exception as e:
            self.logo_failed.emit(str(e))
            return False

    def set_scale(self, percent) -> None:
        """Resize the logo inside the radar rings (60–110 %) and repaint at
        once — the ATUR modal calls this live while the slider moves."""
        try:
            v = int(round(float(percent)))
        except (TypeError, ValueError):
            return
        v = max(60, min(110, v))
        if v != self._scale:
            self._scale = v
            self._scaled = None
            self.update()

    def reset_logo(self) -> None:
        """Back to the painted AL emblem: forget the saved path, remove the
        copied assets/custom_logo.* files, reset the scale and repaint at
        once. Never raises."""
        try:
            from memory.config_manager import save_custom_logo_path, save_logo_scale
            save_custom_logo_path("")
            save_logo_scale(100)
        except Exception:
            pass
        for old in ASSETS_DIR.glob("custom_logo.*"):
            if old.suffix.lower() in LOGO_IMAGE_EXTS:
                try:
                    old.unlink()
                except OSError:
                    pass
        self._pm, self._logo_path = QPixmap(), ""
        self._scaled = None
        self._scaled_key = None
        self._scale = 100
        self.update()

    _HOLO_EXTS = (".gif", ".png", ".jpg", ".jpeg", ".webp")

    def _clear_holo_cache(self) -> None:
        if self._holo_movie is not None:
            try:
                self._holo_movie.stop()
                self._holo_movie.deleteLater()
            except Exception:
                pass
            self._holo_movie = None
        self._holo_movie_path = ""
        self._holo_frames = []
        self._holo_delays = []
        self._holo_idx = 0
        self._holo_dir = 1
        self._holo_acc = 0.0
        self._holo_pm = None
        self._holo_scaled = None
        self._holo_key = None
        self._holo_checked = False

    def import_holo_avatar(self, path: str) -> bool:
        """Validate a JPG/PNG/GIF/WebP file, copy it into assets/holo_avatar.<ext>,
        clear old holo_avatar.* files, and reload immediately without restart."""
        try:
            src = Path(path)
            ext = src.suffix.lower()
            if ext not in self._HOLO_EXTS:
                self.logo_failed.emit(f"format hologram '{ext or '?'}' tidak didukung")
                return False
            if ext == ".gif":
                test_mv = QMovie(str(src))
                ok = test_mv.isValid()
                test_mv.deleteLater()
                if not ok:
                    self.logo_failed.emit(f"'{src.name}' tidak dapat dibaca sebagai GIF")
                    return False
            else:
                pm = load_logo_pixmap(str(src))
                if pm.isNull():
                    self.logo_failed.emit(f"'{src.name}' tidak dapat dibaca sebagai gambar")
                    return False
            ASSETS_DIR.mkdir(parents=True, exist_ok=True)
            norm_ext = ".jpg" if ext == ".jpeg" else ext
            dest = ASSETS_DIR / f"holo_avatar{norm_ext}"
            if src.resolve() != dest.resolve():
                import shutil
                shutil.copyfile(src, dest)
            for old in ASSETS_DIR.glob("holo_avatar.*"):
                if old.resolve() != dest.resolve():
                    try:
                        old.unlink()
                    except OSError:
                        pass
            self._clear_holo_cache()
            self.update()
            self.logo_changed.emit(str(dest))
            return True
        except Exception as e:
            self.logo_failed.emit(str(e))
            return False

    def reset_holo_avatar(self) -> None:
        """Remove custom holo_avatar.* files and fall back to logo/emblem."""
        for old in ASSETS_DIR.glob("holo_avatar.*"):
            try:
                old.unlink()
            except OSError:
                pass
        self._clear_holo_cache()
        self.update()

    # ── drag & drop a picture straight onto the centre ───────────────────────
    def _droppable(self, e) -> str:
        if not e.mimeData().hasUrls():
            return ""
        allowed = self._HOLO_EXTS if self._variant == "holo" else LOGO_IMAGE_EXTS
        for url in e.mimeData().urls():
            p = url.toLocalFile()
            if p and Path(p).suffix.lower() in allowed:
                return p
        return ""

    def dragEnterEvent(self, e: QDragEnterEvent):
        if self._droppable(e):
            e.acceptProposedAction()
            self._drag_over = True
            self.update()

    def dragLeaveEvent(self, e):
        self._drag_over = False
        self.update()

    def dropEvent(self, e: QDropEvent):
        self._drag_over = False
        path = self._droppable(e)
        if path:
            e.acceptProposedAction()
            if self._variant == "holo":
                self.import_holo_avatar(path)
            else:
                self.import_logo(path)
        self.update()

    # ── paint ────────────────────────────────────────────────────────────────
    def _colours(self):
        if self._muted:
            return qcol(C.MUTED_C), qcol(C.MUTED_C)
        if self._speaking:
            return qcol(C.PRI), qcol(C.AMB)
        if self._state in ("THINKING", "PROCESSING"):
            return qcol(C.PRI), qcol(C.ACC2)
        if self._state == "LISTENING":
            return qcol(C.PRI), qcol(C.GREEN)
        return qcol(C.PRI), qcol(C.PRI)

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        from gui.look import LOOK
        W, H = self.width(), self.height()
        cx, cy, r = self.core_geometry()
        if r < 24:
            p.end()
            return
        main, acc = self._colours()
        amp, t, gk = self._amp, self._phase, LOOK.glow
        pulse = 0.5 + 0.5 * math.sin(t * 2.2)

        if self._variant == "gyro":
            self._paint_gyro_3d(p, cx, cy, r, main, acc, amp, t, pulse, gk, W)
            p.end()
            return
        if self._variant == "crystal":
            self._paint_crystal_3d(p, cx, cy, r, main, acc, amp, t, pulse, gk, W)
            p.end()
            return
        if self._variant == "holo":
            self._paint_holo_avatar(p, cx, cy, r, main, acc, amp, t, pulse, gk, W)
            p.end()
            return

        def arc(rad, width, start, span, col, alpha):
            p.setPen(QPen(with_alpha(col, max(0.0, min(1.0, alpha))), width))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(cx - rad, cy - rad, rad * 2, rad * 2),
                      int(start * 16), int(span * 16))

        # ambient neon glow — breathes with the voice
        ga = min(0.55, (0.10 + 0.10 * pulse + 0.45 * amp) * gk)
        g = QRadialGradient(cx, cy, r * 1.25)
        g.setColorAt(0.0, with_alpha(acc if self._speaking else main, ga))
        g.setColorAt(0.55, with_alpha(main, ga * 0.35))
        g.setColorAt(1.0, with_alpha(main, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), r * 1.25, r * 1.25)

        # outer bearing scale, turning slowly
        rot = t * 4.0
        p.setPen(QPen(with_alpha(main, 0.35), 1))
        for i in range(120):
            a = math.radians(i * 3 + rot - 90)
            r0 = r * (0.94 if i % 10 == 0 else 0.97)
            p.drawLine(QLineF(cx + math.cos(a) * r0, cy + math.sin(a) * r0,
                              cx + math.cos(a) * r, cy + math.sin(a) * r))
        p.setPen(QPen(with_alpha(main, 0.30), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), r, r)
        if r > 110:
            p.setFont(px_font(10, mono=True))
            p.setPen(QPen(with_alpha(main, 0.55)))
            for deg in range(0, 360, 30):
                a = math.radians(deg - 90)
                tx, ty = cx + math.cos(a) * r * 1.07, cy + math.sin(a) * r * 1.07
                p.drawText(QRectF(tx - 16, ty - 7, 32, 14),
                           Qt.AlignmentFlag.AlignCenter, f"{deg:03d}")

        # segmented middle ring + two bright runners
        seg_r = r * 0.86
        for i in range(24):
            arc(seg_r, max(2.0, r * 0.014), i * 15 - t * 8, 9.0, main,
                0.20 + (0.30 if i % 4 == 0 else 0.0))
        arc(seg_r, 2.2, t * 26, 70, acc, 0.85)
        arc(seg_r, 2.2, t * 26 + 180, 70, acc, 0.85)

        # inner radar sweep
        sweep_r = r * 0.72
        cg = QConicalGradient(cx, cy, -((t * 40.0) % 360.0))
        cg.setColorAt(0.0, with_alpha(main, 0.20))
        cg.setColorAt(0.12, with_alpha(main, 0.0))
        cg.setColorAt(1.0, with_alpha(main, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(cg))
        p.drawEllipse(QPointF(cx, cy), sweep_r, sweep_r)
        arc(sweep_r, 1.0, 0, 360, main, 0.25)

        # eight orbital percentage dots
        orb_r = r * 0.79
        p.setFont(px_font(10, mono=True))
        for i, base in enumerate(self._DOT_BASE):
            a = math.radians(i * 45 + t * 6.0 - 90)
            dx, dy = cx + math.cos(a) * orb_r, cy + math.sin(a) * orb_r
            val = max(0, min(100, int(base + math.sin(t * 1.3 + i) * 2 + amp * 5)))
            dg = QRadialGradient(dx, dy, 7)
            dg.setColorAt(0.0, with_alpha(C.WHITE, 0.9))
            dg.setColorAt(0.4, with_alpha(acc, 0.6))
            dg.setColorAt(1.0, with_alpha(acc, 0.0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(dg))
            p.drawEllipse(QPointF(dx, dy), 6 + 2 * amp, 6 + 2 * amp)
            p.setPen(QPen(with_alpha(main, 0.75)))
            lx = cx + math.cos(a) * (orb_r + 13)
            ly = cy + math.sin(a) * (orb_r + 13)
            p.drawText(QRectF(lx - 15, ly - 6, 30, 12),
                       Qt.AlignmentFlag.AlignCenter, f"{val}%")

        # the centre disc the logo sits on
        inner = r * 0.52
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(with_alpha(C.BG, 0.88)))
        p.drawEllipse(QPointF(cx, cy), inner, inner)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(with_alpha(main, min(1.0, 0.45 + 0.5 * amp + 0.15 * pulse)),
                      2.0 + 2.5 * amp))
        p.drawEllipse(QPointF(cx, cy), inner, inner)
        p.setPen(QPen(with_alpha(main, 0.20), 1))
        p.drawEllipse(QPointF(cx, cy), inner * 1.08, inner * 1.08)

        lr = inner * 0.86 * (self._scale / 100.0)
        if not self._pm.isNull():
            # neon halo behind the picture, pulsing with the voice
            lg = QRadialGradient(cx, cy, lr * 1.3)
            lg.setColorAt(0.0, with_alpha(main, min(0.6, 0.20 + 0.5 * amp)))
            lg.setColorAt(1.0, with_alpha(main, 0.0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(lg))
            p.drawEllipse(QPointF(cx, cy), lr * 1.3, lr * 1.3)
            d = max(8, int(lr * 2))
            key = (d, self._logo_path, self._scale)
            if self._scaled is None or self._scaled_key != key:
                self._scaled = self._pm.scaled(
                    d, d, Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
                self._scaled_key = key
            p.save()
            clip = QPainterPath()
            clip.addEllipse(QPointF(cx, cy), lr, lr)
            p.setClipPath(clip)
            p.drawPixmap(QPointF(cx - self._scaled.width() / 2,
                                 cy - self._scaled.height() / 2), self._scaled)
            p.restore()
        else:
            self._paint_emblem(p, cx, cy, lr, main, amp, t)

        # the small label under the logo
        p.setFont(px_font(10, QFont.Weight.DemiBold, spacing=3))
        p.setPen(QPen(with_alpha(C.TEXT_MED, 0.9)))
        p.drawText(QRectF(cx - r, cy + inner + 8, r * 2, 16),
                   Qt.AlignmentFlag.AlignCenter, LOGO_LABEL)

        if self._drag_over:
            p.setBrush(QBrush(with_alpha(C.PRI, 0.08)))
            p.setPen(QPen(with_alpha(C.PRI, 0.9), 1.6, Qt.PenStyle.DashLine))
            p.drawEllipse(QPointF(cx, cy), r * 1.1, r * 1.1)
            p.setFont(px_font(11, QFont.Weight.DemiBold, spacing=2))
            p.setPen(QPen(qcol(C.WHITE)))
            p.drawText(QRectF(0, 4, W, 20), Qt.AlignmentFlag.AlignCenter,
                       "LEPASKAN GAMBAR UNTUK MENGGANTI LOGO")
        p.end()

    def _paint_logo_center(self, p, cx, cy, inner, main, acc, amp, t, pulse, gk):
        """Shared centre logo disc + breathing halo used by all 3 core modes."""
        ga = min(0.60, (0.14 + 0.12 * pulse + 0.45 * amp) * gk)
        g = QRadialGradient(cx, cy, inner * 1.9)
        g.setColorAt(0.0, with_alpha(acc if self._speaking else main, ga))
        g.setColorAt(0.55, with_alpha(main, ga * 0.30))
        g.setColorAt(1.0, with_alpha(main, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), inner * 1.9, inner * 1.9)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(with_alpha(C.BG, 0.72)))
        p.drawEllipse(QPointF(cx, cy), inner, inner)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(with_alpha(main, min(1.0, 0.50 + 0.45 * amp + 0.15 * pulse)),
                      1.8 + 2.0 * amp))
        p.drawEllipse(QPointF(cx, cy), inner, inner)

        lr = inner * 0.88 * (self._scale / 100.0)
        if not self._pm.isNull():
            d = max(8, int(lr * 2))
            key = (d, self._logo_path, self._scale)
            if self._scaled is None or self._scaled_key != key:
                self._scaled = self._pm.scaled(
                    d, d, Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
                self._scaled_key = key
            p.save()
            clip = QPainterPath()
            clip.addEllipse(QPointF(cx, cy), lr, lr)
            p.setClipPath(clip)
            p.drawPixmap(QPointF(cx - self._scaled.width() / 2,
                                 cy - self._scaled.height() / 2), self._scaled)
            p.restore()
        else:
            self._paint_emblem(p, cx, cy, lr, main, amp, t)

    def _paint_drag_overlay(self, p, cx, cy, r, W):
        if not self._drag_over:
            return
        p.setBrush(QBrush(with_alpha(C.PRI, 0.08)))
        p.setPen(QPen(with_alpha(C.PRI, 0.9), 1.6, Qt.PenStyle.DashLine))
        p.drawEllipse(QPointF(cx, cy), r * 1.1, r * 1.1)
        p.setFont(px_font(11, QFont.Weight.DemiBold, spacing=2))
        p.setPen(QPen(qcol(C.WHITE)))
        p.drawText(QRectF(0, 4, W, 20), Qt.AlignmentFlag.AlignCenter,
                   "LEPASKAN GAMBAR UNTUK MENGGANTI LOGO")

    def _paint_gyro_3d(self, p, cx, cy, r, main, acc, amp, t, pulse, gk, W):
        """Opsi 1 — Clean 3D tilted gyroscope rings with front/back Z-depth layering."""
        # Subtle outer bearing reference ring
        p.setPen(QPen(with_alpha(main, 0.22), 1))
        for i in range(72):
            a = math.radians(i * 5 + t * 2.5 - 90)
            r0 = r * (0.95 if i % 6 == 0 else 0.975)
            p.drawLine(QLineF(cx + math.cos(a) * r0, cy + math.sin(a) * r0,
                              cx + math.cos(a) * r, cy + math.sin(a) * r))
        p.setPen(QPen(with_alpha(main, 0.16), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), r, r)
        if r > 110:
            p.setFont(px_font(10, mono=True))
            p.setPen(QPen(with_alpha(main, 0.42)))
            for deg in range(0, 360, 30):
                a = math.radians(deg - 90)
                tx, ty = cx + math.cos(a) * r * 1.07, cy + math.sin(a) * r * 1.07
                p.drawText(QRectF(tx - 16, ty - 7, 32, 14),
                           Qt.AlignmentFlag.AlignCenter, f"{deg:03d}")

        # 3 tilted 3D rings: (radius_factor, tilt_ratio, base_angle_deg, rot_speed, color_is_acc)
        rings = (
            (0.86, 0.34, 24.0,  11.0, False),
            (0.79, 0.42, -32.0, -9.0, True),
            (0.72, 0.28, 76.0,  14.0, False),
        )
        inner = r * 0.48

        def draw_half(front: bool):
            for idx, (rf, tilt, ang0, spd, is_acc) in enumerate(rings):
                rx = r * rf
                ry = rx * tilt
                col = acc if is_acc else main
                rot_deg = ang0 + t * spd
                p.save()
                p.translate(cx, cy)
                p.rotate(rot_deg)
                p.setBrush(Qt.BrushStyle.NoBrush)
                if front:
                    # soft glow stroke + crisp bright front arc
                    p.setPen(QPen(with_alpha(col, min(0.28, 0.16 * gk)), 4.5))
                    p.drawArc(QRectF(-rx, -ry, rx * 2, ry * 2), 0, 180 * 16)
                    p.setPen(QPen(with_alpha(col, min(1.0, 0.72 + 0.24 * amp)), 1.6))
                    p.drawArc(QRectF(-rx, -ry, rx * 2, ry * 2), 0, 180 * 16)
                else:
                    p.setPen(QPen(with_alpha(col, 0.26), 1.0))
                    p.drawArc(QRectF(-rx, -ry, rx * 2, ry * 2), 180 * 16, 180 * 16)

                # Orbiting particle node along the 3D ellipse
                theta = t * (0.95 + idx * 0.25) + idx * 2.1
                sn = math.sin(theta)
                on_front = sn <= 0  # Qt arc 0..180° is bottom-half? Wait: sin(a) < 0 in y-down for top
                # Keep particle strictly consistent with arc split (front=lower half in screen space)
                px = math.cos(theta) * rx
                py = math.sin(theta) * ry
                is_front_pt = py >= 0
                if is_front_pt == front:
                    pr = (4.2 + 1.6 * amp) if front else 2.2
                    pa = 0.95 if front else 0.32
                    dg = QRadialGradient(px, py, pr * 2.4)
                    dg.setColorAt(0.0, with_alpha(C.WHITE, pa))
                    dg.setColorAt(0.45, with_alpha(col, pa * 0.7))
                    dg.setColorAt(1.0, with_alpha(col, 0.0))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QBrush(dg))
                    p.drawEllipse(QPointF(px, py), pr * 2.4, pr * 2.4)
                p.restore()

        # Pass 1: back arcs behind logo
        draw_half(False)
        # Pass 2: centre logo + halo
        self._paint_logo_center(p, cx, cy, inner, main, acc, amp, t, pulse, gk)
        # Pass 3: front arcs crossing in front of logo
        draw_half(True)

        p.setFont(px_font(10, QFont.Weight.DemiBold, spacing=3))
        p.setPen(QPen(with_alpha(C.TEXT_MED, 0.9)))
        p.drawText(QRectF(cx - r, cy + r * 0.88, r * 2, 16),
                   Qt.AlignmentFlag.AlignCenter, LOGO_LABEL)
        self._paint_drag_overlay(p, cx, cy, r, W)

    def _paint_crystal_3d(self, p, cx, cy, r, main, acc, amp, t, pulse, gk, W):
        """Opsi 3 — Rotating 3D crystalline icosahedron wireframe lattice around the logo."""
        # Subtle dashed cosmic reference circle
        p.setBrush(Qt.BrushStyle.NoBrush)
        pen_ref = QPen(with_alpha(main, 0.14), 1)
        pen_ref.setDashPattern([2, 8])
        p.setPen(pen_ref)
        p.drawEllipse(QPointF(cx, cy), r * 0.98, r * 0.98)

        # Build unit icosahedron vertices & edges once per frame (only 12 vertices / 30 edges — ultra fast)
        phi = (1.0 + math.sqrt(5.0)) / 2.0
        raw_v = (
            (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
            (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
            (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
        )
        norm = math.sqrt(1.0 + phi * phi)
        verts = [(x / norm, y / norm, z / norm) for x, y, z in raw_v]
        edges = []
        for i in range(len(verts)):
            for j in range(i + 1, len(verts)):
                d = math.dist(verts[i], verts[j])
                if d < 1.15:  # exact icosahedron edge length ~1.051
                    edges.append((i, j))

        ay = t * 0.34
        ax = 0.42 + math.sin(t * 0.22) * 0.18
        cy_r, sy_r = math.cos(ay), math.sin(ay)
        cx_r, sx_r = math.cos(ax), math.sin(ax)
        rad = r * 0.88
        fov = 3.2

        proj = []
        for x, y, z in verts:
            # Rotate Y
            x1 = x * cy_r + z * sy_r
            z1 = -x * sy_r + z * cy_r
            # Rotate X
            y2 = y * cx_r - z1 * sx_r
            z2 = y * sx_r + z1 * cx_r
            scale = fov / (fov - z2 * 0.85)
            proj.append((cx + x1 * rad * scale, cy + y2 * rad * scale, z2))

        back_edges, front_edges = [], []
        for i, j in edges:
            az = (proj[i][2] + proj[j][2]) * 0.5
            (front_edges if az >= 0.0 else back_edges).append((i, j, az))

        # Pass 1: back lattice edges behind logo
        for i, j, az in back_edges:
            x0, y0, _ = proj[i]
            x1, y1, _ = proj[j]
            alpha = max(0.08, min(0.28, 0.22 + az * 0.12))
            p.setPen(QPen(with_alpha(main, alpha), 0.9))
            p.drawLine(QLineF(x0, y0, x1, y1))

        # Pass 2: centre logo + breathing aura
        inner = r * 0.44
        self._paint_logo_center(p, cx, cy, inner, main, acc, amp, t, pulse, gk)

        # Pass 3: front luminous crystal edges & glowing vertex nodes
        for i, j, az in front_edges:
            x0, y0, _ = proj[i]
            x1, y1, _ = proj[j]
            mix = max(0.0, min(1.0, az))
            col = acc if mix > 0.45 else main
            alpha = min(0.92, (0.42 + mix * 0.42) * max(0.7, gk))
            p.setPen(QPen(with_alpha(col, alpha * 0.28), 3.6))
            p.drawLine(QLineF(x0, y0, x1, y1))
            p.setPen(QPen(with_alpha(col, alpha), 1.35))
            p.drawLine(QLineF(x0, y0, x1, y1))

        for x, y, z in proj:
            depth = (z + 1.0) * 0.5  # 0 (back) .. 1 (front)
            if depth < 0.45:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(with_alpha(main, 0.28)))
                p.drawEllipse(QPointF(x, y), 2.0, 2.0)
            else:
                nr = 2.6 + depth * 2.4 + amp * 1.2
                col = acc if depth > 0.72 else main
                ng = QRadialGradient(x, y, nr * 2.5)
                ng.setColorAt(0.0, with_alpha(C.WHITE, 0.95))
                ng.setColorAt(0.4, with_alpha(col, 0.65))
                ng.setColorAt(1.0, with_alpha(col, 0.0))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(ng))
                p.drawEllipse(QPointF(x, y), nr * 2.5, nr * 2.5)

        p.setFont(px_font(10, QFont.Weight.DemiBold, spacing=3))
        p.setPen(QPen(with_alpha(C.TEXT_MED, 0.9)))
        p.drawText(QRectF(cx - r, cy + r * 0.90, r * 2, 16),
                   Qt.AlignmentFlag.AlignCenter, LOGO_LABEL)
        self._paint_drag_overlay(p, cx, cy, r, W)

    def _load_holo_pixmap(self):
        if self._holo_frames:
            return self._holo_frames[self._holo_idx]
        if self._holo_movie is not None and self._holo_movie.isValid():
            pm = self._holo_movie.currentPixmap()
            if not pm.isNull():
                return pm
        if self._holo_checked:
            return self._holo_pm if self._holo_pm is not None else QPixmap()
        self._holo_checked = True
        for ext in (".gif", ".webp"):
            cand = ASSETS_DIR / f"holo_avatar{ext}"
            if cand.exists():
                movie = QMovie(str(cand), parent=self)
                movie.setCacheMode(QMovie.CacheMode.CacheAll)
                if movie.isValid() and movie.frameCount() != 1:
                    n = movie.frameCount()
                    if 1 < n <= 240:
                        frames, delays = [], []
                        for i in range(n):
                            if not movie.jumpToFrame(i):
                                break
                            fpm = movie.currentPixmap()
                            if not fpm.isNull():
                                frames.append(fpm.copy())
                                d_ms = movie.nextFrameDelay()
                                delays.append(max(25, d_ms if d_ms > 0 else 66) / 1000.0)
                        if len(frames) > 1:
                            movie.deleteLater()
                            self._holo_frames = frames
                            self._holo_delays = delays
                            self._holo_idx = 0
                            self._holo_dir = 1
                            self._holo_acc = 0.0
                            return frames[0]
                    self._holo_movie = movie
                    self._holo_movie_path = str(cand)
                    movie.start()
                    if self._variant != "holo" or not self.isVisible():
                        movie.setPaused(True)
                    pm = movie.currentPixmap()
                    if not pm.isNull():
                        return pm
                else:
                    movie.deleteLater()
        for name in (
            "holo_avatar.png",
            "holo_avatar.jpg",
            "holo_avatar.jpeg",
            "holo_avatar.webp",
            "holo_avatar.jpg.jpeg",
        ):
            cand = ASSETS_DIR / name
            if cand.exists():
                pm = load_logo_pixmap(str(cand))
                if not pm.isNull():
                    self._holo_pm = pm
                    return pm
        self._holo_pm = QPixmap()
        return self._holo_pm

    def _paint_holo_avatar(self, p, cx, cy, r, main, acc, amp, t, pulse, gk, W):
        """Tactical 3D Hologram Projector — emitter base, beam, sweeping scan bar,
        HUD targeting brackets, counter-rotating arcs, and voice-reactive glow."""
        from gui.look import LOOK
        motion = LOOK.motion
        ey = cy + r * 0.72

        # 1. Counter-rotating segmented outer arc gauges (replaces static circle)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for seg_idx in range(16):
            ang = seg_idx * 22.5 + t * 8.0
            a = 0.28 if seg_idx % 4 == 0 else 0.12
            p.setPen(QPen(with_alpha(main, a), 1.6 if seg_idx % 4 == 0 else 0.9))
            p.drawArc(QRectF(cx - r * 0.98, cy - r * 0.98, r * 1.96, r * 1.96),
                      int(ang * 16), int(12.0 * 16))
        for start_deg in (20, 140, 260):
            ang = start_deg - t * 14.0
            p.setPen(QPen(with_alpha(acc if self._speaking else main, 0.42 + 0.22 * amp), 1.4))
            p.drawArc(QRectF(cx - r * 1.04, cy - r * 1.04, r * 2.08, r * 2.08),
                      int(ang * 16), int(38.0 * 16))

        # Subtle upward projector light cone from emitter base
        beam = QPolygonF([
            QPointF(cx - r * 0.34, ey),
            QPointF(cx + r * 0.34, ey),
            QPointF(cx + r * 0.82, cy - r * 0.82),
            QPointF(cx - r * 0.82, cy - r * 0.82),
        ])
        bg_cone = QLinearGradient(cx, ey, cx, cy - r * 0.82)
        cone_a = min(0.28, (0.12 + 0.06 * pulse + 0.16 * amp) * max(0.7, gk))
        bg_cone.setColorAt(0.0, with_alpha(acc if self._speaking else main, cone_a))
        bg_cone.setColorAt(0.55, with_alpha(main, cone_a * 0.28))
        bg_cone.setColorAt(1.0, with_alpha(main, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(bg_cone))
        p.drawPolygon(beam)

        # Back tilted 3D halo arc behind portrait
        for rf, tilt, ang0, spd in ((0.88, 0.24, -12.0, 9.0), (0.78, 0.30, 16.0, -7.0)):
            rx, ry = r * rf, r * rf * tilt
            p.save()
            p.translate(cx, cy)
            p.rotate(ang0 + t * spd)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(with_alpha(main, 0.20), 1.0))
            p.drawArc(QRectF(-rx, -ry, rx * 2, ry * 2), 180 * 16, 180 * 16)
            p.restore()

        # 2. Draw hologram avatar with Screen blend (pure black = transparent, NO oval frame)
        pm = self._load_holo_pixmap()
        if pm.isNull():
            pm = self._pm
        d = max(16, int(r * 1.56))
        if not pm.isNull():
            key = (d, pm.cacheKey())
            if self._holo_scaled is None or self._holo_key != key:
                scaled = pm.scaled(
                    d, d, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation)
                feathered = QPixmap(scaled.size())
                feathered.fill(Qt.GlobalColor.transparent)
                fp = QPainter(feathered)
                if fp.isActive():
                    fp.drawPixmap(0, 0, scaled)
                    sw_f, sh_f = float(scaled.width()), float(scaled.height())
                    fp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
                    # Vertical feather: keep face sharp, melt shoulders smoothly into emitter base
                    vg_m = QLinearGradient(0.0, 0.0, 0.0, sh_f)
                    vg_m.setColorAt(0.0, QColor(255, 255, 255, 0))
                    vg_m.setColorAt(0.08, QColor(255, 255, 255, 255))
                    vg_m.setColorAt(0.76, QColor(255, 255, 255, 255))
                    vg_m.setColorAt(1.0, QColor(255, 255, 255, 0))
                    fp.fillRect(QRectF(0.0, 0.0, sw_f, sh_f), QBrush(vg_m))
                    # Horizontal feather: melt outer sides gently into backdrop
                    hg_m = QLinearGradient(0.0, 0.0, sw_f, 0.0)
                    hg_m.setColorAt(0.0, QColor(255, 255, 255, 0))
                    hg_m.setColorAt(0.14, QColor(255, 255, 255, 255))
                    hg_m.setColorAt(0.86, QColor(255, 255, 255, 255))
                    hg_m.setColorAt(1.0, QColor(255, 255, 255, 0))
                    fp.fillRect(QRectF(0.0, 0.0, sw_f, sh_f), QBrush(hg_m))
                    fp.end()
                self._holo_scaled = feathered
                self._holo_key = key

            # Rare quantum transmission micro-glitch horizontal offset when speaking
            gx = 0.0
            if self._speaking and amp > 0.12 and math.sin(t * 29.0) > 0.94:
                gx = (1.5 if math.sin(t * 61.0) >= 0 else -1.5) * (0.6 + amp)

            p.save()
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
            p.setOpacity(0.96)
            p.drawPixmap(QPointF(cx - self._holo_scaled.width() / 2 + gx,
                                 cy - r * 0.04 - self._holo_scaled.height() / 2),
                         self._holo_scaled)

            # Voice-reactive visor & mask energy pulse overlay
            if self._speaking and amp > 0.03:
                va = min(0.45, 0.12 + amp * 0.42)
                for dy, rw, rh in ((-r * 0.12, r * 0.34, r * 0.10), (r * 0.12, r * 0.26, r * 0.16)):
                    vg = QRadialGradient(cx, cy + dy, rw)
                    vg.setColorAt(0.0, with_alpha(acc, va))
                    vg.setColorAt(1.0, with_alpha(acc, 0.0))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QBrush(vg))
                    p.drawEllipse(QPointF(cx, cy + dy), rw, rh)
            p.restore()
        else:
            self._paint_emblem(p, cx, cy, r * 0.42, main, amp, t)

        # 3. Sweeping biometric laser scan bar across face (no oval clip)
        if motion > 0.0:
            scan_life = (t * 0.22) % 1.0
            sy = (cy - r * 0.68) + scan_life * (r * 1.32)
            sw = r * 0.66
            sa = math.sin(scan_life * math.pi) * (0.55 + 0.28 * amp)
            sg = QLinearGradient(cx, sy - 20.0, cx, sy)
            sg.setColorAt(0.0, with_alpha(main, 0.0))
            sg.setColorAt(1.0, with_alpha(acc if self._speaking else main, sa * 0.42))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(sg))
            p.drawRect(QRectF(cx - sw, sy - 20.0, sw * 2, 20.0))
            lg = QLinearGradient(cx - sw, sy, cx + sw, sy)
            lg.setColorAt(0.0, with_alpha(main, 0.0))
            lg.setColorAt(0.5, with_alpha(C.WHITE if self._speaking else main, sa))
            lg.setColorAt(1.0, with_alpha(main, 0.0))
            p.setPen(QPen(QBrush(lg), 1.4))
            p.drawLine(QLineF(cx - sw, sy, cx + sw, sy))

        # Front tilted 3D halo arcs crossing subtly in front
        for idx, (rf, tilt, ang0, spd) in enumerate(((0.88, 0.24, -12.0, 9.0), (0.78, 0.30, 16.0, -7.0))):
            rx, ry = r * rf, r * rf * tilt
            col = acc if (idx == 1 and self._speaking) else main
            p.save()
            p.translate(cx, cy)
            p.rotate(ang0 + t * spd)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(with_alpha(col, min(0.84, 0.42 + 0.32 * amp)), 1.25))
            p.drawArc(QRectF(-rx, -ry, rx * 2, ry * 2), 0, 180 * 16)
            p.restore()

        # 3D Hologram Emitter Base Rings below shoulders
        p.setBrush(Qt.BrushStyle.NoBrush)
        for rf, al, lw in ((0.64, 0.34, 1.2), (0.48, 0.56, 1.5), (0.30, 0.28, 1.0)):
            col = acc if (self._speaking and rf == 0.48) else main
            p.setPen(QPen(with_alpha(col, min(0.9, al + 0.25 * amp)), lw))
            p.drawEllipse(QPointF(cx, ey), r * rf, r * rf * 0.14)
        eg = QRadialGradient(cx, ey, r * 0.50)
        eg.setColorAt(0.0, with_alpha(acc if self._speaking else main, min(0.50, 0.22 + 0.28 * amp)))
        eg.setColorAt(1.0, with_alpha(main, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(eg))
        p.drawEllipse(QPointF(cx, ey), r * 0.50, r * 0.09)

        # 4. Tactical HUD targeting corner brackets + micro telemetry labels
        bx = r * (0.72 + 0.03 * amp)
        by_top = r * (0.76 + 0.02 * amp)
        by_bot = r * (0.66 + 0.02 * amp)
        bl = r * 0.14
        bcol = with_alpha(acc if self._speaking else main, 0.58 + 0.28 * amp)
        p.setPen(QPen(bcol, 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for sx, sy_off, dx, dy in (
            (-bx, -by_top, bl, bl),
            (bx, -by_top, -bl, bl),
            (-bx, by_bot, bl, -bl),
            (bx, by_bot, -bl, -bl),
        ):
            px0, py0 = cx + sx, cy + sy_off
            p.drawLine(QLineF(px0, py0, px0 + dx, py0))
            p.drawLine(QLineF(px0, py0, px0, py0 + dy))

        if r > 90:
            p.setFont(px_font(8, mono=True, spacing=1))
            p.setPen(QPen(with_alpha(main, 0.65)))
            p.drawText(QRectF(cx - bx + 4, cy - by_top - 14, 90, 12),
                       Qt.AlignmentFlag.AlignLeft, "BIO-LOCK")
            sync_v = int(96 + 3 * (0.5 + 0.5 * math.sin(t * 0.9)))
            p.drawText(QRectF(cx + bx - 94, cy - by_top - 14, 90, 12),
                       Qt.AlignmentFlag.AlignRight, f"SYNC {sync_v}%")

        # Volumetric rising digital data particles around the shoulders
        p.setPen(Qt.PenStyle.NoPen)
        for i, (ux, uy, sp, sz) in enumerate(self._holo_pts):
            life = (uy + t * sp * 0.22) % 1.0
            px = cx + (ux - 0.5) * r * 1.48 + math.sin(t * 1.2 + i) * 5.0
            py = ey - life * r * 1.18
            alpha = math.sin(life * math.pi) * (0.34 + 0.34 * amp)
            col = C.AMB if (i % 7 == 0 and self._speaking) else (C.GREEN if i % 4 == 0 else main)
            pr = sz * (1.0 + amp * 0.45)
            ng = QRadialGradient(px, py, pr * 2.2)
            ng.setColorAt(0.0, with_alpha(C.WHITE, alpha * 0.85))
            ng.setColorAt(0.45, with_alpha(col, alpha * 0.60))
            ng.setColorAt(1.0, with_alpha(col, 0.0))
            p.setBrush(QBrush(ng))
            p.drawEllipse(QPointF(px, py), pr * 2.2, pr * 2.2)

        p.setFont(px_font(10, QFont.Weight.DemiBold, spacing=3))
        p.setPen(QPen(with_alpha(C.TEXT_MED, 0.9)))
        p.drawText(QRectF(cx - r, cy + r * 0.88, r * 2, 16),
                   Qt.AlignmentFlag.AlignCenter, LOGO_LABEL)
        self._paint_drag_overlay(p, cx, cy, r, W)

    def _paint_emblem(self, p, cx, cy, lr, main, amp, t):
        """The default AL emblem — a geometric cyan/emerald mark, drawn when
        no custom logo has been uploaded yet."""
        g = QRadialGradient(cx, cy, lr * 1.2)
        g.setColorAt(0.0, with_alpha(C.GREEN, 0.10 + 0.30 * amp))
        g.setColorAt(1.0, with_alpha(C.GREEN, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), lr * 1.2, lr * 1.2)
        hr = lr * 0.92
        rot = t * 0.15
        hexa = QPolygonF([QPointF(cx + math.cos(rot + i * math.pi / 3) * hr,
                                  cy + math.sin(rot + i * math.pi / 3) * hr)
                          for i in range(6)])
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(with_alpha(main, 0.8), 1.6))
        p.drawPolygon(hexa)
        tri = QPolygonF([
            QPointF(cx + math.cos(-rot + i * math.tau / 3 - math.pi / 2) * hr * 0.66,
                    cy + math.sin(-rot + i * math.tau / 3 - math.pi / 2) * hr * 0.66)
            for i in range(3)])
        p.setPen(QPen(with_alpha(C.GREEN, 0.7), 1.3))
        p.drawPolygon(tri)
        p.setFont(px_font(max(14, lr * 0.62), QFont.Weight.Bold, spacing=2))
        p.setPen(QPen(qcol(C.WHITE)))
        p.drawText(QRectF(cx - lr, cy - lr, lr * 2, lr * 2),
                   Qt.AlignmentFlag.AlignCenter, "AL")


class SubsystemStrip(QWidget):
    """Empat indikator subsistem di bawah garis status tengah — SARAF, SUARA,
    MEMORI, JARINGAN — masing-masing dengan visualizer bar mini yang hidup
    saat asisten mendengar, berpikir, atau berbicara. Window memasok status,
    level audio langsung (lewat HudCanvas.on_level), dan metrik 2 detik;
    animasinya berjalan di timer sendiri dan warnanya dibaca dari palet,
    sehingga ganti tema langsung ikut tergambar ulang."""

    _BLOCKS = (("SARAF", "PRI"), ("SUARA", "GREEN"),
               ("MEMORI", "ACC2"), ("JARINGAN", "ACC"))
    _ACTIVE = ("LISTENING", "SPEAKING", "THINKING", "PROCESSING")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(34)
        self._state = "INITIALISING"
        self._level = 0.0
        self._cpu = self._mem = self._net = 0.0
        self._t = 0.0
        self._tmr = QTimer(self)
        self._tmr.timeout.connect(self._step)
        self._tmr.start(66)

    def set_state(self, state: str) -> None:
        self._state = str(state or "").upper()

    def set_level(self, level: float) -> None:
        try:
            self._level = max(0.0, min(1.0, float(level)))
        except (TypeError, ValueError):
            pass

    def set_metrics(self, cpu: float, mem: float, net_mbps: float) -> None:
        try:
            self._cpu = max(0.0, min(100.0, float(cpu)))
            self._mem = max(0.0, min(100.0, float(mem)))
            self._net = max(0.0, float(net_mbps))
        except (TypeError, ValueError):
            pass

    def _step(self):
        if not self.isVisible():
            return
        self._t += 0.066
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        active = self._state in self._ACTIVE
        gap = 6.0
        bw = (W - gap * 3) / 4
        if bw < 40:
            p.end()
            return
        t, amp = self._t, self._level
        for i, (label, ckey) in enumerate(self._BLOCKS):
            x = i * (bw + gap)
            col = qcol(getattr(C, ckey))
            p.setBrush(QBrush(with_alpha(col, 0.06 if active else 0.03)))
            p.setPen(QPen(with_alpha(col, 0.45 if active else 0.18), 1))
            p.drawRoundedRect(QRectF(x + 0.5, 0.5, bw - 1, H - 1), CORNER_R, CORNER_R)
            blink = 0.55 + 0.45 * math.sin(t * 4.0 + i) if active else 0.35
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(with_alpha(col, blink)))
            p.drawEllipse(QPointF(x + 9, 9), 2.4, 2.4)
            p.setFont(px_font(8, QFont.Weight.DemiBold, spacing=1.2))
            p.setPen(QPen(qcol(C.TEXT_MED if active else C.TEXT_DIM)))
            p.drawText(QRectF(x + 16, 2, bw - 20, 12),
                       Qt.AlignmentFlag.AlignVCenter, label)
            # per-block energy: the shared voice level, emphasised per role
            if label == "SARAF":
                energy = amp * (1.3 if self._state in ("THINKING", "PROCESSING") else 0.8)
                energy = max(energy, self._cpu / 100.0 * 0.5)
            elif label == "SUARA":
                energy = amp * (1.3 if self._state in ("SPEAKING", "LISTENING") else 0.6)
            elif label == "MEMORI":
                energy = max(amp * 0.7, self._mem / 100.0 * 0.6)
            else:                                   # JARINGAN
                energy = max(amp * 0.6, min(1.0, self._net) * 0.7)
            n = 12
            bx0 = x + 6
            step = (bw - 12) / n
            base_y = H - 6
            for j in range(n):
                if active:
                    wob = 0.35 + 0.65 * abs(math.sin(t * 5.0 + j * 0.8 + i * 1.7))
                    h = 2.0 + min(1.0, energy) * 11.0 * wob
                else:
                    h = 1.5
                p.fillRect(QRectF(bx0 + j * step, base_y - h,
                                  max(1.5, step - 2), h),
                           with_alpha(col, 0.30 + 0.55 * min(1.0, h / 13.0)))
        p.end()


# ── WhatsApp Bridge control ───────────────────────────────────────────────────

class BridgePanel(QWidget):
    """Unified floating panel — WhatsApp Bridge controls, settings, logs & live QR code.

    Consolidates the former separate BridgePanel and BridgeQrWindow into a single
    two-column overlay so users never get confused between two WA popups.
    """

    _OW = 740
    _QR_PX = 240

    qr_requested = pyqtSignal()   # kept for compatibility
    closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            BridgePanel {{
                background: rgba(2, 14, 22, 245);
                border: 1px solid {C.BORDER_B};
                border-radius: 10px;
            }}
        """)
        self._busy = False

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("◈  WHATSAPP BRIDGE  &  SCAN QR")
        title.setFont(hud_font(12, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        hdr.addWidget(title)
        hdr.addStretch()
        self._status_lbl = QLabel("STATUS: …")
        self._status_lbl.setFont(hud_font(10, QFont.Weight.Bold))
        self._status_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        hdr.addWidget(self._status_lbl)
        root.addLayout(hdr)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 0;")
        root.addWidget(sep)

        self._detail_lbl = QLabel("")
        self._detail_lbl.setFont(px_font(10))
        self._detail_lbl.setWordWrap(True)
        self._detail_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        root.addWidget(self._detail_lbl)

        # Two-column unified body: LEFT = QR Code, RIGHT = Controls + Settings + Log
        body = QHBoxLayout()
        body.setSpacing(16)

        # Left column: QR Code area
        qr_col = QVBoxLayout()
        qr_col.setSpacing(6)
        qr_hdr = QLabel("KODE QR TAUTAN WHATSAPP")
        qr_hdr.setFont(px_font(9, QFont.Weight.DemiBold, spacing=1.2))
        qr_hdr.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        qr_hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr_col.addWidget(qr_hdr)

        self._qr_lbl = QLabel("Menunggu QR dari bridge…")
        self._qr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_lbl.setFixedSize(self._QR_PX, self._QR_PX)
        self._qr_lbl.setFont(px_font(10))
        self._qr_lbl.setWordWrap(True)
        self._qr_lbl.setStyleSheet(
            f"background: #001118; color: {C.TEXT_MED}; border: 1px solid {C.BORDER_B}; "
            "border-radius: 8px; padding: 12px;")
        qr_col.addWidget(self._qr_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

        self._art = QTextEdit()
        self._art.setReadOnly(True)
        self._art.setFont(px_font(7, mono=True))
        self._art.setFixedHeight(96)
        self._art.setStyleSheet(f"""
            QTextEdit {{ background: #000d12; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 2px; }}
        """ + scroll_css())
        self._art.hide()
        qr_col.addWidget(self._art)

        hint = QLabel("Ponsel: WhatsApp → Perangkat tertaut → Tautkan perangkat, lalu pindai QR di atas.")
        hint.setFont(px_font(9))
        hint.setWordWrap(True)
        hint.setFixedWidth(self._QR_PX)
        hint.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        qr_col.addWidget(hint, alignment=Qt.AlignmentFlag.AlignCenter)
        qr_col.addStretch()
        body.addLayout(qr_col, stretch=0)

        # Right column: Power, Restart, Toggles, Log
        ctrl_col = QVBoxLayout()
        ctrl_col.setSpacing(8)

        row = QHBoxLayout(); row.setSpacing(8)
        self._power_btn = QPushButton("▶  NYALAKAN BRIDGE")
        self._power_btn.setFixedHeight(32)
        self._power_btn.setFont(px_font(10, QFont.Weight.DemiBold, spacing=1.0))
        self._power_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._power_btn.setStyleSheet(btn_css("primary"))
        self._power_btn.clicked.connect(self._toggle_power)
        row.addWidget(self._power_btn, stretch=1)
        self._restart_btn = QPushButton("⟳  RESTART")
        self._restart_btn.setFixedHeight(32)
        self._restart_btn.setFont(px_font(10, QFont.Weight.DemiBold, spacing=1.0))
        self._restart_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._restart_btn.setStyleSheet(btn_css("dim"))
        self._restart_btn.setToolTip("Restart bridge tanpa memutus tautan WhatsApp")
        self._restart_btn.clicked.connect(self._restart)
        row.addWidget(self._restart_btn, stretch=1)
        self._reset_qr_btn = QPushButton("◈  RESET QR")
        self._reset_qr_btn.setFixedHeight(32)
        self._reset_qr_btn.setFont(px_font(10, QFont.Weight.DemiBold, spacing=1.0))
        self._reset_qr_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_qr_btn.setStyleSheet(btn_css("dim"))
        self._reset_qr_btn.setToolTip("Putus sesi lama (dibackup) dan tampilkan QR code baru")
        self._reset_qr_btn.clicked.connect(self._reset_qr)
        row.addWidget(self._reset_qr_btn, stretch=1)
        ctrl_col.addLayout(row)

        self._auto_btn = QPushButton()
        self._filter_btn = QPushButton()
        self._autore_btn = QPushButton()
        for b, slot in ((self._auto_btn, self._toggle_autostart),
                        (self._filter_btn, self._toggle_filter),
                        (self._autore_btn, self._toggle_auto_restart)):
            b.setCheckable(True)
            b.setFixedHeight(28)
            b.setFont(px_font(10, QFont.Weight.DemiBold, spacing=0.8))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.toggled.connect(slot)
            ctrl_col.addWidget(b)

        log_lbl = QLabel("LOG BRIDGE")
        log_lbl.setFont(px_font(9, QFont.Weight.DemiBold, spacing=1.2))
        log_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        ctrl_col.addWidget(log_lbl)
        self._log = QTextEdit()
        self._log.setReadOnly(True)
        self._log.setFont(px_font(9, mono=True))
        self._log.document().setMaximumBlockCount(400)
        self._log.setStyleSheet(f"""
            QTextEdit {{ background: #000d12; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 4px; }}
        """ + scroll_css())
        ctrl_col.addWidget(self._log, stretch=1)

        body.addLayout(ctrl_col, stretch=1)
        root.addLayout(body, stretch=1)

        btm_row = QHBoxLayout()
        btm_row.setSpacing(8)
        self._copy_log_btn = QPushButton("SALIN LOG")
        self._copy_log_btn.setFixedHeight(30)
        self._copy_log_btn.setFont(hud_font(9))
        self._copy_log_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._copy_log_btn.setStyleSheet(btn_css("dim", align="center"))
        self._copy_log_btn.setToolTip("Salin status dan log bridge ke clipboard untuk diagnosis")
        self._copy_log_btn.clicked.connect(self._copy_diag)
        btm_row.addWidget(self._copy_log_btn, stretch=1)

        close_btn = QPushButton("×  TUTUP")
        close_btn.setFixedHeight(30)
        close_btn.setFont(hud_font(9))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(btn_css("primary", align="center"))
        close_btn.clicked.connect(self.hide)
        btm_row.addWidget(close_btn, stretch=1)
        root.addLayout(btm_row)

        self._qr_timer = QTimer(self)
        self._qr_timer.setInterval(1200)
        self._qr_timer.timeout.connect(self._refresh_qr)

        self.refresh()

    # ── manager access (never blocks the Qt thread for long) ─────────────────
    @staticmethod
    def _mgr():
        from core import bridge_manager
        return bridge_manager.manager()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self.refresh()
        self._qr_timer.start()

    def hideEvent(self, e) -> None:
        self._qr_timer.stop()
        super().hideEvent(e)
        self.closed.emit()

    def refresh(self) -> None:
        """Re-read the manager's state and QR matrix on the Qt thread."""
        try:
            mgr = self._mgr()
            snap = mgr.snapshot()
        except Exception as e:
            self.set_status("ERROR", str(e))
            return
        self.set_status(snap.get("status", "BERHENTI"), snap.get("detail", ""))
        for btn, key in ((self._auto_btn, "autostart"),
                         (self._filter_btn, "log_filter"),
                         (self._autore_btn, "auto_restart")):
            btn.blockSignals(True)
            btn.setChecked(bool(snap.get(key)))
            btn.blockSignals(False)
        self._style_switch(self._auto_btn, "MULAI SAAT APLIKASI NYALA",
                           self._auto_btn.isChecked())
        self._style_switch(self._filter_btn, "SARING LOG BISING",
                           self._filter_btn.isChecked())
        self._style_switch(self._autore_btn, "AUTO-RESTART SAAT CRASH (TAHAN SAAT QR)",
                           self._autore_btn.isChecked())
        try:
            self._log.setPlainText("\n".join(mgr.recent_log(limit=200)))
            sb = self._log.verticalScrollBar()
            sb.setValue(sb.maximum())
        except Exception:
            pass
        self._refresh_qr()

    def _refresh_qr(self) -> None:
        try:
            snap = self._mgr().qr_snapshot()
        except Exception:
            return
        status = str(snap.get("status") or "BERHENTI")
        detail = str(snap.get("detail") or "")
        age = snap.get("age")
        matrix = snap.get("matrix")
        if matrix and age is not None and age > 60.0:
            detail = (detail + " QR > 60 dtk — tekan QR BARU / RESTART jika ditolak ponsel.").strip()
        self.set_status(status, detail)
        if matrix:
            self._qr_lbl.setStyleSheet(
                "background: white; color: #001018; border-radius: 8px; padding: 4px;")
            self._qr_lbl.setPixmap(self._qr_pixmap(matrix))
            self._art.hide()
        else:
            self._qr_lbl.setPixmap(QPixmap())
            if status == "ERROR":
                self._qr_lbl.setStyleSheet(
                    f"background: #1a090d; color: {C.RED}; border: 1px solid {C.RED}; "
                    "border-radius: 8px; padding: 12px;")
                self._qr_lbl.setText("WA Bridge gagal dijalankan.\n\nKlik SALIN LOG untuk diagnosis.")
            elif status == "BERJALAN":
                self._qr_lbl.setStyleSheet(
                    f"background: #031f18; color: {C.GREEN}; border: 1px solid {C.GREEN_D}; "
                    "border-radius: 8px; padding: 12px;")
                self._qr_lbl.setText("✓  WhatsApp sudah terhubung.\n\nTekan RESET QR bila ingin menautkan ulang.")
            elif status == "BERHENTI":
                self._qr_lbl.setStyleSheet(
                    f"background: #001118; color: {C.TEXT_MED}; border: 1px solid {C.BORDER_B}; "
                    "border-radius: 8px; padding: 12px;")
                self._qr_lbl.setText("Bridge belum berjalan.\n\nKlik NYALAKAN BRIDGE atau QR BARU / RESTART.")
            else:
                self._qr_lbl.setStyleSheet(
                    "background: white; color: #001018; border-radius: 8px; padding: 4px;")
                self._qr_lbl.setText("Menunggu kode QR dari bridge…")
            art = str(snap.get("art") or "")
            if art:
                self._art.setPlainText(art)
                self._art.show()
            else:
                self._art.hide()

    @staticmethod
    def _qr_pixmap(matrix: list) -> QPixmap:
        n = len(matrix)
        quiet = 4
        total = n + quiet * 2
        px = max(2, BridgePanel._QR_PX // total)
        size = px * total
        pm = QPixmap(size, size)
        pm.fill(QColor("white"))
        p = QPainter(pm)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#000000"))
        for y, row in enumerate(matrix):
            for x, v in enumerate(row):
                if v:
                    p.drawRect((x + quiet) * px, (y + quiet) * px, px, px)
        p.end()
        return pm

    # ── slots fed by MainWindow's bridge signals (Qt thread) ─────────────────
    def set_status(self, status: str, detail: str = "") -> None:
        colour = {"BERJALAN": C.GREEN, "PERLU SCAN QR": C.AMB,
                  "ERROR": C.RED}.get(status, C.TEXT_DIM)
        self._status_lbl.setText(f"STATUS: {status}")
        self._status_lbl.setStyleSheet(f"color: {colour}; background: transparent;")
        self._detail_lbl.setText(detail or "")
        running = status in ("BERJALAN", "PERLU SCAN QR")
        self._power_btn.setText("■  MATIKAN BRIDGE" if running else "▶  NYALAKAN BRIDGE")

    def append_log(self, line: str) -> None:
        self._log.append(line)
        sb = self._log.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _copy_diag(self) -> None:
        try:
            from PyQt6.QtWidgets import QApplication
            mgr = self._mgr()
            snap = mgr.snapshot()
            lines = [
                f"Status: {snap.get('status')}",
                f"Detail: {snap.get('detail')}",
                f"Dir: {snap.get('dir')}",
                f"Command: {snap.get('command')}",
                "--- LOG ---",
                *mgr.recent_log(limit=100, filtered=False),
            ]
            QApplication.clipboard().setText("\n".join(lines))
            self._copy_log_btn.setText("TERSALIN")
            QTimer.singleShot(1800, lambda: self._copy_log_btn.setText("SALIN LOG"))
        except Exception:
            pass

    # ── button handlers ───────────────────────────────────────────────────────
    def _spawn(self, fn) -> None:
        if self._busy:
            return
        self._busy = True

        def work():
            try:
                fn()
            except Exception:
                pass
            finally:
                self._busy = False
        threading.Thread(target=work, daemon=True, name="wa-bridge-ui").start()

    def _toggle_power(self) -> None:
        try:
            mgr = self._mgr()
            running = mgr.snapshot().get("status") in ("BERJALAN", "PERLU SCAN QR")
        except Exception:
            return
        self._spawn(mgr.stop if running else mgr.start)

    def _restart(self) -> None:
        try:
            self._spawn(self._mgr().restart)
        except Exception:
            pass

    def _reset_qr(self) -> None:
        ans = QMessageBox.question(
            self,
            "Reset QR WhatsApp",
            "Sesi WhatsApp yang terhubung akan diputus dan file sesi lama "
            "(whatsapp.db) akan dicadangkan otomatis.\n\n"
            "Lanjutkan untuk meminta kode QR baru?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        try:
            self._spawn(self._mgr().reset_qr)
        except Exception:
            pass

    def _toggle_autostart(self, checked: bool) -> None:
        from memory.config_manager import save_plugin_config
        save_plugin_config("whatsapp", {"bridge_autostart": bool(checked)})
        self._style_switch(self._auto_btn, "MULAI SAAT APLIKASI NYALA", checked)

    def _toggle_auto_restart(self, checked: bool) -> None:
        from memory.config_manager import save_plugin_config
        save_plugin_config("whatsapp", {"bridge_auto_restart": bool(checked)})
        self._style_switch(self._autore_btn,
                           "AUTO-RESTART SAAT CRASH (TAHAN SAAT QR)", checked)

    def _toggle_filter(self, checked: bool) -> None:
        from memory.config_manager import save_plugin_config
        save_plugin_config("whatsapp", {"bridge_log_filter": bool(checked)})
        self._style_switch(self._filter_btn, "SARING LOG BISING", checked)
        try:
            mgr = self._mgr()
            mgr.reload_config()
            self._log.setPlainText("\n".join(mgr.recent_log(limit=200)))
            sb = self._log.verticalScrollBar()
            sb.setValue(sb.maximum())
        except Exception:
            pass

    @staticmethod
    def _style_switch(btn: QPushButton, label: str, on: bool) -> None:
        btn.setText(f"{label}: {'ON' if on else 'OFF'}")
        if on:
            btn.setStyleSheet(
                f"QPushButton {{ background: {C.PANEL2}; color: {C.GREEN}; "
                f"text-align: left; padding: 0 10px; border-radius: 8px; "
                f"border: 1px solid {C.GREEN_D}; border-left: 3px solid {C.GREEN}; }}")
        else:
            btn.setStyleSheet(btn_css("off"))


class BridgeQrWindow(QWidget):
    """Floating window — the WhatsApp login QR, rendered from the bridge's log.

    The hidden bridge process is never touched to show this: core/bridge_manager
    captures the qrterminal half-blocks the Go bridge prints and parses them
    into a module matrix; this window only paints that matrix and polls for a
    newer one while visible (the bridge reprints the QR every ~20-60 s).
    Hiding it leaves the bridge running in the background, exactly as before.
    Pure Qt-thread display, like BridgePanel."""

    closed = pyqtSignal()         # window went back to the background
    _OW = 420
    _QR_PX = 300                  # painted QR area, pixels

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            BridgeQrWindow {{
                background: rgba(0, 6, 10, 245);
                border: 1px solid {C.BORDER_B};
                border-radius: 8px;
            }}
        """)
        self._busy = False

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 16, 22, 16)
        root.setSpacing(8)

        title = QLabel("◈  SCAN QR — WHATSAPP BRIDGE")
        title.setFont(hud_font(12, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        root.addWidget(title)
        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 2px 0;")
        root.addWidget(sep)

        self._status_lbl = QLabel("…")
        self._status_lbl.setFont(hud_font(11, QFont.Weight.Bold))
        self._status_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        root.addWidget(self._status_lbl)
        self._detail_lbl = QLabel("")
        self._detail_lbl.setFont(px_font(10))
        self._detail_lbl.setWordWrap(True)
        self._detail_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        root.addWidget(self._detail_lbl)

        self._qr_lbl = QLabel("Menunggu QR dari bridge…")
        self._qr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_lbl.setFixedSize(self._QR_PX, self._QR_PX)
        self._qr_lbl.setFont(px_font(10))
        self._qr_lbl.setWordWrap(True)
        self._qr_lbl.setStyleSheet(
            "background: white; color: #001018; border-radius: 6px; padding: 4px;")
        qr_row = QHBoxLayout()
        qr_row.addStretch()
        qr_row.addWidget(self._qr_lbl)
        qr_row.addStretch()
        root.addLayout(qr_row)

        # Fallback: QR art the parser could not turn into a matrix is shown
        # verbatim in a tiny monospace view instead of leaving the user blind.
        self._art = QTextEdit()
        self._art.setReadOnly(True)
        self._art.setFont(px_font(7, mono=True))
        self._art.setFixedHeight(130)
        self._art.setStyleSheet(f"""
            QTextEdit {{ background: #000d12; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 3px; padding: 2px; }}
        """ + scroll_css())
        self._art.hide()
        root.addWidget(self._art)

        hint = QLabel("WhatsApp di ponsel → Perangkat tertaut → Tautkan perangkat, "
                      "lalu pindai kode di atas. QR diperbarui otomatis selama "
                      "jendela ini terbuka; sembunyikan untuk kembali ke latar belakang.")
        hint.setFont(px_font(9))
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        root.addWidget(hint)

        row = QHBoxLayout(); row.setSpacing(8)
        self._restart_btn = QPushButton("⟳  QR BARU (RESTART)")
        self._restart_btn.setFixedHeight(32)
        self._restart_btn.setFont(px_font(11, QFont.Weight.DemiBold, spacing=1.2))
        self._restart_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._restart_btn.setStyleSheet(btn_css("dim"))
        self._restart_btn.setToolTip("Restart bridge untuk meminta QR baru bila kode kedaluwarsa")
        self._restart_btn.clicked.connect(self._restart)
        row.addWidget(self._restart_btn, stretch=1)
        self._copy_log_btn = QPushButton("SALIN LOG")
        self._copy_log_btn.setFixedHeight(32)
        self._copy_log_btn.setFont(px_font(10, QFont.Weight.DemiBold, spacing=1.0))
        self._copy_log_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._copy_log_btn.setStyleSheet(btn_css("dim"))
        self._copy_log_btn.setToolTip("Salin status dan log bridge ke clipboard untuk diagnosis")
        self._copy_log_btn.clicked.connect(self._copy_diag)
        row.addWidget(self._copy_log_btn)
        hide_btn = QPushButton("SEMBUNYIKAN")
        hide_btn.setFixedHeight(32)
        hide_btn.setFont(px_font(11, QFont.Weight.DemiBold, spacing=1.2))
        hide_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        hide_btn.setStyleSheet(btn_css("primary"))
        hide_btn.clicked.connect(self.hide)
        row.addWidget(hide_btn)
        root.addLayout(row)

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self.refresh)

        self.refresh()

    # ── manager access (cheap: a lock and a copy, never blocks) ──────────────
    @staticmethod
    def _mgr():
        from core import bridge_manager
        return bridge_manager.manager()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self.refresh()
        self._timer.start()

    def hideEvent(self, e) -> None:
        self._timer.stop()
        super().hideEvent(e)
        self.closed.emit()

    def refresh(self) -> None:
        """Re-read the manager's QR state — Qt thread, on open and every tick."""
        try:
            snap = self._mgr().qr_snapshot()
        except Exception as e:
            self.set_status("ERROR", str(e))
            return
        detail = str(snap.get("detail") or "")
        age = snap.get("age")
        matrix = snap.get("matrix")
        if matrix and age is not None and age > 60.0:
            detail = (detail + " QR berumur lebih dari 60 dtk — bila ditolak "
                      "ponsel, tekan QR BARU (RESTART).").strip()
        status = str(snap.get("status") or "BERHENTI")
        self.set_status(status, detail)
        if matrix:
            self._qr_lbl.setStyleSheet(
                "background: white; color: #001018; border-radius: 6px; padding: 4px;")
            self._qr_lbl.setPixmap(self._qr_pixmap(matrix))
            self._art.hide()
        else:
            self._qr_lbl.setPixmap(QPixmap())
            if status == "ERROR":
                self._qr_lbl.setStyleSheet(
                    f"background: #1a090d; color: {C.RED}; border: 1px solid {C.RED}; "
                    "border-radius: 6px; padding: 14px;")
                self._qr_lbl.setText(
                    "WA Bridge gagal dijalankan\n\n"
                    + (detail or "Periksa instalasi folder whatsapp-bridge.")
                    + "\n\nKlik SALIN LOG untuk diagnosis atau "
                      "periksa Pengaturan Plugin → WhatsApp.")
            elif status == "BERHENTI":
                self._qr_lbl.setStyleSheet(
                    f"background: #001118; color: {C.TEXT_MED}; border: 1px solid {C.BORDER_B}; "
                    "border-radius: 6px; padding: 14px;")
                self._qr_lbl.setText(
                    "Bridge belum berjalan.\n\n"
                    "Tekan QR BARU (RESTART) di bawah untuk menyalakan "
                    "bridge dan meminta kode QR baru.")
            else:
                self._qr_lbl.setStyleSheet(
                    "background: white; color: #001018; border-radius: 6px; padding: 4px;")
                self._qr_lbl.setText("Menunggu QR dari bridge…\n"
                                     "Bila sesi terputus, tekan QR BARU (RESTART).")
            art = str(snap.get("art") or "")
            if art:
                self._art.setPlainText(art)
                self._art.show()
            else:
                self._art.hide()

    def set_status(self, status: str, detail: str = "") -> None:
        colour = {"BERJALAN": C.GREEN, "PERLU SCAN QR": C.AMB,
                  "ERROR": C.RED}.get(status, C.TEXT_DIM)
        self._status_lbl.setText(f"STATUS: {status}")
        self._status_lbl.setStyleSheet(f"color: {colour}; background: transparent;")
        self._detail_lbl.setText(detail or "")

    @staticmethod
    def _qr_pixmap(matrix: list) -> QPixmap:
        """Paint the 0/1 module matrix black-on-white with a 4-module quiet
        zone — the contrast and margin a phone scanner needs."""
        n = len(matrix)
        quiet = 4
        total = n + quiet * 2
        px = max(2, BridgeQrWindow._QR_PX // total)
        size = px * total
        pm = QPixmap(size, size)
        pm.fill(QColor("white"))
        p = QPainter(pm)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#000000"))
        for y, row in enumerate(matrix):
            for x, v in enumerate(row):
                if v:
                    p.drawRect((x + quiet) * px, (y + quiet) * px, px, px)
        p.end()
        return pm

    def _copy_diag(self) -> None:
        try:
            from PyQt6.QtWidgets import QApplication
            mgr = self._mgr()
            snap = mgr.snapshot()
            lines = [
                f"Status: {snap.get('status')}",
                f"Detail: {snap.get('detail')}",
                f"Dir: {snap.get('dir')}",
                f"Command: {snap.get('command')}",
                "--- LOG ---",
                *mgr.recent_log(limit=100, filtered=False),
            ]
            QApplication.clipboard().setText("\n".join(lines))
            self._copy_log_btn.setText("TERSALIN")
            QTimer.singleShot(1800, lambda: self._copy_log_btn.setText("SALIN LOG"))
        except Exception:
            pass

    def _restart(self) -> None:
        """restart blocks for seconds — off the Qt thread; the fresh QR comes
        back through the manager's pump and this window's refresh timer."""
        if self._busy:
            return
        self._busy = True

        def work():
            try:
                self._mgr().restart()
            except Exception:
                pass    # the manager reports failures as ERROR status itself
            finally:
                self._busy = False
        threading.Thread(target=work, daemon=True,
                         name="wa-bridge-qr-restart").start()
