"""gui/overlays.py — Panels that open over the HUD: setup, customise, plugins, confirm, audio, memory, remote.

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
    QEasingCurve, QLineF, QMimeData, QObject, QParallelAnimationGroup, QPointF,
    QPoint, QPropertyAnimation, QRect, QRectF, QSize, QSizeF, Qt, QTimer,
    QUrl, pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush, QColor, QConicalGradient, QDragEnterEvent, QDropEvent, QFont,
    QFontDatabase, QKeySequence, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient, QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QGraphicsScene, QGraphicsView, QGraphicsPixmapItem,
    QStackedWidget, QTextEdit, QVBoxLayout, QWidget, QProgressBar, QSlider,
)

from gui.theme import (
    C,
    DEFAULT_UI_COLOR,
    _OS,
    qcol,
)

from gui.style import hud_font, scroll_css


class SetupOverlay(QWidget):
    done = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            SetupOverlay {{
                background: rgba(0, 6, 10, 245);
                border: 1px solid {C.BORDER_B};
                border-radius: 6px;
            }}
        """)

        detected = {"darwin": "mac", "windows": "windows"}.get(
            _OS.lower(), "linux"
        )
        self._sel_os = detected

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 22, 30, 22)
        layout.setSpacing(8)

        def _lbl(txt, font_size=9, bold=False, color=C.PRI,
                 align=Qt.AlignmentFlag.AlignCenter):
            w = QLabel(txt)
            w.setAlignment(align)
            w.setFont(hud_font(font_size,
                            QFont.Weight.Bold if bold else QFont.Weight.Normal))
            w.setStyleSheet(f"color: {color}; background: transparent;")
            return w

        layout.addWidget(_lbl("◈  INISIALISASI DIPERLUKAN", 13, True))
        layout.addWidget(_lbl("Konfigurasi Latoel Nexus sebelum penggunaan pertama.", 9, color=C.PRI_DIM))
        layout.addSpacing(6)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER};"); layout.addWidget(sep)
        layout.addSpacing(4)

        layout.addWidget(_lbl("KUNCI API GEMINI", 8, color=C.TEXT_DIM,
                               align=Qt.AlignmentFlag.AlignLeft))
        self._key_input = QLineEdit()
        self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._key_input.setPlaceholderText("AIza…")
        self._key_input.setFont(hud_font(10))
        self._key_input.setFixedHeight(32)
        self._key_input.setStyleSheet(f"""
            QLineEdit {{
                background: #000d12; color: {C.TEXT};
                border: 1px solid {C.BORDER}; border-radius: 6px; padding: 4px 8px;
            }}
            QLineEdit:focus {{ border: 1px solid {C.PRI}; }}
        """)
        layout.addWidget(self._key_input)
        layout.addSpacing(12)

        sep2 = QFrame(); sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet(f"color: {C.BORDER};"); layout.addWidget(sep2)
        layout.addSpacing(4)

        layout.addWidget(_lbl("SISTEM OPERASI", 8, color=C.TEXT_DIM,
                               align=Qt.AlignmentFlag.AlignLeft))
        det_name = {"windows": "Windows", "mac": "macOS", "linux": "Linux"}[detected]
        layout.addWidget(_lbl(f"Terdeteksi otomatis: {det_name}", 8, color=C.ACC2,
                               align=Qt.AlignmentFlag.AlignLeft))

        os_row = QHBoxLayout(); os_row.setSpacing(6)
        self._os_btns: dict[str, QPushButton] = {}
        for key, label in [("windows", "Windows"), ("mac", "macOS"), ("linux", "Linux")]:
            btn = QPushButton(label)
            btn.setFont(hud_font(9, QFont.Weight.Bold))
            btn.setFixedHeight(32)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, k=key: self._sel(k))
            os_row.addWidget(btn)
            self._os_btns[key] = btn
        layout.addLayout(os_row)
        self._sel(detected)
        layout.addSpacing(12)

        init_btn = QPushButton("▸  INISIALISASI SISTEM")
        init_btn.setFont(hud_font(10, QFont.Weight.Bold))
        init_btn.setFixedHeight(36)
        init_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        init_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.PRI};
                border: 1px solid {C.PRI_DIM}; border-radius: 6px;
            }}
            QPushButton:hover {{
                background: {C.PRI_GHO}; border: 1px solid {C.PRI};
            }}
        """)
        init_btn.clicked.connect(self._submit)
        layout.addWidget(init_btn)

        # Gemini is not required. Somebody running a model on their own machine,
        # or out of free quota, has to be able to start without a key.
        local_btn = QPushButton("TANPA KUNCI — PAKAI MODEL LOKAL")
        local_btn.setFont(hud_font(9, QFont.Weight.Bold))
        local_btn.setFixedHeight(30)
        local_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        local_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_DIM};
                border: 1px solid {C.BORDER}; border-radius: 6px;
            }}
            QPushButton:hover {{ color: {C.TEXT}; border: 1px solid {C.BORDER_B}; }}
        """)
        local_btn.clicked.connect(lambda: self.done.emit("", self._sel_os))
        layout.addWidget(local_btn)

    def _sel(self, key: str):
        self._sel_os = key
        pal = {"windows":(C.PRI,"#001a22"),"mac":(C.ACC2,"#1a1400"),"linux":(C.GREEN,"#001a0d")}
        for k, btn in self._os_btns.items():
            if k == key:
                fg, bg = pal[k]
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: {fg}; color: {bg};
                        border: none; border-radius: 6px; font-weight: bold;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: #000d12; color: {C.TEXT_DIM};
                        border: 1px solid {C.BORDER}; border-radius: 6px;
                    }}
                    QPushButton:hover {{ color: {C.TEXT}; border: 1px solid {C.BORDER_B}; }}
                """)

    def _submit(self):
        key = self._key_input.text().strip()
        if not key:
            self._key_input.setStyleSheet(
                self._key_input.styleSheet() +
                f" QLineEdit {{ border: 1px solid {C.RED}; }}"
            )
            return
        self.done.emit(key, self._sel_os)


class HueWheel(QWidget):
    """
    Circular colour picker. The user drags the handle (small white circle)
    around the wheel to choose from ALL hues. The filled circle in the centre
    is a live preview of the selected colour.
    """

    hue_picked    = pyqtSignal(str)   # while dragging (live)
    hue_committed = pyqtSignal(str)   # when the handle is released

    _RING = 16   # ring thickness (px)

    def __init__(self, initial_hex: str = DEFAULT_UI_COLOR, parent=None):
        super().__init__(parent)
        self.setFixedSize(148, 148)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hue  = 0.53
        self._drag = False
        self.set_color(initial_hex)

    # ── API ──────────────────────────────────────────────────────────────────
    def color(self) -> str:
        return QColor.fromHsvF(self._hue, 1.0, 1.0).name()

    def set_color(self, hex_str: str):
        c = QColor((hex_str or "").strip())
        if c.isValid() and c.hsvHueF() >= 0:
            self._hue = c.hsvHueF()
            self.update()

    # ── geometry helpers ─────────────────────────────────────────────────────
    def _ring_rect(self) -> QRectF:
        m = self._RING / 2 + 3
        return QRectF(self.rect()).adjusted(m, m, -m, -m)

    def _hue_from_pos(self, pos: QPointF) -> float:
        c  = QRectF(self.rect()).center()
        dx = pos.x() - c.x()
        dy = c.y() - pos.y()          # screen y goes down — flip to math axis
        ang = math.atan2(dy, dx)      # [-π, π], counter-clockwise
        return (ang / (2 * math.pi)) % 1.0

    # ── drawing ──────────────────────────────────────────────────────────────
    def paintEvent(self, _):
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect   = self._ring_rect()
        center = rect.center()

        grad = QConicalGradient(center, 0)
        for i in range(0, 361, 20):
            grad.setColorAt(i / 360.0, QColor.fromHsvF((i % 360) / 360.0, 1.0, 1.0))
        p.setPen(QPen(QBrush(grad), self._RING))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)

        # centre preview circle
        preview = QColor.fromHsvF(self._hue, 1.0, 1.0)
        inner   = rect.adjusted(30, 30, -30, -30)
        p.setPen(QPen(qcol(C.BORDER_B), 1))
        p.setBrush(QBrush(preview))
        p.drawEllipse(inner)

        # draggable handle
        r   = rect.width() / 2
        ang = self._hue * 2 * math.pi
        hx  = center.x() + r * math.cos(ang)
        hy  = center.y() - r * math.sin(ang)
        p.setPen(QPen(QColor("#00060a"), 2))
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawEllipse(QPointF(hx, hy), 7.5, 7.5)
        p.end()

    # ── fare ─────────────────────────────────────────────────────────────────
    def mousePressEvent(self, e):
        self._drag = True
        self._hue  = self._hue_from_pos(e.position())
        self.update()
        self.hue_picked.emit(self.color())

    def mouseMoveEvent(self, e):
        if self._drag:
            self._hue = self._hue_from_pos(e.position())
            self.update()
            self.hue_picked.emit(self.color())

    def mouseReleaseEvent(self, e):
        if self._drag:
            self._drag = False
            self.hue_committed.emit(self.color())


class CustomizeOverlay(QWidget):
    """Floating overlay — change assistant name, user name, UI colour and voice."""

    saved = pyqtSignal(str, str, str, str)   # assistant_name, user_name, ui_color, voice
    logo_picked        = pyqtSignal(str)     # a logo file chosen in the file dialog
    logo_scale_changed = pyqtSignal(int)     # logo scale slider moved (60–110 %)
    logo_reset         = pyqtSignal()        # back to the built-in AL emblem
    _OW, _OH = 760, 410

    def __init__(self, assistant_name="Latoel Nexus", user_name="",
                 ui_color=DEFAULT_UI_COLOR, voice="", parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            CustomizeOverlay {{
                background: rgba(2, 12, 22, 244);
                border: 1.5px solid {C.BORDER_B};
                border-radius: 14px;
            }}
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        def _lbl(txt, fs=9, bold=False, color=C.PRI, align=Qt.AlignmentFlag.AlignCenter):
            w = QLabel(txt); w.setAlignment(align)
            w.setFont(hud_font(fs,
                            QFont.Weight.Bold if bold else QFont.Weight.Normal))
            w.setStyleSheet(f"color: {color}; background: transparent; border: none;")
            return w

        _fs = (f"QLineEdit {{ background: rgba(4, 24, 34, 215); color: {C.TEXT}; "
               f"border: 1px solid rgba(79, 130, 145, 115); border-radius: 8px; padding: 4px 12px; }}"
               f"QLineEdit:focus {{ border: 1.5px solid {C.PRI}; background: rgba(6, 32, 46, 235); }}")

        # ── Centered header bar with hairline bottom divider ────────────────
        hdr_wrap = QFrame()
        hdr_wrap.setStyleSheet(
            "QFrame { background: transparent; border: none; "
            "border-bottom: 1px solid rgba(0, 212, 255, 58); }"
        )
        hdr_lay = QHBoxLayout(hdr_wrap)
        hdr_lay.setContentsMargins(20, 13, 20, 12)
        hdr_lay.addWidget(_lbl("◈  SESUAIKAN ASISTEN", 12, True, C.PRI, Qt.AlignmentFlag.AlignCenter))
        outer.addWidget(hdr_wrap, 0)

        # ── Two-column split body ───────────────────────────────────────────
        split_row = QHBoxLayout()
        split_row.setContentsMargins(0, 0, 0, 0)
        split_row.setSpacing(0)

        # Left column: Identity & Voice selection
        left_panel = QFrame()
        left_panel.setStyleSheet(
            "QFrame { background: transparent; border: none; "
            "border-right: 1px solid rgba(0, 212, 255, 55); }"
        )
        left_lay = QVBoxLayout(left_panel)
        left_lay.setContentsMargins(24, 20, 24, 18)
        left_lay.setSpacing(8)

        left_lay.addWidget(_lbl("NAMA ASISTEN", 8, bold=True, color=C.TEXT_DIM,
                                align=Qt.AlignmentFlag.AlignLeft))
        self._name_input = QLineEdit(assistant_name)
        self._name_input.setFont(hud_font(10))
        self._name_input.setFixedHeight(36)
        self._name_input.setStyleSheet(_fs)
        left_lay.addWidget(self._name_input)

        left_lay.addSpacing(8)
        left_lay.addWidget(_lbl("NAMA ANDA  (kosongkan untuk sapaan bawaan)", 8,
                                color=C.TEXT_DIM, align=Qt.AlignmentFlag.AlignLeft))
        self._user_input = QLineEdit(user_name)
        self._user_input.setPlaceholderText("mis. Budi  (kosongkan untuk otomatis)")
        self._user_input.setFont(hud_font(10))
        self._user_input.setFixedHeight(36)
        self._user_input.setStyleSheet(_fs)
        left_lay.addWidget(self._user_input)

        # ── Assistant voice — Gemini prebuilt voices ─────────────────────────
        from memory.config_manager import AVAILABLE_VOICES, DEFAULT_VOICE
        left_lay.addSpacing(10)
        left_lay.addWidget(_lbl("SUARA ASISTEN", 8, bold=True, color=C.TEXT_DIM,
                                align=Qt.AlignmentFlag.AlignLeft))
        self._sel_voice = (voice or DEFAULT_VOICE)
        if self._sel_voice not in AVAILABLE_VOICES:
            self._sel_voice = DEFAULT_VOICE
        self._voice_btns: dict[str, QPushButton] = {}
        voice_grid = QGridLayout()
        voice_grid.setHorizontalSpacing(8)
        voice_grid.setVerticalSpacing(8)
        for idx, _v in enumerate(AVAILABLE_VOICES):
            b = QPushButton(_v)
            b.setCheckable(True)
            b.setFixedHeight(30)
            b.setFont(hud_font(8, QFont.Weight.Bold))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, name=_v: self._on_voice_pick(name))
            self._voice_btns[_v] = b
            voice_grid.addWidget(b, idx // 5, idx % 5)
        left_lay.addLayout(voice_grid)
        self._refresh_voice_btns()
        left_lay.addStretch(1)
        split_row.addWidget(left_panel, 3)

        # Right column: UI colour wheel + hex input
        right_panel = QFrame()
        right_panel.setStyleSheet("QFrame { background: transparent; border: none; }")
        right_lay = QVBoxLayout(right_panel)
        right_lay.setContentsMargins(24, 20, 24, 18)
        right_lay.setSpacing(10)

        clr_hdr = QHBoxLayout()
        clr_lbl = _lbl("WARNA UI  —  geser\ngagangnya", 8, color=C.TEXT_DIM,
                       align=Qt.AlignmentFlag.AlignLeft)
        clr_hdr.addWidget(clr_lbl)
        clr_hdr.addStretch()
        df_btn = QPushButton("BAWAAN")
        df_btn.setFixedSize(72, 26)
        df_btn.setFont(hud_font(7, QFont.Weight.Bold))
        df_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        df_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 8); color: {C.TEXT_MED};
                border: 1px solid rgba(79, 130, 145, 115); border-radius: 6px;
            }}
            QPushButton:hover {{
                background: rgba(0, 212, 255, 32); color: #FFFFFF; border-color: {C.PRI};
            }}
        """)
        df_btn.clicked.connect(lambda: self._set_color(DEFAULT_UI_COLOR))
        clr_hdr.addWidget(df_btn, 0, Qt.AlignmentFlag.AlignTop)
        right_lay.addLayout(clr_hdr)

        self._initial_color = (ui_color or DEFAULT_UI_COLOR).strip().lower()
        self._sel_color     = self._initial_color
        self.on_preview     = None   # callable(hex) — live preview; MainWindow wires it

        self._wheel = HueWheel(self._sel_color)
        wheel_row = QHBoxLayout()
        wheel_row.addStretch()
        wheel_row.addWidget(self._wheel)
        wheel_row.addStretch()
        right_lay.addLayout(wheel_row, 1)
        self._wheel.hue_picked.connect(self._on_wheel_pick)
        self._wheel.hue_committed.connect(self._on_wheel_commit)

        self._hex_input = QLineEdit(self._sel_color)
        self._hex_input.setPlaceholderText("#00d4ff   (warna heks kustom)")
        self._hex_input.setFont(hud_font(10))
        self._hex_input.setFixedHeight(34)
        self._hex_input.setStyleSheet(_fs)
        self._hex_input.textEdited.connect(self._on_hex_edited)
        right_lay.addWidget(self._hex_input)

        split_row.addWidget(right_panel, 2)
        outer.addLayout(split_row, 1)

        # ── Bottom action bar (2 equal buttons matching mockup) ─────────────
        foot_wrap = QFrame()
        foot_wrap.setStyleSheet(
            "QFrame { background: rgba(2, 12, 22, 220); border: none; "
            "border-top: 1px solid rgba(0, 212, 255, 45); }"
        )
        btn_row = QHBoxLayout(foot_wrap)
        btn_row.setContentsMargins(24, 12, 24, 14)
        btn_row.setSpacing(12)

        save_btn = QPushButton("▸  TERAPKAN PERUBAHAN")
        save_btn.setFixedHeight(38)
        save_btn.setFont(hud_font(9, QFont.Weight.Bold))
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI}; color: #021218;
                border: none; border-radius: 8px;
            }}
            QPushButton:hover {{ background: #4AE4FF; color: #010D12; }}
        """)
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(save_btn, 1)

        cancel_btn = QPushButton("BATAL")
        cancel_btn.setFixedHeight(38)
        cancel_btn.setFont(hud_font(9, QFont.Weight.Bold))
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 6); color: {C.TEXT_MED};
                border: 1px solid rgba(79, 130, 145, 115); border-radius: 8px;
            }}
            QPushButton:hover {{
                background: rgba(255, 255, 255, 16); color: #FFFFFF; border-color: {C.PRI};
            }}
        """)
        cancel_btn.clicked.connect(self._cancel)
        btn_row.addWidget(cancel_btn, 1)
        outer.addWidget(foot_wrap, 0)

    # ── voice selection ──────────────────────────────────────────────────────
    def _on_voice_pick(self, name: str):
        self._sel_voice = name
        self._refresh_voice_btns()

    def _refresh_voice_btns(self):
        """Highlight the selected voice pill; dim the rest."""
        for name, b in self._voice_btns.items():
            on = (name == self._sel_voice)
            b.setChecked(on)
            if on:
                b.setStyleSheet(f"""
                    QPushButton {{ background: rgba(0, 212, 255, 42); color: #FFFFFF;
                        border: 1.5px solid {C.PRI}; border-radius: 8px; }}
                    QPushButton:hover {{ background: rgba(0, 212, 255, 65); }}
                """)
            else:
                b.setStyleSheet(f"""
                    QPushButton {{ background: rgba(4, 20, 30, 160); color: {C.TEXT_MED};
                        border: 1px solid rgba(79, 130, 145, 95); border-radius: 8px; }}
                    QPushButton:hover {{ background: rgba(0, 212, 255, 28);
                        color: {C.PRI}; border-color: {C.PRI}; }}
                """)

    # ── colour flow ──────────────────────────────────────────────────────────
    def _set_color(self, hx: str, update_wheel: bool = True, preview: bool = True):
        """Updates the selected colour; hex box + wheel stay in sync, theme is live-previewed."""
        self._sel_color = hx.strip().lower()
        self._hex_input.blockSignals(True)
        self._hex_input.setText(self._sel_color)
        self._hex_input.blockSignals(False)
        if update_wheel:
            self._wheel.set_color(self._sel_color)
        if preview and self.on_preview:
            self.on_preview(self._sel_color)

    def _on_wheel_pick(self, hx: str):
        # While dragging: update the hex box, don't apply the theme yet
        self._sel_color = hx
        self._hex_input.blockSignals(True)
        self._hex_input.setText(hx)
        self._hex_input.blockSignals(False)

    def _on_wheel_commit(self, hx: str):
        # Handle released → live-preview the whole interface
        self._set_color(hx, update_wheel=False)

    def _on_hex_edited(self, text: str):
        t = text.strip().lower()
        if t.startswith("#") and len(t) == 7:
            try:
                int(t[1:], 16)
            except ValueError:
                return
            self._set_color(t, update_wheel=True, preview=True)

    # ── core & logo customisation ────────────────────────────────────────────
    def _pick_logo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Pilih gambar logo", str(Path.home()),
            "Gambar (*.png *.jpg *.jpeg *.svg *.webp)")
        if path:
            # MainWindow imports it synchronously (validate → copy to assets/
            # → save config → repaint the centre → refresh the window icon),
            # so the preview can refresh right after the emit returns.
            self.logo_picked.emit(path)
            self._refresh_logo_preview()

    def _reset_logo(self):
        self.logo_reset.emit()
        self._scale_slider.blockSignals(True)
        self._scale_slider.setValue(100)
        self._scale_slider.blockSignals(False)
        self._scale_val.setText("100%")
        self._refresh_logo_preview()

    def _on_scale_changed(self, value: int):
        self._scale_val.setText(f"{value}%")
        self.logo_scale_changed.emit(int(value))

    def _refresh_logo_preview(self):
        from gui.theme import resolve_logo_path
        from gui.widgets import load_logo_pixmap
        path = resolve_logo_path()
        pm = load_logo_pixmap(path) if path else QPixmap()
        if pm.isNull():
            self._logo_preview.setPixmap(QPixmap())
            self._logo_preview.setText("AL")
            self._logo_preview.setToolTip("Emblem bawaan (AL) — belum ada logo kustom.")
        else:
            self._logo_preview.setText("")
            self._logo_preview.setPixmap(pm.scaled(
                56, 56, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
            self._logo_preview.setToolTip(Path(path).name)

    def _cancel(self):
        # If a preview was applied, revert to the colour from launch
        if self.on_preview and self._sel_color != self._initial_color:
            self.on_preview(self._initial_color)
        self.hide()

    def _save(self):
        name = self._name_input.text().strip() or "Latoel Nexus"
        user = self._user_input.text().strip()
        self.saved.emit(name, user, self._sel_color or DEFAULT_UI_COLOR, self._sel_voice)
        self.hide()


class LogoOverlay(QWidget):
    """Floating standalone window dedicated to changing & scaling the centre logo
    and selecting a static (JPG/PNG/WebP) or animated (GIF) hologram avatar."""

    logo_picked        = pyqtSignal(str)
    logo_scale_changed = pyqtSignal(int)
    logo_reset         = pyqtSignal()
    holo_picked        = pyqtSignal(str)
    holo_reset         = pyqtSignal()

    _OW, _OH = 420, 434

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LogoOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            LogoOverlay {{
                background: rgba(4, 14, 24, 244);
                border: 1px solid {C.BORDER_B};
                border-radius: 6px;
            }}
        """)
        self.setFixedSize(self._OW, self._OH)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("KUSTOMISASI LOGO & HOLO")
        title.setFont(hud_font(12, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        hdr.addWidget(title)
        hdr.addStretch()
        close_btn = QPushButton("SELESAI")
        close_btn.setFixedSize(86, 30)
        close_btn.setFont(hud_font(8, QFont.Weight.Bold))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background: {C.PRI}; color: {C.BG}; border: none; border-radius: 6px; }}
            QPushButton:hover {{ background: {C.WHITE}; }}
        """)
        close_btn.clicked.connect(self.hide)
        hdr.addWidget(close_btn)
        lay.addLayout(hdr)

        sub = QLabel("Atur logo pusat atau ganti avatar mode HOLO (JPG, PNG, WebP, GIF animasi).")
        sub.setFont(hud_font(8))
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        lay.addWidget(sub)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 2px 0;")
        lay.addWidget(sep)

        logo_row = QHBoxLayout()
        logo_row.setSpacing(12)
        self._logo_preview = QLabel()
        self._logo_preview.setFixedSize(72, 72)
        self._logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._logo_preview.setFont(hud_font(14, QFont.Weight.Bold))
        self._logo_preview.setStyleSheet(
            f"background: #000d12; color: {C.PRI};"
            f" border: 1px solid {C.BORDER}; border-radius: 6px;")
        logo_row.addWidget(self._logo_preview)

        logo_btns = QVBoxLayout()
        logo_btns.setSpacing(6)
        pick_btn = QPushButton("GANTI LOGO")
        pick_btn.setFixedHeight(32)
        pick_btn.setFont(hud_font(8, QFont.Weight.Bold))
        pick_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pick_btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_GHO}; color: {C.PRI};
                border: 1px solid {C.PRI_DIM}; border-radius: 6px;
            }}
            QPushButton:hover {{ background: {C.PRI_GHO}; border: 1px solid {C.PRI}; color: {C.WHITE}; }}
        """)
        pick_btn.setToolTip("Pilih gambar PNG / JPG / SVG / WebP — langsung diterapkan ke pusat HUD dan ikon jendela.")
        pick_btn.clicked.connect(self._pick_logo)
        logo_btns.addWidget(pick_btn)

        reset_btn = QPushButton("RESET KE BAWAAN")
        reset_btn.setFixedHeight(30)
        reset_btn.setFont(hud_font(8, QFont.Weight.Bold))
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px;
            }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        reset_btn.setToolTip("Kembalikan emblem bawaan dan skala 100%.")
        reset_btn.clicked.connect(self._reset_logo)
        logo_btns.addWidget(reset_btn)
        logo_row.addLayout(logo_btns, 1)
        lay.addLayout(logo_row)

        scale_hdr = QHBoxLayout()
        scale_lbl = QLabel("SKALA LOGO")
        scale_lbl.setFont(hud_font(8, QFont.Weight.Bold))
        scale_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        scale_hdr.addWidget(scale_lbl)
        scale_hdr.addStretch()
        self._scale_val = QLabel("100%")
        self._scale_val.setFont(hud_font(8, QFont.Weight.Bold))
        self._scale_val.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        scale_hdr.addWidget(self._scale_val)
        lay.addLayout(scale_hdr)

        from memory.config_manager import get_logo_scale
        self._scale_slider = QSlider(Qt.Orientation.Horizontal)
        self._scale_slider.setRange(60, 110)
        self._scale_slider.setFixedHeight(22)
        self._scale_slider.setValue(get_logo_scale())
        self._scale_slider.setStyleSheet(
            f"QSlider::groove:horizontal {{ height: 2px; background: {C.BORDER_A}; }}"
            f"QSlider::sub-page:horizontal {{ background: {C.PRI}; }}"
            f"QSlider::handle:horizontal {{ width: 12px; height: 12px; margin: -6px 0;"
            f" background: {C.BG}; border: 2px solid {C.PRI}; border-radius: 6px; }}")
        self._scale_slider.setToolTip("Ukuran logo di dalam bingkai inti (60% – 110%).")
        self._scale_slider.valueChanged.connect(self._on_scale_changed)
        self._scale_val.setText(f"{self._scale_slider.value()}%")
        lay.addWidget(self._scale_slider)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet(f"color: {C.BORDER}; margin: 4px 0;")
        lay.addWidget(sep2)

        holo_hdr = QLabel("AVATAR HOLOGRAM (JPG / PNG / GIF / WEBP)")
        holo_hdr.setFont(hud_font(8, QFont.Weight.Bold))
        holo_hdr.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        lay.addWidget(holo_hdr)

        holo_row = QHBoxLayout()
        holo_row.setSpacing(12)
        self._holo_preview = QLabel()
        self._holo_preview.setFixedSize(72, 72)
        self._holo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._holo_preview.setFont(hud_font(9, QFont.Weight.Bold))
        self._holo_preview.setStyleSheet(
            f"background: #000d12; color: {C.TEXT_DIM};"
            f" border: 1px solid {C.BORDER}; border-radius: 6px;")
        holo_row.addWidget(self._holo_preview)

        holo_btns = QVBoxLayout()
        holo_btns.setSpacing(6)
        hp_btn = QPushButton("GANTI HOLO")
        hp_btn.setFixedHeight(32)
        hp_btn.setFont(hud_font(8, QFont.Weight.Bold))
        hp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        hp_btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_GHO}; color: {C.PRI};
                border: 1px solid {C.PRI_DIM}; border-radius: 6px;
            }}
            QPushButton:hover {{ background: {C.PRI_GHO}; border: 1px solid {C.PRI}; color: {C.WHITE}; }}
        """)
        hp_btn.setToolTip("Pilih foto atau animasi GIF untuk mode INTI → HOLO.")
        hp_btn.clicked.connect(self._pick_holo)
        holo_btns.addWidget(hp_btn)

        hr_btn = QPushButton("RESET HOLO")
        hr_btn.setFixedHeight(30)
        hr_btn.setFont(hud_font(8, QFont.Weight.Bold))
        hr_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        hr_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px;
            }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        hr_btn.setToolTip("Hapus avatar hologram kustom dan gunakan logo/emblem.")
        hr_btn.clicked.connect(self._reset_holo)
        holo_btns.addWidget(hr_btn)
        holo_row.addLayout(holo_btns, 1)
        lay.addLayout(holo_row)

        lay.addStretch(1)

        self._refresh_logo_preview()
        self._refresh_holo_preview()

    def _pick_logo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Pilih gambar logo", str(Path.home()),
            "Gambar (*.png *.jpg *.jpeg *.svg *.webp)")
        if path:
            self.logo_picked.emit(path)
            self._refresh_logo_preview()

    def _reset_logo(self):
        self.logo_reset.emit()
        self._scale_slider.blockSignals(True)
        self._scale_slider.setValue(100)
        self._scale_slider.blockSignals(False)
        self._scale_val.setText("100%")
        self._refresh_logo_preview()

    def _pick_holo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Pilih avatar hologram", str(Path.home()),
            "Avatar (*.gif *.png *.jpg *.jpeg *.webp)")
        if path:
            self.holo_picked.emit(path)
            self._refresh_holo_preview()

    def _reset_holo(self):
        self.holo_reset.emit()
        self._refresh_holo_preview()

    def _on_scale_changed(self, value: int):
        self._scale_val.setText(f"{value}%")
        self.logo_scale_changed.emit(int(value))

    def _refresh_logo_preview(self):
        from gui.theme import resolve_logo_path
        from gui.widgets import load_logo_pixmap
        path = resolve_logo_path()
        pm = load_logo_pixmap(path) if path else QPixmap()
        if pm.isNull():
            self._logo_preview.setPixmap(QPixmap())
            self._logo_preview.setText("AL")
            self._logo_preview.setToolTip("Emblem bawaan — belum ada logo kustom.")
        else:
            self._logo_preview.setText("")
            self._logo_preview.setPixmap(pm.scaled(
                62, 62, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
            self._logo_preview.setToolTip(Path(path).name)

    def _refresh_holo_preview(self):
        from PyQt6.QtGui import QMovie
        from gui.theme import ASSETS_DIR
        from gui.widgets import load_logo_pixmap
        found = None
        for name in (
            "holo_avatar.gif",
            "holo_avatar.webp",
            "holo_avatar.png",
            "holo_avatar.jpg",
            "holo_avatar.jpeg",
            "holo_avatar.jpg.jpeg",
        ):
            cand = ASSETS_DIR / name
            if cand.exists():
                found = cand
                break
        if found is None:
            self._holo_preview.setPixmap(QPixmap())
            self._holo_preview.setText("LATOEL")
            self._holo_preview.setToolTip("Belum ada avatar hologram khusus.")
            return
        pm = QPixmap()
        if found.suffix.lower() == ".gif":
            mv = QMovie(str(found))
            if mv.isValid():
                mv.jumpToFrame(0)
                pm = mv.currentPixmap().copy()
            mv.deleteLater()
        else:
            pm = load_logo_pixmap(str(found))
        if pm.isNull():
            self._holo_preview.setPixmap(QPixmap())
            self._holo_preview.setText("ERR")
            self._holo_preview.setToolTip(found.name)
        else:
            self._holo_preview.setText("")
            self._holo_preview.setPixmap(pm.scaled(
                62, 62, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
            self._holo_preview.setToolTip(found.name)

class PluginManagerOverlay(QWidget):
    """Floating overlay — lists built-in & user-imported plugins with ON/OFF,
    plan badges (FREE/TRIAL/PRO/BISNIS/ENT), .lxp/.zip import, and uninstall."""

    _OW = 480

    def __init__(self, plugins: list[dict], parent=None, reload_cb=None):
        super().__init__(parent)
        self._reload_cb = reload_cb
        self._plugins: list[dict] = list(plugins or [])
        self.setAcceptDrops(True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            PluginManagerOverlay {{
                background: rgba(4, 14, 24, 244);
                border: 1px solid {C.PRI};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._OW)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(8)

        hdr = QLabel("◈  ATUR KEAHLIAN & PLUGIN")
        hdr.setFont(hud_font(12, QFont.Weight.Bold))
        hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hdr.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        lay.addWidget(hdr)

        sub = QLabel("Kelola keahlian bawaan & impor paket plugin (.lxp / .zip)")
        sub.setFont(hud_font(8))
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        lay.addWidget(sub)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 2px 0;")
        lay.addWidget(sep)

        rows = QWidget()
        rows.setStyleSheet("background: transparent;")
        self._rl = QVBoxLayout(rows)
        self._rl.setContentsMargins(0, 2, 6, 2)
        self._rl.setSpacing(6)

        self._scroll = QScrollArea()
        self._scroll.setWidget(rows)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }" + scroll_css())
        self._scroll.viewport().setStyleSheet("background: transparent;")
        lay.addWidget(self._scroll, 1)

        self._rebuild_rows()

        self._status_lbl = QLabel("Tarik & lepas file .lxp atau .zip ke sini untuk mengimpor")
        self._status_lbl.setFont(hud_font(7))
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_lbl.setWordWrap(True)
        self._status_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        lay.addWidget(self._status_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        import_btn = QPushButton("+  IMPOR (.LXP / .ZIP)")
        import_btn.setFixedHeight(32)
        import_btn.setFont(hud_font(8, QFont.Weight.Bold))
        import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        import_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(16, 232, 184, 38); color: {C.PRI};
                border: 1px solid {C.PRI}; border-radius: 6px;
            }}
            QPushButton:hover {{ background: rgba(16, 232, 184, 78); }}
        """)
        import_btn.clicked.connect(self._pick_and_import)
        btn_row.addWidget(import_btn, stretch=1)

        close_btn = QPushButton("TUTUP")
        close_btn.setFixedHeight(32)
        close_btn.setFixedWidth(110)
        close_btn.setFont(hud_font(9, QFont.Weight.Bold))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(8, 30, 48, 200); color: {C.TEXT};
                border: 1px solid {C.BORDER_B}; border-radius: 6px;
            }}
            QPushButton:hover {{ color: {C.PRI}; border-color: {C.PRI}; }}
        """)
        close_btn.clicked.connect(self.hide)
        btn_row.addWidget(close_btn)
        lay.addLayout(btn_row)
        self.adjustSize()

    def _rebuild_rows(self) -> None:
        while self._rl.count():
            item = self._rl.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        if not self._plugins:
            empty = QLabel("Tidak ada plugin di folder /plugins atau /user_plugins.")
            empty.setFont(hud_font(8))
            empty.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
            self._rl.addWidget(empty)
        else:
            for p in self._plugins:
                self._rl.addWidget(self._build_row_card(p))
        self._rl.addStretch()
        count = max(1, len(self._plugins))
        self._scroll.setMinimumHeight(min(count, 6) * 44)
        self._rows_h = min(count, 7) * 44

    def sizeHint(self):
        from PyQt6.QtCore import QSize
        return QSize(self._OW, 18 + 64 + getattr(self, "_rows_h", 44) + 84 + 18)

    @staticmethod
    def _pretty_name(raw: str) -> str:
        _special = {
            "youtube": "YouTube",
            "whatsapp": "WhatsApp",
            "word": "Word",
            "excel": "Excel",
            "pdf": "PDF",
            "ocr": "OCR",
            "ai": "AI",
            "url": "URL",
            "qr": "QR",
        }
        parts = [w for w in str(raw or "").replace("-", "_").split("_") if w]
        return " ".join(_special.get(w.lower(), w.capitalize()) for w in parts)

    @staticmethod
    def _plan_badge(plan: str) -> tuple[str, str]:
        p = str(plan or "free").lower()
        return {
            "free": ("FREE", C.TEXT_DIM),
            "trial": ("TRIAL", C.AMB),
            "pro": ("PRO", C.PRI),
            "business": ("BISNIS", C.GREEN),
            "enterprise": ("ENT", C.AMB),
        }.get(p, ("FREE", C.TEXT_DIM))

    def _build_row_card(self, p: dict) -> QFrame:
        card = QFrame()
        card.setFixedHeight(38)
        card.setStyleSheet(f"""
            QFrame {{
                background: rgba(6, 22, 36, 185);
                border: 1px solid {C.BORDER};
                border-radius: 6px;
            }}
            QFrame:hover {{
                background: rgba(9, 32, 52, 220);
                border-color: {C.BORDER_B};
            }}
        """)
        row = QHBoxLayout(card)
        row.setContentsMargins(12, 0, 10, 0)
        row.setSpacing(6)

        dot = QLabel("●")
        dot.setFixedWidth(12)
        dot.setFont(hud_font(7))
        dot.setStyleSheet(
            f"color: {C.GREEN if (p['valid'] and (p.get('builtin') or p.get('enabled'))) else C.TEXT_DIM}; "
            f"background: transparent; border: none;"
        )
        row.addWidget(dot)

        nice = self._pretty_name(p["name"])
        ver = f" v{p['version']}" if p.get("version") else ""
        label_text = f"{nice}{ver}" if p["valid"] else f"{nice}  ({p['file']})"
        lbl = QLabel(label_text)
        lbl.setFont(hud_font(9, QFont.Weight.DemiBold))
        lbl.setStyleSheet(
            f"color: {C.TEXT if p['valid'] else C.TEXT_DIM}; background: transparent; border: none;"
        )
        tip = p["description"] if p["valid"] else p["error"]
        if p.get("category"):
            tip = f"[{p['category']}] {tip}"
        lbl.setToolTip(tip)
        lbl.setWordWrap(False)
        lbl.setMinimumWidth(0)
        lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        row.addWidget(lbl, stretch=1)

        plan_txt, plan_col = self._plan_badge(p.get("plan", "free"))
        plan_lbl = QLabel(plan_txt)
        plan_lbl.setFont(hud_font(7, QFont.Weight.Bold))
        plan_lbl.setStyleSheet(
            f"color: {plan_col}; background: transparent; border: 1px solid {plan_col}; "
            f"border-radius: 4px; padding: 1px 5px;"
        )
        row.addWidget(plan_lbl)

        if p.get("builtin"):
            tag = QLabel("BAWAAN")
            tag.setFont(hud_font(7, QFont.Weight.Bold))
            tag.setStyleSheet(
                f"color: {C.PRI}; background: transparent; border: 1px solid {C.BORDER_A}; "
                f"border-radius: 6px; padding: 2px 6px;"
            )
            row.addWidget(tag)
        elif not p["valid"]:
            tag = QLabel("RUSAK")
            tag.setFont(hud_font(7, QFont.Weight.Bold))
            tag.setStyleSheet(
                f"color: {C.RED}; background: transparent; border: 1px solid {C.RED}; "
                f"border-radius: 6px; padding: 2px 6px;"
            )
            row.addWidget(tag)
        else:
            btn = self._make_switch(bool(p["enabled"]))
            btn._dot = dot
            btn.clicked.connect(lambda _, name=p["name"], b=btn: self._toggle(name, b))
            row.addWidget(btn)

        if p.get("source") == "user" and p.get("package_id"):
            rm_btn = QPushButton("×")
            rm_btn.setFixedSize(22, 22)
            rm_btn.setFont(hud_font(10, QFont.Weight.Bold))
            rm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            rm_btn.setToolTip("Hapus plugin impor ini")
            rm_btn.setStyleSheet(
                f"QPushButton {{ background: transparent; color: {C.TEXT_DIM}; border: none; }}"
                f"QPushButton:hover {{ color: {C.RED}; }}"
            )
            rm_btn.clicked.connect(
                lambda _, pid=p["package_id"], pname=nice: self._uninstall(pid, pname)
            )
            row.addWidget(rm_btn)
        return card

    def _set_status(self, msg: str, color: str | None = None) -> None:
        self._status_lbl.setText(msg)
        self._status_lbl.setStyleSheet(
            f"color: {color or C.TEXT_DIM}; background: transparent;"
        )

    def _refresh_list(self) -> None:
        if callable(self._reload_cb):
            try:
                self._plugins = list(self._reload_cb() or [])
            except Exception as e:
                self._set_status(f"Gagal memuat ulang plugin: {e}", C.RED)
                return
        self._rebuild_rows()

    def _pick_and_import(self) -> None:
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Pilih Paket Plugin Latoel Nexus",
            "",
            "Paket Plugin (*.lxp *.zip)",
        )
        if path:
            self._import_path(path)

    def _import_path(self, path: str) -> None:
        from PyQt6.QtWidgets import QMessageBox
        from core.plugin_packages import inspect_package, install_package
        try:
            mf = inspect_package(path)
        except Exception as e:
            self._set_status(f"Paket ditolak: {e}", C.RED)
            return

        perms = ", ".join(mf.get("permissions") or []) or "Tidak disebutkan"
        action_word = "memperbarui" if mf.get("installed") else "memasang"
        detail = (
            f"Nama: {mf['name']} v{mf['version']}\n"
            f"Kategori: {mf['category']}\n"
            f"Paket / Tier: {str(mf.get('plan', 'free')).upper()}\n"
            f"Akses / Izin: {perms}\n\n"
            f"{mf.get('description') or ''}\n\n"
            f"Lanjutkan {action_word} plugin ini?"
        )
        ans = QMessageBox.question(
            self,
            "Konfirmasi Impor Plugin",
            detail,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            self._set_status("Impor dibatalkan.", C.TEXT_DIM)
            return

        ok, msg, _ = install_package(path)
        if not ok:
            self._set_status(msg, C.RED)
            return
        self._refresh_list()
        self._set_status(msg, C.GREEN)

    def _uninstall(self, package_id: str, display_name: str) -> None:
        from PyQt6.QtWidgets import QMessageBox
        from core.plugin_packages import uninstall_package
        ans = QMessageBox.question(
            self,
            "Hapus Plugin",
            f"Hapus plugin '{display_name}' dari komputer ini?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        ok, msg = uninstall_package(package_id)
        if not ok:
            self._set_status(msg, C.RED)
            return
        self._refresh_list()
        self._set_status(msg, C.AMB)

    def dragEnterEvent(self, event) -> None:
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if any(u.toLocalFile().lower().endswith((".lxp", ".zip")) for u in urls):
            event.acceptProposedAction()
            self._set_status("Lepas file untuk memeriksa & mengimpor plugin…", C.PRI)
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        for u in urls:
            local = u.toLocalFile()
            if local.lower().endswith((".lxp", ".zip")):
                event.acceptProposedAction()
                self._import_path(local)
                return
        event.ignore()

    def _make_switch(self, enabled: bool) -> QPushButton:
        class _NexusSwitch(QPushButton):
            def __init__(self, on: bool, parent=None):
                super().__init__(parent)
                self._on = on
                self.setFixedSize(50, 24)
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

            def set_on(self, on: bool) -> None:
                self._on = bool(on)
                self.update()

            def paintEvent(self, _):
                p = QPainter(self)
                if not p.isActive():
                    return
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                w, h = self.width(), self.height()
                hot = self.underMouse()
                track = QRectF(1.0, 1.0, w - 2.0, h - 2.0)
                if self._on:
                    grn = QColor(C.GREEN)
                    p.setBrush(QColor(0, 62, 36, 235 if hot else 210))
                    p.setPen(QPen(QColor(grn.red(), grn.green(), grn.blue(), 240 if hot else 185), 1.3))
                    p.drawRoundedRect(track, h / 2.0, h / 2.0)
                    kx = w - h + 3.0
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(grn)
                    p.drawEllipse(QRectF(kx, 3.0, h - 6.0, h - 6.0))
                else:
                    dim = QColor(C.BORDER_B if hot else C.TEXT_DIM)
                    p.setBrush(QColor(8, 22, 34, 210))
                    p.setPen(QPen(dim, 1.2))
                    p.drawRoundedRect(track, h / 2.0, h / 2.0)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(C.TEXT_MED if hot else C.TEXT_DIM))
                    p.drawEllipse(QRectF(3.0, 3.0, h - 6.0, h - 6.0))

        return _NexusSwitch(enabled)

    def _style_toggle(self, btn: QPushButton, enabled: bool):
        if hasattr(btn, "set_on"):
            btn.set_on(enabled)
        dot = getattr(btn, "_dot", None)
        if dot is not None:
            dot.setStyleSheet(
                f"color: {C.GREEN if enabled else C.TEXT_DIM}; background: transparent; border: none;"
            )

    def _toggle(self, name: str, btn: QPushButton):
        from memory.config_manager import get_plugin_enabled, save_plugin_enabled
        new_val = not get_plugin_enabled(name)
        save_plugin_enabled(name, new_val)
        self._style_toggle(btn, new_val)


class _HudOverlay(QWidget):
    """Base for the floating panels placed by hand over the HUD.

    They are children of the central widget but sit in no layout, so Qt never
    invalidates the region they occupy when they hide or shrink: the HUD keeps
    painting around them and their last frame stays on screen as a ghost. Any
    overlay positioned with _centre_overlay needs this."""

    def hideEvent(self, e):
        p = self.parentWidget()
        if p is not None:
            # Repaint exactly what we were covering, before we stop covering it.
            p.update(self.geometry())
        super().hideEvent(e)

    def closeEvent(self, e):
        p = self.parentWidget()
        if p is not None:
            p.update(self.geometry())
        super().closeEvent(e)


class ConfirmBanner(_HudOverlay):
    """The gate in front of an action that cannot be taken back.

    The old confirmation was a tool parameter the model filled in itself, which
    means it confirmed its own shutdown requests. This is the interface asking,
    and the answer travels from a human finger to core/confirm.py without the
    model in the loop. Nothing blocks while it is up: the assistant keeps
    talking, so this costs no latency — unlike the old gate, which spent two
    tool round trips on every power command."""

    answered = pyqtSignal(bool)
    _OW = 430

    def __init__(self, title: str, detail: str, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            ConfirmBanner {{
                background: rgba(14, 3, 0, 250);
                border: 1px solid {C.ACC};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._OW)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(8)

        hdr = QLabel("◈  KONFIRMASI")
        hdr.setFont(hud_font(11, QFont.Weight.Bold))
        hdr.setStyleSheet(f"color: {C.ACC}; background: transparent;")
        lay.addWidget(hdr)

        ttl = QLabel(title)
        ttl.setWordWrap(True)
        ttl.setFont(hud_font(10, QFont.Weight.Bold))
        ttl.setStyleSheet(f"color: {C.TEXT}; background: transparent;")
        lay.addWidget(ttl)

        if detail:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setMaximumHeight(240)
            scroll.setStyleSheet(
                "QScrollArea { background: transparent; border: 1px solid "
                f"{C.BORDER}; border-radius: 6px; }}" + scroll_css()
            )
            dtl = QLabel(detail)
            dtl.setWordWrap(True)
            dtl.setFont(hud_font(8))
            dtl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            dtl.setStyleSheet(
                f"color: {C.TEXT_MED}; background: transparent; padding: 6px;"
            )
            scroll.setWidget(dtl)
            lay.addWidget(scroll)

        row = QHBoxLayout(); row.setSpacing(8)

        yes = QPushButton("▸  KONFIRMASI")
        yes.setFixedHeight(32)
        yes.setFont(hud_font(9, QFont.Weight.Bold))
        yes.setCursor(Qt.CursorShape.PointingHandCursor)
        yes.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.ACC};
                border: 1px solid {C.ACC}; border-radius: 6px; }}
            QPushButton:hover {{ background: rgba(255,107,0,40); }}
        """)
        yes.clicked.connect(lambda: self.answered.emit(True))
        row.addWidget(yes)

        no = QPushButton("BATAL")
        no.setFixedHeight(32)
        no.setFont(hud_font(9))
        no.setCursor(Qt.CursorShape.PointingHandCursor)
        no.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        no.clicked.connect(lambda: self.answered.emit(False))
        row.addWidget(no)
        lay.addLayout(row)

        # Default focus on CANCEL: if someone hits Enter without reading, the
        # safe answer wins.
        no.setDefault(True)
        no.setFocus()


class AudioDeviceOverlay(_HudOverlay):
    """Choose which microphone JARVIS listens to and which speakers it uses.

    Both audio streams used to open with no `device=` at all, so they always
    took the OS default — which on Windows moves by itself the moment a headset
    is plugged in. 'JARVIS can't hear me' is usually 'JARVIS is listening to the
    webcam'."""

    picked = pyqtSignal()      # emitted after Apply, when something changed

    # THESE EXIST BECAUSE QTimer.singleShot FROM A WORKER THREAD NEVER FIRES.
    #
    # The first version posted results back with `QTimer.singleShot(0, fn)` from
    # inside the audio thread. A QTimer belongs to the thread that creates it,
    # and that thread has no event loop — so the timer was created, never ran,
    # and the panel sat on "Speak now…" for ever while the recording finished
    # silently behind it. Reported as "I saw no sign of anything at all", which
    # is precisely what it looked like.
    #
    # A signal is the thread-safe way across: Qt queues it onto the receiving
    # object's thread, which for a widget is the GUI thread. Both carry only
    # plain values — never a widget — because the widgets belong to the GUI
    # thread and the worker must not touch them even to pass them along.
    _level_seen = pyqtSignal(int)          # 0-100, while recording
    _test_result = pyqtSignal(str, bool)   # sentence, was it good

    _OW = 460

    def __init__(self, parent=None):
        super().__init__(parent)
        from core.audio_devices import list_devices, DEFAULT_LABEL
        from memory.config_manager import get_input_device, get_output_device

        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            AudioDeviceOverlay {{
                background: rgba(0, 6, 10, 245);
                border: 1px solid {C.PRI};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._OW)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(8)

        hdr = QLabel("◈  PERANGKAT AUDIO")
        hdr.setFont(hud_font(12, QFont.Weight.Bold))
        hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hdr.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        lay.addWidget(hdr)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 2px 0;")
        lay.addWidget(sep)

        _combo_css = (
            f"QComboBox {{ background: rgba(6, 22, 36, 210); color: {C.TEXT}; "
            f"border: 1px solid {C.BORDER_B}; border-radius: 6px; padding: 5px 10px; }}"
            f"QComboBox:hover {{ border-color: {C.PRI}; }}"
            f"QComboBox QAbstractItemView {{ background: #04121d; color: {C.TEXT}; "
            f"selection-background-color: {C.PRI_GHO}; border: 1px solid {C.BORDER_B}; }}"
        )

        _test_css = (
            f"QPushButton {{ background: rgba(6, 22, 36, 190); color: {C.TEXT_MED}; "
            f"border: 1px solid {C.BORDER_B}; border-radius: 6px; }}"
            f"QPushButton:hover {{ color: {C.PRI}; border-color: {C.PRI}; }}"
            f"QPushButton:disabled {{ color: {C.BORDER}; }}"
        )

        def _row(label: str, kind: str, current: str) -> QComboBox:
            cap = QLabel(label)
            cap.setFont(hud_font(8))
            cap.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
            lay.addWidget(cap)

            box = QComboBox()
            box.setFont(hud_font(9))
            box.setFixedHeight(30)
            box.setStyleSheet(_combo_css)
            # The list is served from a cache warmed on a background thread at
            # startup, so opening this panel never blocks the Qt thread on the
            # host audio API.
            box.addItem(DEFAULT_LABEL, "")
            for name in list_devices(kind):
                box.addItem(name, name)
            idx = box.findData(current) if current else 0
            box.setCurrentIndex(idx if idx >= 0 else 0)
            if current and idx < 0:
                # Saved device is not plugged in right now. Show it rather than
                # silently resetting the user's choice to default.
                box.addItem(f"{current}  (tidak terhubung)", current)
                box.setCurrentIndex(box.count() - 1)

            # THE ONE CHECK THE STARTUP PROBE CANNOT MAKE.
            #
            # core/audio_devices decides at launch whether a device opens and
            # whether it moves audio, and it does that with silence. A muted
            # microphone, a level slider at zero and a privacy shutter all pass
            # every one of those tests and still deliver a flat line — the only
            # thing that separates them from a working microphone is a person
            # speaking into it.
            #
            # So the button is here, beside the dropdown, in the panel somebody
            # opens when JARVIS cannot hear them. It replaces a loose
            # `ses_testi.py` in the project root that nobody would ever find.
            btn_row = QHBoxLayout(); btn_row.setSpacing(6)
            btn_row.addWidget(box, 1)
            test = QPushButton("TES")
            test.setFixedSize(64, 30)
            test.setFont(hud_font(8, QFont.Weight.Bold))
            test.setCursor(Qt.CursorShape.PointingHandCursor)
            test.setStyleSheet(_test_css)
            btn_row.addWidget(test)
            lay.addLayout(btn_row)

            # A meter, because a static label is indistinguishable from a hang.
            # Three seconds of "Speak now" with nothing moving was reported as
            # "I saw no sign of anything" — correctly, since nothing on screen
            # responded to the user's voice.
            meter = QProgressBar()
            meter.setRange(0, 100)
            meter.setValue(0)
            meter.setTextVisible(False)
            meter.setFixedHeight(6)
            meter.setStyleSheet(
                f"QProgressBar {{ background: #000d12; border: 1px solid {C.BORDER}; "
                f"border-radius: 3px; }}"
                f"QProgressBar::chunk {{ background: {C.PRI}; border-radius: 2px; }}")
            meter.hide()
            lay.addWidget(meter)

            result = QLabel("")
            result.setWordWrap(True)
            result.setFont(hud_font(7))
            result.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
            lay.addWidget(result)

            test.clicked.connect(
                lambda _=False, k=kind, b=box, t=test, r=result, m=meter:
                    self._run_test(k, b, t, r, m))
            return box

        # Which row is being tested right now. One at a time — the button is
        # disabled for the duration — so a single slot is enough, and it keeps
        # widgets off the signal payload.
        self._active = None                # (button, label, meter)
        self._level_seen.connect(self._on_level)
        self._test_result.connect(self._on_result)

        self._in_box  = _row("MIKROFON — yang dipakai Latoel Nexus mendengar Anda",
                             "input", get_input_device())
        lay.addSpacing(4)
        self._out_box = _row("SPEAKER — yang dipakai Latoel Nexus berbicara",
                             "output", get_output_device())

        # ── Output volume, beside the output device ──────────────────────────
        #
        # Choosing "Realtek(R) Audio" here and finding it far too quiet used to
        # mean leaving this panel, opening the system sound settings, finding
        # the same endpoint again and moving a slider there. The volume belongs
        # next to the device it applies to.
        _vol_now = None
        try:
            from core.audio_devices import get_output_volume
            # The SELECTED output, not the system default. Somebody puts the
            # assistant on their speakers and keeps everything else in their
            # headphones; a slider labelled with one device that moves the
            # other is worse than no slider at all.
            _vol_now = get_output_volume(self._out_box.currentData() or "")
        except Exception:
            pass

        if _vol_now is not None:
            vcap = QLabel("VOLUME KELUARAN")
            vcap.setFont(hud_font(8))
            vcap.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
            lay.addSpacing(4)
            lay.addWidget(vcap)

            vrow = QHBoxLayout(); vrow.setSpacing(8)
            self._vol = QSlider(Qt.Orientation.Horizontal)
            self._vol.setRange(0, 100)
            self._vol.setValue(int(_vol_now))
            self._vol.setFixedHeight(22)
            self._vol.setStyleSheet(
                f"QSlider::groove:horizontal {{ background: #000d12; height: 4px; "
                f"border: 1px solid {C.BORDER}; border-radius: 2px; }}"
                f"QSlider::sub-page:horizontal {{ background: {C.PRI_DIM}; "
                f"border-radius: 2px; }}"
                f"QSlider::handle:horizontal {{ background: {C.PRI}; width: 10px; "
                f"margin: -5px 0; border-radius: 5px; }}")
            self._vol_lbl = QLabel(f"{int(_vol_now)}%")
            self._vol_lbl.setFont(hud_font(8))
            self._vol_lbl.setFixedWidth(40)
            self._vol_lbl.setStyleSheet(f"color: {C.TEXT}; background: transparent;")
            vrow.addWidget(self._vol, 1)
            vrow.addWidget(self._vol_lbl)
            lay.addLayout(vrow)

            # valueChanged fires for every pixel of a drag, and each one is a
            # COM call into the audio endpoint. sliderReleased fires once, when
            # the user has decided — the label still follows the handle so the
            # number moves while they drag.
            self._vol.valueChanged.connect(
                lambda v: self._vol_lbl.setText(f"{v}%"))
            self._vol.sliderReleased.connect(self._apply_volume)
            self._out_box.currentIndexChanged.connect(
                lambda _i: self._volume_follows_device())

        note = QLabel("Menerapkan akan menyambung ulang sesi. Percakapan Anda tetap tersimpan.")
        note.setWordWrap(True)
        note.setFont(hud_font(7))
        note.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        lay.addSpacing(6)
        lay.addWidget(note)

        row = QHBoxLayout(); row.setSpacing(8)
        ok = QPushButton("▸  TERAPKAN")
        ok.setFixedHeight(32)
        ok.setFont(hud_font(9, QFont.Weight.Bold))
        ok.setCursor(Qt.CursorShape.PointingHandCursor)
        ok.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.PRI};
                border: 1px solid {C.PRI_DIM}; border-radius: 6px; }}
            QPushButton:hover {{ background: {C.PRI_GHO}; border-color: {C.PRI}; }}
        """)
        ok.clicked.connect(self._apply)
        row.addWidget(ok)

        cancel = QPushButton("TUTUP")
        cancel.setFixedHeight(32)
        cancel.setFont(hud_font(9))
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        cancel.clicked.connect(self.hide)
        row.addWidget(cancel)
        lay.addLayout(row)

    def _apply_volume(self):
        """Set the system output volume from the slider, off the Qt thread.

        The Windows path goes through COM, which can block for tens of
        milliseconds; that is not long enough to see but is long enough to
        stutter a drag, and there is no reason to make the interface wait for
        it.
        """
        import threading
        value = self._vol.value()
        device = self._out_box.currentData() or ""

        def _work():
            from core import audio_devices
            if not audio_devices.set_output_volume(value, device):
                print(f"[Audio] the volume of '{device}' could not be set "
                      f"to {value}%")

        threading.Thread(target=_work, daemon=True, name="audio-volume").start()

    def _volume_follows_device(self):
        """Re-read the slider when the chosen output changes.

        Each device keeps its own level, so leaving the handle where it was
        would show the previous device's volume against the new device's name —
        and the next drag would then jump it there.
        """
        if not hasattr(self, "_vol"):
            return
        try:
            from core.audio_devices import get_output_volume
            now = get_output_volume(self._out_box.currentData() or "")
        except Exception:
            now = None
        if now is None:
            return
        self._vol.blockSignals(True)
        self._vol.setValue(int(now))
        self._vol.blockSignals(False)
        self._vol_lbl.setText(f"{int(now)}%")

    def _run_test(self, kind, box, button, label, meter=None):
        """Record or play for real, off the Qt thread.

        Both calls block for seconds — recording waits for the user to speak,
        the tone waits for itself — and doing that on the Qt thread freezes the
        HUD, which is the mistake Mark LV already paid for once with a 2.1
        second wake-word import in the settings drawer.

        Results come back by signal, not by timer. See the note on
        `_level_seen` above for why that distinction is the whole feature.
        """
        import threading

        name = box.currentData() or ""
        self._active = (button, label, meter)
        button.setEnabled(False)
        label.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        label.setText("Bicara sekarang…" if kind == "input" else "Memutar nada…")
        if meter is not None and kind == "input":
            meter.setValue(0)
            meter.show()

        def _work():
            from core import audio_devices
            try:
                if kind == "input":
                    res = audio_devices.measure_input(
                        name,
                        on_level=lambda f: self._level_seen.emit(int(f * 100)))
                    text = f"puncak {res['peak']}  —  {res['verdict']}"
                else:
                    res = audio_devices.play_tone(name)
                    text = res["verdict"]
                good = bool(res.get("ok", False))
            except Exception as e:
                text, good = f"Tesnya sendiri gagal: {e}", False
            self._test_result.emit(text, good)

        threading.Thread(target=_work, daemon=True, name=f"audio-test-{kind}").start()

    def _on_level(self, value: int):
        """A live level, already on the GUI thread thanks to the signal."""
        if self._active and self._active[2] is not None:
            self._active[2].setValue(max(0, min(100, value)))

    def _on_result(self, text: str, good: bool):
        if not self._active:
            return
        button, label, meter = self._active
        self._active = None
        button.setEnabled(True)
        if meter is not None:
            meter.setValue(0)
            meter.hide()
        label.setStyleSheet(
            f"color: {C.PRI if good else C.TEXT_DIM}; background: transparent;")
        label.setText(text)

    def _apply(self):
        from memory.config_manager import (
            get_input_device, get_output_device,
            save_input_device, save_output_device,
        )
        new_in  = self._in_box.currentData()  or ""
        new_out = self._out_box.currentData() or ""
        changed = (new_in != get_input_device()) or (new_out != get_output_device())
        save_input_device(new_in)
        save_output_device(new_out)
        self.hide()
        # Only rebuild the session if something actually moved — a no-op Apply
        # should not cost a reconnect.
        if changed:
            self.picked.emit()


class MemoryOverlay(_HudOverlay):
    """Everything JARVIS has stored about you, and when it learned it.

    Memory used to be a 2200-character store that deleted its oldest entries
    when full and mentioned it only on stdout. The cap is gone; this panel is
    the other half of that change — a memory you cannot inspect is a memory you
    cannot trust, and 'delete' has to be something the person can do."""

    _OW = 520

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            MemoryOverlay {{
                background: rgba(0, 6, 10, 246);
                border: 1px solid {C.BORDER_B};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._OW)

        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(20, 16, 20, 16)
        self._lay.setSpacing(5)
        self._rebuild()

    def _clear_layout(self):
        """Take every item out of the layout and detach it from the widget tree
        in this call.

        deleteLater() on its own is not enough: it queues destruction for the
        next event-loop pass, and until then the old rows are still children of
        this widget and still paint — which is what drew half of the previous
        panel over the new one. setParent(None) removes them from the tree now;
        deleteLater() then frees them safely."""
        while self._lay.count():
            item = self._lay.takeAt(0)
            w = item.widget()
            if w is not None:
                # hide() stops it painting in this frame; deleteLater() frees it
                # safely afterwards. setParent(None) would also stop the paint,
                # but it turns the widget into a top-level window for the moment
                # between the two calls, which is not something to leave lying
                # around inside a click handler.
                w.hide()
                w.deleteLater()
                continue
            sub = item.layout()
            if sub is not None:
                while sub.count():
                    si = sub.takeAt(0)
                    sw = si.widget()
                    if sw is not None:
                        sw.hide()
                        sw.deleteLater()
                sub.deleteLater()

    def _settle(self, before):
        """Size the panel to its content, re-centre it, and repaint what the old
        size covered.

        The re-size has to happen here rather than at the end of _rebuild
        because Qt has not polished the freshly-created children at that point,
        so the size hint it would read is the empty-layout one. Measured: a
        first adjustSize() returned 32 px for a panel whose content needed 155,
        and a second call — after the same widgets had been through the event
        loop — returned 155. So this runs twice: once now, once on the next
        turn, from _rebuild.

        The re-centre and the repaint are needed because the overlay is placed
        by hand and is in no layout: shrinking it leaves it off-centre and
        leaves its former pixels on screen, since nothing tells the parent that
        region changed. The repaint has to cover the union of the old and new
        rectangles."""
        self._lay.invalidate()
        self._lay.activate()
        self.updateGeometry()
        self.adjustSize()

        p = self.parentWidget()
        if p is None:
            self.update()
            return
        self.move(max(0, (p.width()  - self.width())  // 2),
                  max(0, (p.height() - self.height()) // 2))
        p.update(before.united(self.geometry()))
        self.update()

    def _rebuild(self):
        before = self.geometry()
        self._clear_layout()

        from memory.memory_manager import all_entries_for_ui

        hdr = QLabel("◈  YANG DIINGAT LATOEL NEXUS")
        hdr.setFont(hud_font(12, QFont.Weight.Bold))
        hdr.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        self._lay.addWidget(hdr)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 2px 0;")
        self._lay.addWidget(sep)

        rows = all_entries_for_ui()

        cap = QLabel(f"{len(rows)} fakta tersimpan — terbaru dulu. "
                     f"Tidak ada yang dikirim ke mana pun; semuanya tersimpan di "
                     f"memory/long_term.json di komputer ini.")
        cap.setWordWrap(True)
        cap.setFont(hud_font(7))
        cap.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        self._lay.addWidget(cap)

        if not rows:
            empty = QLabel("Belum ada yang tersimpan.")
            empty.setFont(hud_font(9))
            empty.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent;")
            self._lay.addWidget(empty)
        else:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFixedHeight(min(420, 34 * len(rows) + 10))
            scroll.setStyleSheet(
                f"QScrollArea {{ border: 1px solid {C.BORDER}; border-radius: 6px; "
                f"background: transparent; }}"
            )
            inner = QWidget()
            ilay  = QVBoxLayout(inner)
            ilay.setContentsMargins(6, 6, 6, 6)
            ilay.setSpacing(3)

            for r in rows:
                line = QHBoxLayout(); line.setSpacing(6)
                txt = QLabel(f"<b>{r['key'].replace('_', ' ')}</b> "
                             f"<span style='color:{C.TEXT_MED}'>— {r['value']}</span>")
                txt.setWordWrap(True)
                txt.setFont(hud_font(8))
                txt.setStyleSheet(f"color: {C.TEXT}; background: transparent;")
                line.addWidget(txt, 1)

                meta = QLabel(f"{r['category'][:4]} · {r['updated'] or '—'}")
                meta.setFont(hud_font(7))
                meta.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
                line.addWidget(meta)

                rm = QPushButton("✕")
                rm.setFixedSize(20, 20)
                rm.setFont(hud_font(8, QFont.Weight.Bold))
                rm.setCursor(Qt.CursorShape.PointingHandCursor)
                rm.setToolTip("Lupakan ini")
                rm.setStyleSheet(f"""
                    QPushButton {{ background: transparent; color: {C.TEXT_DIM};
                        border: 1px solid {C.BORDER}; border-radius: 6px; }}
                    QPushButton:hover {{ color: {C.RED}; border-color: {C.RED}; }}
                """)
                rm.clicked.connect(
                    lambda _=False, c=r["category"], k=r["key"]: self._forget(c, k))
                line.addWidget(rm)

                holder = QWidget()
                holder.setLayout(line)
                ilay.addWidget(holder)

            ilay.addStretch()
            scroll.setWidget(inner)
            self._lay.addWidget(scroll)

        close = QPushButton("TUTUP")
        close.setFixedHeight(30)
        close.setFont(hud_font(9))
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        close.clicked.connect(self.hide)
        self._lay.addWidget(close)

        self._settle(before)
        # …and again once Qt has polished the new children, because the size
        # hint is not final until then. Harmless when the first pass already
        # got it right: _settle is idempotent.
        QTimer.singleShot(0, lambda g=before: self._settle(g))

    def _forget(self, category: str, key: str):
        from memory.memory_manager import forget
        forget(key, category)
        # Rebuild on the NEXT event-loop turn, not inside this click handler.
        # The rebuild destroys the very ✕ button that emitted this signal, and
        # Qt is entitled to touch the sender after a slot returns; tearing it
        # down mid-emission is how a widget ends up half-alive on screen.
        QTimer.singleShot(0, self._rebuild)


class _ScrollSafeCombo(QComboBox):
    """A dropdown that does not change when you scroll past it.

    Qt's default is that a combo box under the pointer swallows the wheel and
    steps its own value with it. Inside a scrolling panel that is not a
    convenience, it is a trap: scrolling down the list of settings silently
    changes whichever ones the pointer crossed on the way, and nothing on screen
    says so. It was reported as "selections move around when I scroll", and it
    is the same bug every Qt settings panel has until somebody fixes it.

    The wheel is only accepted when the box has been clicked into. Otherwise the
    event is passed up, which is what makes the panel scroll instead.
    """

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        # StrongFocus so it can still be tabbed to and used from the keyboard;
        # the wheel is gated on having focus, not on being focusable.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, e):
        if self.hasFocus():
            super().wheelEvent(e)
        else:
            e.ignore()




class ClipboardPanel(QWidget):
    """Floating panel shown when text is copied — offers quick Jarvis actions."""

    action_requested = pyqtSignal(str)
    _W, _H = 326, 112

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            ClipboardPanel {{
                background: rgba(0, 8, 14, 248);
                border: 1px solid {C.BORDER_B};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._W)
        self._clip_text = ""

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 7)
        lay.setSpacing(4)

        hdr = QHBoxLayout(); hdr.setSpacing(4)
        icon_lbl = QLabel("◈  TEKS TERSALIN TERDETEKSI")
        icon_lbl.setFont(hud_font(7, QFont.Weight.Bold))
        icon_lbl.setStyleSheet(f"color: {C.ACC2}; background: transparent;")
        hdr.addWidget(icon_lbl); hdr.addStretch()
        x_btn = QPushButton("✕")
        x_btn.setFixedSize(16, 16)
        x_btn.setFont(hud_font(8))
        x_btn.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
        x_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        x_btn.clicked.connect(self.hide)
        hdr.addWidget(x_btn)
        lay.addLayout(hdr)

        self._preview = QLabel()
        self._preview.setFont(hud_font(8))
        self._preview.setStyleSheet(f"""
            color: {C.TEXT}; background: {C.PANEL2};
            border: 1px solid {C.BORDER}; border-radius: 6px; padding: 4px 6px;
        """)
        self._preview.setWordWrap(False)
        self._preview.setFixedHeight(28)
        lay.addWidget(self._preview)

        btn_row = QHBoxLayout(); btn_row.setSpacing(4)
        _bs = (f"QPushButton {{ background: {C.PANEL2}; color: {C.TEXT_MED}; "
               f"border: 1px solid {C.BORDER}; border-radius: 6px; }}"
               f"QPushButton:hover {{ color: {C.PRI}; border-color: {C.BORDER_B}; }}")
        # Label tombol dalam Bahasa Indonesia; teks perintah ke model tetap
        # seperti semula agar perilaku tidak berubah.
        for label, cmd_fmt in [
            ("TERJEMAH", "Translate this text to English: {text}"),
            ("RINGKAS",  "Summarise this: {text}"),
            ("JELASKAN", "Explain this: {text}"),
            ("PERBAIKI", "Fix grammar and spelling: {text}"),
        ]:
            b = QPushButton(label)
            b.setFixedHeight(26)
            b.setFont(hud_font(7, QFont.Weight.Bold))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(_bs)
            b.clicked.connect(lambda _, c=cmd_fmt: self._trigger(c))
            btn_row.addWidget(b)
        lay.addLayout(btn_row)

        self._dismiss_timer = QTimer(self)
        self._dismiss_timer.setSingleShot(True)
        self._dismiss_timer.timeout.connect(self.hide)
        self.hide()

    def _trigger(self, cmd_fmt: str):
        if self._clip_text:
            self.action_requested.emit(cmd_fmt.format(text=self._clip_text[:800]))
        self.hide()

    def show_clipboard(self, text: str):
        self._clip_text = text
        raw_one_line = " ".join(text.splitlines()).strip()
        avail = max(120, self._preview.width() - 16) if self._preview.width() > 40 else 280
        elided = self._preview.fontMetrics().elidedText(
            f'"{raw_one_line}"', Qt.TextElideMode.ElideRight, avail
        )
        self._preview.setText(elided)
        self._preview.setToolTip(raw_one_line[:400])
        self.show(); self.raise_()
        self._dismiss_timer.start(8000)


class PluginSettingsOverlay(QWidget):
    """Floating overlay — renders per-plugin settings forms.

    Fully generic: it iterates the settings schemas a plugin declared via its
    PLUGIN_SETTINGS constant (delivered by PluginRegistry.settings_schemas) and
    builds a form for each. It knows NOTHING about any specific plugin, so the
    core stays clean and plugins remain pure drop-in — install a plugin that
    declares fields (e.g. the 3D-printer suite) and its section appears here;
    install none and this panel simply says there's nothing to configure.
    """

    _test_done = pyqtSignal(str, bool, str)   # namespace, ok, message
    _OW = 820

    def __init__(self, sections: list[dict], parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            PluginSettingsOverlay {{
                background: rgba(0, 6, 10, 245);
                border: 1px solid {C.BORDER_B};
                border-radius: 10px;
            }}
        """)
        self._sections = sections or []
        self._widgets: dict[tuple, object] = {}    # (namespace, key) -> input widget
        self._types:   dict[tuple, str]    = {}     # (namespace, key) -> field type
        self._status_labels: dict[str, QLabel] = {} # namespace -> status QLabel
        self._test_done.connect(self._on_test_done)

        self._fs = (f"QLineEdit {{ background: {C.DARK}; color: {C.TEXT}; "
                    f"border: 1px solid {C.BORDER}; border-radius: 6px; padding: 4px 8px; }}"
                    f"QLineEdit:focus {{ border: 1px solid {C.PRI}; }}")

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 16, 22, 16)
        root.setSpacing(8)

        root.addWidget(self._lbl("◈  PENGATURAN PLUGIN", 12, True))
        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 2px 0;")
        root.addWidget(sep)

        if not self._sections:
            root.addWidget(self._lbl(
                "Belum ada plugin yang bisa dikonfigurasi.\nTaruh plugin yang "
                "membutuhkan pengaturan (mis. suite printer 3D) ke folder plugins "
                "dan bagian pengaturannya akan muncul di sini.", 9, color=C.TEXT_DIM))
        else:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setStyleSheet("QScrollArea { background: transparent; }")
            inner = QWidget()
            inner.setStyleSheet("background: transparent;")
            form = QVBoxLayout(inner)
            form.setContentsMargins(0, 0, 6, 0)
            form.setSpacing(6)
            for sec in self._sections:
                self._build_section(form, sec)
            form.addStretch(1)
            scroll.setWidget(inner)
            root.addWidget(scroll, 1)

        # ── bottom buttons ───────────────────────────────────────────────────
        btn_row = QHBoxLayout(); btn_row.setSpacing(8)
        if self._sections:
            save_btn = QPushButton("▸  SIMPAN")
            save_btn.setFixedHeight(34)
            save_btn.setFont(hud_font(9, QFont.Weight.Bold))
            save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            save_btn.setStyleSheet(f"""
                QPushButton {{ background: transparent; color: {C.PRI};
                    border: 1px solid {C.PRI_DIM}; border-radius: 6px; }}
                QPushButton:hover {{ background: {C.PRI_GHO}; border: 1px solid {C.PRI}; }}
            """)
            save_btn.clicked.connect(self._save_all)
            btn_row.addWidget(save_btn)

        close_btn = QPushButton("TUTUP")
        close_btn.setFixedHeight(34)
        close_btn.setFont(hud_font(9))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        close_btn.clicked.connect(self.hide)
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)

    # ── helpers ───────────────────────────────────────────────────────────────
    def _lbl(self, txt, fs=9, bold=False, color=C.PRI,
             align=Qt.AlignmentFlag.AlignLeft):
        w = QLabel(txt); w.setAlignment(align); w.setWordWrap(True)
        w.setFont(hud_font(fs,
                        QFont.Weight.Bold if bold else QFont.Weight.Normal))
        w.setStyleSheet(f"color: {color}; background: transparent;")
        return w

    def _build_section(self, form: QVBoxLayout, sec: dict):
        ns     = sec.get("namespace") or sec.get("plugin") or "plugin"
        title  = sec.get("title") or ns
        fields = sec.get("fields") or []
        values = sec.get("values") or {}

        form.addSpacing(4)
        form.addWidget(self._lbl(title, 10, True, C.PRI))

        grid = QGridLayout()
        grid.setContentsMargins(0, 2, 0, 2)
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        row_idx = 0
        col_idx = 0

        for field in fields:
            if not isinstance(field, dict) or not field.get("key"):
                continue
            key   = field["key"]
            ftype = (field.get("type") or "text").lower()
            label = field.get("label") or key
            default = field.get("default")
            stored  = values.get(key, default)

            cell = QWidget()
            cell.setStyleSheet("background: transparent;")
            cell_lay = QVBoxLayout(cell)
            cell_lay.setContentsMargins(0, 0, 0, 0)
            cell_lay.setSpacing(4)
            cell_lay.addWidget(self._lbl(label.upper(), 8, color=C.TEXT_DIM))

            if ftype == "choice":
                w = QComboBox()
                w.addItems([str(o) for o in field.get("options", [])])
                w.setFont(hud_font(9))
                w.setFixedHeight(30)
                w.setStyleSheet(
                    f"QComboBox {{ background: {C.DARK}; color: {C.TEXT}; "
                    f"border: 1px solid {C.BORDER}; border-radius: 6px; padding: 2px 8px; }}"
                    f"QComboBox QAbstractItemView {{ background: {C.DARK}; color: {C.TEXT}; "
                    f"selection-background-color: {C.PRI_GHO}; }}")
                if stored is not None:
                    w.setCurrentText(str(stored))
                self._widgets[(ns, key)] = w
                self._types[(ns, key)]   = ftype
                cell_lay.addWidget(w)
            elif ftype in ("toggle", "checkbox"):
                w = QPushButton()
                w.setCheckable(True)
                w.setChecked(bool(stored))
                w.setFixedHeight(28)
                w.setFont(hud_font(8, QFont.Weight.Bold))
                w.setCursor(Qt.CursorShape.PointingHandCursor)
                self._style_toggle(w)
                w.toggled.connect(lambda _=False, b=w: self._style_toggle(b))
                self._widgets[(ns, key)] = w
                self._types[(ns, key)]   = ftype
                cell_lay.addWidget(w, 0, Qt.AlignmentFlag.AlignLeft)
            elif ftype == "folder":
                row_w = QWidget()
                row_lay = QHBoxLayout(row_w)
                row_lay.setContentsMargins(0, 0, 0, 0)
                row_lay.setSpacing(6)
                w = QLineEdit("" if stored is None else str(stored))
                w.setFont(hud_font(10))
                w.setFixedHeight(30)
                w.setStyleSheet(self._fs)
                if field.get("placeholder"):
                    w.setPlaceholderText(str(field["placeholder"]))
                pick_btn = QPushButton("PILIH")
                pick_btn.setFixedSize(64, 30)
                pick_btn.setFont(hud_font(8, QFont.Weight.Bold))
                pick_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                pick_btn.setStyleSheet(f"""
                    QPushButton {{ background: #00091a; color: {C.PRI};
                        border: 1px solid {C.PRI_DIM}; border-radius: 6px; }}
                    QPushButton:hover {{ background: {C.PRI_GHO}; border-color: {C.PRI}; }}
                """)
                def _pick_folder(_checked=False, le=w, lbl_txt=label):
                    cur = le.text().strip()
                    start_dir = cur if (cur and Path(cur).is_dir()) else str(Path.home())
                    chosen = QFileDialog.getExistingDirectory(
                        self, f"Pilih {lbl_txt}", start_dir
                    )
                    if chosen:
                        le.setText(chosen)
                pick_btn.clicked.connect(_pick_folder)
                row_lay.addWidget(w, 1)
                row_lay.addWidget(pick_btn)
                self._widgets[(ns, key)] = w
                self._types[(ns, key)]   = ftype
                cell_lay.addWidget(row_w)
                if col_idx != 0:
                    row_idx += 1
                    col_idx = 0
                grid.addWidget(cell, row_idx, 0, 1, 2, Qt.AlignmentFlag.AlignTop)
                row_idx += 1
                continue
            else:  # text / password
                w = QLineEdit("" if stored is None else str(stored))
                w.setFont(hud_font(10))
                w.setFixedHeight(30)
                w.setStyleSheet(self._fs)
                if field.get("placeholder"):
                    w.setPlaceholderText(str(field["placeholder"]))
                if ftype == "password":
                    w.setEchoMode(QLineEdit.EchoMode.Password)
                self._widgets[(ns, key)] = w
                self._types[(ns, key)]   = ftype
                cell_lay.addWidget(w)

            grid.addWidget(cell, row_idx, col_idx, Qt.AlignmentFlag.AlignTop)
            col_idx += 1
            if col_idx >= 2:
                col_idx = 0
                row_idx += 1

        form.addLayout(grid)

        # optional test/connect action button + status line
        action = sec.get("action")
        if isinstance(action, dict) and callable(action.get("run")):
            form.addSpacing(2)
            ab = QPushButton(str(action.get("label") or "TES"))
            ab.setFixedHeight(30)
            ab.setFont(hud_font(8, QFont.Weight.Bold))
            ab.setCursor(Qt.CursorShape.PointingHandCursor)
            ab.setStyleSheet(f"""
                QPushButton {{ background: #00091a; color: {C.PRI};
                    border: 1px solid {C.PRI_DIM}; border-radius: 6px; }}
                QPushButton:hover {{ background: {C.PRI_GHO}; border-color: {C.PRI}; }}
            """)
            ab.clicked.connect(lambda _=False, n=ns: self._run_action(n))
            form.addWidget(ab)

        status = self._lbl("", 8, color=C.TEXT_DIM)
        self._status_labels[ns] = status
        form.addWidget(status)

        line = QFrame(); line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"color: {C.BORDER}; margin: 4px 0;")
        form.addWidget(line)

    def _style_toggle(self, btn: QPushButton):
        on = btn.isChecked()
        btn.setFixedSize(78, 24)
        btn.setText("AKTIF  ●" if on else "○  OFF")
        if on:
            btn.setStyleSheet(
                f"QPushButton {{ background: rgba(0, 62, 36, 225); color: {C.GREEN}; "
                f"border: 1.2px solid {C.GREEN}; border-radius: 12px; font-weight: bold; }}"
                f"QPushButton:hover {{ background: rgba(0, 82, 48, 240); }}"
            )
        else:
            btn.setStyleSheet(
                f"QPushButton {{ background: rgba(8, 22, 34, 210); color: {C.TEXT_DIM}; "
                f"border: 1.2px solid {C.BORDER_B}; border-radius: 12px; }}"
                f"QPushButton:hover {{ color: {C.TEXT}; border-color: {C.PRI}; }}"
            )

    # ── data ──────────────────────────────────────────────────────────────────
    def _gather(self, ns: str) -> dict:
        out = {}
        for (n, key), w in self._widgets.items():
            if n != ns:
                continue
            t = self._types.get((n, key), "text")
            if t == "choice":
                out[key] = w.currentText()
            elif t in ("toggle", "checkbox"):
                out[key] = w.isChecked()
            else:
                out[key] = w.text().strip()
        return out

    def _save_ns(self, ns: str):
        from memory.config_manager import save_plugin_config
        save_plugin_config(ns, self._gather(ns))

    def _save_all(self):
        bad_url_markers = (
            "/file/d/",
            "docs.google.com/document",
            "docs.google.com/spreadsheets",
            "docs.google.com/presentation",
        )
        for sec in self._sections:
            ns = sec.get("namespace") or sec.get("plugin")
            if ns:
                vals = self._gather(ns)
                self._save_ns(ns)
                lbl = self._status_labels.get(ns)
                if lbl:
                    drive_url = str(vals.get("drive_folder_url") or vals.get("default_drive_url") or "").strip().lower()
                    if drive_url and any(m in drive_url for m in bad_url_markers):
                        lbl.setText("Tersimpan, namun link Drive terdeteksi sebagai FILE tunggal — gunakan link FOLDER (/drive/folders/...)")
                        lbl.setStyleSheet(f"color: {C.AMB}; background: transparent;")
                    else:
                        lbl.setText("Tersimpan ✓")
                        lbl.setStyleSheet(f"color: {C.PRI}; background: transparent;")

    def _run_action(self, ns: str):
        sec = next((s for s in self._sections
                    if (s.get("namespace") or s.get("plugin")) == ns), None)
        if not sec:
            return
        run_fn = (sec.get("action") or {}).get("run")
        if not callable(run_fn):
            return
        self._save_ns(ns)                 # persist what the user typed before testing
        values = self._gather(ns)
        lbl = self._status_labels.get(ns)
        if lbl:
            lbl.setText("Menguji…")
            lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")

        def worker():
            try:
                res = run_fn(values)
                if isinstance(res, tuple) and len(res) == 2:
                    ok, msg = bool(res[0]), str(res[1])
                else:
                    ok, msg = bool(res), str(res)
            except Exception as e:
                ok, msg = False, str(e)
            self._test_done.emit(ns, ok, msg)

        threading.Thread(target=worker, daemon=True).start()

    def _on_test_done(self, ns: str, ok: bool, msg: str):
        lbl = self._status_labels.get(ns)
        if not lbl:
            return
        lbl.setText(msg)
        color = C.PRI if ok else "#ff6b6b"
        lbl.setStyleSheet(f"color: {color}; background: transparent;")


class RemoteKeyOverlay(QWidget):
    """Floating overlay — QR code for instant phone pairing + manual key fallback."""

    closed = pyqtSignal()

    _OW, _OH = 400, 465

    def __init__(self, url: str, key: str, auto_login_url: str = "",
                 manual_url: str = "", expiry_secs: int = 600, parent=None,
                 bind_error: str = ""):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            RemoteKeyOverlay {{
                background: rgba(0, 4, 12, 0.95);
                border: 1px solid {C.BORDER_B};
                border-radius: 14px;
            }}
        """)
        self._expiry          = time.time() + expiry_secs
        self._on_new_key      = None
        self._auto_login_url  = auto_login_url
        self._manual_url      = manual_url or url

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 16, 24, 16)
        lay.setSpacing(5)

        def _lbl(txt, fs=9, bold=False, color=C.PRI,
                 align=Qt.AlignmentFlag.AlignCenter):
            w = QLabel(txt)
            w.setAlignment(align)
            w.setFont(hud_font(fs,
                            QFont.Weight.Bold if bold else QFont.Weight.Normal))
            w.setStyleSheet(f"color: {color}; background: transparent;")
            w.setWordWrap(True)
            return w

        lay.addWidget(_lbl("◈  AKSES JARAK JAUH", 12, True))
        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 1px 0;")
        lay.addWidget(sep)

        # ── QR code ───────────────────────────────────────────────────────────
        self._qr_label = QLabel()
        self._qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_label.setFixedSize(176, 176)
        self._qr_label.setStyleSheet(
            "background: white; border-radius: 6px; padding: 4px;"
        )
        qr_row = QHBoxLayout()
        qr_row.addStretch()
        qr_row.addWidget(self._qr_label)
        qr_row.addStretch()
        lay.addLayout(qr_row)

        self._update_qr(auto_login_url)

        lay.addWidget(_lbl("Pindai dengan kamera ponsel untuk langsung terhubung", 8, color=C.TEXT_DIM))

        # THE ONE FAILURE THAT LOOKS LIKE THE SERVER BEING OFF.
        #
        # Windows writes a BLOCK rule for an executable when its "Allow access?"
        # prompt is dismissed, and a block overrides every allow rule there is —
        # including the port rule this app carefully creates. The phone then
        # reports "refused to connect" while the server is running perfectly.
        #
        # It is invisible from the HUD, which is where the person scanning the
        # QR code is looking, and it is per-EXECUTABLE: the shortcut runs
        # pythonw.exe while an editor runs python.exe, so it can block one launch
        # method and not the other on the same machine. That difference is
        # unguessable without being told, so it is said here.
        # Whatever is stopping this from working, say it HERE — beside the QR
        # code, where the person about to scan it is looking. A dashboard that
        # cannot be reached and does not explain why is the single most
        # frustrating failure this app has.
        if bind_error:
            lay.addWidget(_lbl("⚠  " + bind_error, 8, color="#f4b942"))

        try:
            from dashboard.server import blocking_firewall_rules
            _blocked = blocking_firewall_rules()
        except Exception:
            _blocked = []
        if _blocked:
            warn = _lbl(
                "⚠  Windows memblokir koneksi masuk ke salinan Python ini, "
                "sehingga ponsel Anda tidak dapat membuka halaman ini. Mulai ulang Latoel Nexus "
                "dan terima prompt Windows, atau hapus aturan bernama "
                + ", ".join(sorted({n for n, _ in _blocked}))
                + " di Windows Defender Firewall → Inbound Rules.",
                8, color="#f4b942")
            lay.addWidget(warn)

        sep2 = QFrame(); sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet(f"color: {C.BORDER}; margin: 1px 0;")
        lay.addWidget(sep2)

        lay.addWidget(_lbl("Atau masukkan manual:", 7, color=C.TEXT_DIM,
                           align=Qt.AlignmentFlag.AlignLeft))

        self._url_lbl = QLabel(self._manual_url)
        self._url_lbl.setFont(hud_font(8))
        self._url_lbl.setStyleSheet(f"color: {C.PRI_DIM}; background: transparent;")
        self._url_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._url_lbl.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self._url_lbl)

        self._key_lbl = QLabel(key)
        self._key_lbl.setFont(hud_font(28, QFont.Weight.Bold))
        self._key_lbl.setStyleSheet(f"""
            color: {C.ACC};
            background: {C.PANEL2};
            border: 1px solid {C.BORDER_B};
            border-radius: 8px;
            padding: 6px 4px;
            letter-spacing: 10px;
        """)
        self._key_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._key_lbl)

        self._timer_lbl = QLabel()
        self._timer_lbl.setFont(hud_font(8))
        self._timer_lbl.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent;")
        self._timer_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._timer_lbl)

        btn_row = QHBoxLayout(); btn_row.setSpacing(8)
        new_btn = QPushButton("KUNCI BARU")
        new_btn.setFixedHeight(32)
        new_btn.setFont(hud_font(8, QFont.Weight.Bold))
        new_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PANEL}; color: {C.PRI};
                border: 1px solid {C.PRI_DIM}; border-radius: 5px;
            }}
            QPushButton:hover {{ background: {C.PRI_GHO}; border: 1px solid {C.PRI}; }}
        """)
        new_btn.clicked.connect(self._refresh_key)
        btn_row.addWidget(new_btn)

        close_btn = QPushButton("TUTUP")
        close_btn.setFixedHeight(32)
        close_btn.setFont(hud_font(8, QFont.Weight.Bold))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 5px;
            }}
            QPushButton:hover {{ color: {C.TEXT}; border: 1px solid {C.BORDER_B}; }}
        """)
        close_btn.clicked.connect(self._do_close)
        btn_row.addWidget(close_btn)
        lay.addLayout(btn_row)

        self._ctimer = QTimer(self)
        self._ctimer.timeout.connect(self._tick)
        self._ctimer.start(1000)
        self._tick()

    def set_new_key_callback(self, fn) -> None:
        self._on_new_key = fn

    def _update_qr(self, url: str) -> None:
        if not url:
            self._qr_label.setText("—")
            return
        try:
            import qrcode as _qrmod
            from io import BytesIO
            qr = _qrmod.QRCode(
                box_size=5, border=2,
                error_correction=_qrmod.constants.ERROR_CORRECT_M,
            )
            qr.add_data(url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            buf = BytesIO()
            img.save(buf, format="PNG")
            px = QPixmap()
            px.loadFromData(buf.getvalue())
            self._qr_label.setPixmap(
                px.scaled(170, 170,
                          Qt.AspectRatioMode.KeepAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)
            )
        except ImportError:
            self._qr_label.setText("pip install\nqrcode[pil]")
            self._qr_label.setFont(hud_font(8))
            self._qr_label.setStyleSheet(
                "color: #888; background: white; border-radius: 6px; padding: 4px;"
            )
        except Exception:
            self._qr_label.setText(url[:28])
            self._qr_label.setFont(hud_font(7))
            self._qr_label.setStyleSheet(
                f"color: {C.PRI}; background: white; border-radius: 6px; padding: 4px;"
            )

    def _tick(self):
        remaining = max(0, int(self._expiry - time.time()))
        m, s = divmod(remaining, 60)
        self._timer_lbl.setText(f"Kunci kedaluwarsa dalam  {m:02d}:{s:02d}")
        if remaining == 0:
            self._do_close()

    def mark_connected(self) -> None:
        """Call from any thread when a phone successfully connects."""
        self._ctimer.stop()
        self._key_lbl.setText("TERHUBUNG")
        self._key_lbl.setStyleSheet(f"""
            color: {C.GREEN};
            background: rgba(34,197,94,0.08);
            border: 2px solid rgba(34,197,94,0.4);
            border-radius: 8px;
            padding: 6px 4px;
            letter-spacing: 4px;
        """)
        self._qr_label.setText("✓")
        self._qr_label.setFont(hud_font(54, QFont.Weight.Bold))
        self._qr_label.setStyleSheet(
            "color: #00ff88; background: #001a0d; border-radius: 6px;"
        )
        self._timer_lbl.setText("Ponsel terhubung — Latoel Nexus siap")
        self._timer_lbl.setStyleSheet(f"color: {C.GREEN}; background: transparent;")

    def _refresh_key(self):
        if self._on_new_key:
            result = self._on_new_key()
            if result:
                url    = result[0]
                key    = result[1]
                auto   = result[2] if len(result) >= 3 else ""
                manual = result[3] if len(result) >= 4 else url
                self._manual_url     = manual or url
                self._url_lbl.setText(self._manual_url)
                self._key_lbl.setText(key)
                self._auto_login_url = auto
                self._update_qr(auto or url)
                self._expiry = time.time() + 600
                self._key_lbl.setStyleSheet(f"""
                    color: {C.ACC};
                    background: {C.PANEL2};
                    border: 1px solid {C.BORDER_B};
                    border-radius: 8px;
                    padding: 6px 4px;
                    letter-spacing: 10px;
                """)
                self._timer_lbl.setStyleSheet(
                    f"color: {C.TEXT_MED}; background: transparent;"
                )
                self._ctimer.start(1000)
                self._tick()

    def _do_close(self):
        self._ctimer.stop()
        self.hide()
        self.closed.emit()


class AboutOverlay(_HudOverlay):
    """Tentang aplikasi: identitas, atribusi lisensi, dan batasan pemakaian."""

    _OW = 520
    _VERSION = "1.0"
    _UPSTREAM = "https://github.com/FatihMakes/Mark-LVIII"
    _LICENSE_URL = "https://creativecommons.org/licenses/by-nc/4.0/"
    _GITHUB = "https://github.com/latoel"
    _TIKTOK = "https://www.tiktok.com/@latoeldiningrat"
    _DONATE_BANK = "BRI"
    _DONATE_ACC = "0073 0101 8664 538"
    _DONATE_ACC_RAW = "007301018664538"
    _DONATE_NAME = "Milatul Khoir"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            AboutOverlay {{
                background: rgba(0, 6, 10, 246);
                border: 1px solid {C.BORDER_B};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._OW)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 16, 22, 16)
        lay.setSpacing(6)

        hdr = QLabel("◈  TENTANG APLIKASI")
        hdr.setFont(hud_font(11, QFont.Weight.Bold))
        hdr.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        lay.addWidget(hdr)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 2px 0;")
        lay.addWidget(sep)

        name = QLabel("LATOEL NEXUS")
        name.setFont(hud_font(15, QFont.Weight.Bold))
        name.setStyleSheet(f"color: {C.TEXT}; background: transparent;")
        lay.addWidget(name)

        tag = QLabel(f"Asisten AI pribadi untuk Windows — Bahasa Indonesia  ·  Versi {self._VERSION}")
        tag.setWordWrap(True)
        tag.setFont(hud_font(9))
        tag.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent;")
        lay.addWidget(tag)

        box = QFrame()
        box.setStyleSheet(
            f"QFrame {{ background: rgba(0, 20, 30, 170); border: 1px solid {C.BORDER}; "
            f"border-radius: 6px; }}"
        )
        bl = QVBoxLayout(box)
        bl.setContentsMargins(12, 10, 12, 10)
        bl.setSpacing(4)

        credit = QLabel(
            "Dikembangkan & dimodifikasi oleh <b>Latoel Diningrat (2027)</b> — "
            "antarmuka Bahasa Indonesia, avatar hologram, suara Gemini Live, & plugin lokal."
        )
        credit.setWordWrap(True)
        credit.setTextFormat(Qt.TextFormat.RichText)
        credit.setFont(hud_font(9))
        credit.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        bl.addWidget(credit)

        link_css = f"color:{C.PRI}; text-decoration:none;"
        dim_link_css = f"color:{C.TEXT_MED}; text-decoration:none;"
        links = QLabel(
            f"<b style='color:{C.TEXT_MED};'>Pengembang</b><br>"
            f"<span style='color:{C.TEXT_DIM};'>GitHub:</span> "
            f"<a href='{self._GITHUB}' style='{link_css}'>{self._GITHUB}</a><br>"
            f"<span style='color:{C.TEXT_DIM};'>TikTok:</span> "
            f"<a href='{self._TIKTOK}' style='{link_css}'>{self._TIKTOK}</a><br><br>"
            f"<b style='color:{C.TEXT_MED};'>Sumber asli &amp; lisensi</b><br>"
            f"Berdasarkan <b>Mark-LVIII (MARK 58)</b> oleh <b>FatihMakes</b> — CC BY-NC 4.0<br>"
            f"<span style='color:{C.TEXT_DIM};'>Sumber asli:</span> "
            f"<a href='{self._UPSTREAM}' style='{dim_link_css}'>{self._UPSTREAM}</a><br>"
            f"<span style='color:{C.TEXT_DIM};'>Lisensi:</span> "
            f"<a href='{self._LICENSE_URL}' style='{dim_link_css}'>{self._LICENSE_URL}</a>"
        )
        links.setTextFormat(Qt.TextFormat.RichText)
        links.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        links.setOpenExternalLinks(True)
        links.setWordWrap(True)
        links.setFont(hud_font(8))
        links.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
        bl.addWidget(links)

        terms = QLabel(
            "Hanya untuk penggunaan pribadi / non-komersial. Penggunaan komersial "
            "membutuhkan izin tertulis dari pemilik hak cipta. Lisensi lengkap: "
            "berkas LICENSE di folder aplikasi.<br>"
            "<b>Privasi lokal:</b> API key terenkripsi (Windows DPAPI), tanpa server "
            "pengembang, dan data tetap di perangkat Anda."
        )
        terms.setWordWrap(True)
        terms.setTextFormat(Qt.TextFormat.RichText)
        terms.setFont(hud_font(8))
        terms.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
        bl.addWidget(terms)
        lay.addWidget(box)

        # Panel dukungan sukarela (tampil saat tombol SAWERAN diklik)
        self._support_box = QFrame()
        self._support_box.setStyleSheet(
            f"QFrame {{ background: rgba(0, 26, 36, 200); border: 1px solid {C.BORDER_B}; "
            f"border-radius: 6px; }}"
        )
        sl = QVBoxLayout(self._support_box)
        sl.setContentsMargins(12, 10, 12, 10)
        sl.setSpacing(6)

        support_txt = QLabel(
            "Latoel Nexus gratis (non-komersial) dan semua fiturnya terbuka. "
            "Suka proyek ini? Traktir kopi secara sukarela di :<br>"
            f"<b style='color:{C.PRI};'>{self._DONATE_BANK} {self._DONATE_ACC}</b><br>"
            f"a.n. <b>{self._DONATE_NAME}</b>.<br>"
            "Terima kasih dukungannya!"
        )
        support_txt.setWordWrap(True)
        support_txt.setTextFormat(Qt.TextFormat.RichText)
        support_txt.setFont(hud_font(8))
        support_txt.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        sl.addWidget(support_txt)

        self._copy_btn = QPushButton("SALIN NO. REK")
        self._copy_btn.setFixedHeight(26)
        self._copy_btn.setFont(hud_font(8, QFont.Weight.Bold))
        self._copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._copy_btn.setStyleSheet(f"""
            QPushButton {{ background: rgba(0, 40, 52, 180); color: {C.PRI};
                border: 1px solid {C.BORDER_B}; border-radius: 5px; }}
            QPushButton:hover {{ background: rgba(0, 62, 78, 220); color: {C.TEXT}; }}
        """)
        self._copy_btn.clicked.connect(self._copy_account)
        sl.addWidget(self._copy_btn)

        self._support_box.hide()
        lay.addWidget(self._support_box)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self._donate_btn = QPushButton("☕  SAWERAN")
        self._donate_btn.setFixedHeight(30)
        self._donate_btn.setFont(hud_font(9, QFont.Weight.Bold))
        self._donate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._donate_btn.setStyleSheet("""
            QPushButton { background: #F59E0B; color: #091824;
                border: 1px solid #FDE68A; border-radius: 6px; font-weight: bold; }
            QPushButton:hover { background: #FBBF24; color: #050E15;
                border-color: #FEF3C7; }
            QPushButton:pressed { background: #D97706; color: #050E15; }
        """)
        self._donate_btn.clicked.connect(self._toggle_support)
        btn_row.addWidget(self._donate_btn)

        close = QPushButton("TUTUP")
        close.setFixedHeight(30)
        close.setFont(hud_font(9))
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        close.clicked.connect(self.hide)
        btn_row.addWidget(close)
        lay.addLayout(btn_row)

    def _toggle_support(self):
        show = not self._support_box.isVisible()
        self._support_box.setVisible(show)
        self._donate_btn.setText("☕  TUTUP SAWERAN" if show else "☕  SAWERAN")
        self.adjustSize()
        p = self.parentWidget()
        if p is not None:
            self.move(
                max(0, (p.width() - self.width()) // 2),
                max(0, (p.height() - self.height()) // 2),
            )

    def _copy_account(self):
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(self._DONATE_ACC_RAW)
        self._copy_btn.setText("✓  TERSALIN")
        QTimer.singleShot(1800, lambda: self._copy_btn.setText("SALIN NO. REK"))



class HelpOverlay(_HudOverlay):
    """Interactive user guide overlay with 5 tabs spoken aloud by Latoel."""

    speak_requested = pyqtSignal(str)
    stop_requested = pyqtSignal()
    _OW = 620

    INTRO_SCRIPT = (
        "Halo, selamat datang! Saya Latoel, asisten AI pribadi Anda di komputer ini. "
        "Kunci API sudah tersimpan dan saya siap membantu. "
        "Cukup bicara langsung saat status bertuliskan Mendengarkan, "
        "atau ketik lewat kolom input di bawah. "
        "Tekan F4 untuk bisu mikrofon, F11 untuk layar penuh, "
        "dan ESC untuk menghentikan suara saya atau menutup jendela. "
        "Di halaman Petunjuk ini Anda bisa memilih tab untuk mengenal "
        "perintah suara, daftar keahlian, WhatsApp, kelola file dan riset, serta keamanan."
    )

    TABS = [
        (
            "MULAI",
            (
                "<b>Setup Pertama Kali</b><br>"
                "• Saat dibuka tanpa API key, Latoel Nexus langsung membuka jendela "
                "<b>MESIN &amp; PENYEDIA AI</b>.<br>"
                "• Pilih <b>GEMINI LIVE</b>, tempel API key Gemini Anda, lalu klik "
                "<b>SIMPAN &amp; TERAPKAN</b>.<br>"
                "• Tunggu status di bilah atas berubah dari <b>MEMULAI</b> menjadi "
                "<b>MENDENGARKAN</b>.<br>"
                "• <i>(Opsional)</i> Pilih <b>RAKITAN SENDIRI</b> untuk model lokal/offline.<br><br>"
                "<b>Pintasan Keyboard</b><br>"
                "• <b>F4</b> — Bisu / aktifkan mikrofon<br>"
                "• <b>F11</b> — Mode layar penuh<br>"
                "• <b>ESC</b> — Hentikan suara Latoel atau tutup jendela aktif<br><br>"
                "<b>Menu Dock Bawah</b><br>"
                "• <b>ATUR</b> — Mesin &amp; AI, Audio, WhatsApp &amp; QR, Pengaturan Plugin, PIN, Autostart.<br>"
                "• <b>TAMPILAN</b> — Tema warna &amp; inti visual (<b>LATOEL</b>, Logo, Giro, Kristal, Wajah).<br>"
                "• <b>KEAHLIAN</b> — Peta keahlian di sekitar avatar.<br>"
                "• <b>PLUGIN</b> — Aktifkan/nonaktifkan atau kelola plugin lokal.<br>"
                "• <b>MEMORI</b> — Lihat atau hapus memori yang diingat asisten.<br>"
                "• <b>LAYAR</b> — Layar penuh (F11).<br>"
                "• <b>TENTANG</b> — Versi, kredit pengembang (Latoel Diningrat), &amp; privasi lokal.<br>"
                "• <b>PETUNJUK</b> — Membuka panduan ini dan membacakannya dengan suara Latoel."
            ),
            (
                "Untuk pertama kali, masukkan API key Gemini di menu Mesin dan Penyedia AI, "
                "lalu klik Simpan dan Terapkan. Setelah status berubah menjadi Mendengarkan, "
                "saya siap dipakai. Semua menu utama ada di dock bawah."
            ),
        ),
        (
            "SUARA",
            (
                "<b>Perintah Suara</b><br>"
                "Bicara langsung dalam Bahasa Indonesia saat status di atas bertuliskan "
                "<b>MENDENGARKAN</b>.<br><br>"
                "<b>Perintah Teks</b><br>"
                "Gunakan kolom input di bawah atau buka tab <b>CHAT</b> di sisi kanan, "
                "ketik perintah, lalu tekan <b>KIRIM</b>.<br><br>"
                "<b>Contoh Perintah Sehari-hari</b><br>"
                "• <b>Musik &amp; lagu:</b> \"Putar lagu ...\", \"Mainkan musik santai\".<br>"
                "• <b>Keahlian &amp; menu:</b> \"Tampilkan keahlian\", \"Buka peta keahlian\", "
                "\"Buka tampilan\", \"Buka memori\".<br>"
                "• <b>Komputer &amp; aplikasi:</b> \"Buka Chrome\", \"Tutup Spotify\", "
                "\"Kecilkan volume\", \"Ambil screenshot\".<br>"
                "• <b>File &amp; dokumen:</b> \"Cari file yang berisi kata 'undangan' di folder Documents\", "
                "\"Buatkan laporan Word dari ringkasan ini\".<br>"
                "• <b>Web &amp; riset:</b> \"Cari berita terbaru tentang ...\", "
                "\"Ringkas video YouTube ini\".<br>"
                "• <b>WhatsApp:</b> \"Cek chat WhatsApp terbaru\", \"Cari kontak Budi di WhatsApp\", "
                "\"Kirim pesan ke Budi: saya sudah sampai\".<br>"
                "• <b>Pengingat &amp; memori:</b> \"Ingatkan saya besok jam 8 pagi untuk rapat\", "
                "\"Ingat format laporan favorit saya ringkas\"."
            ),
            (
                "Anda bisa bicara dengan kalimat alami Bahasa Indonesia, misalnya putar lagu "
                "favorit, tampilkan keahlian, buka Chrome, ringkas video YouTube, cari dokumen, "
                "atau ingatkan jadwal besok. Kalau sedang di tempat ramai, ketik saja di kolom "
                "bawah atau buka tab Chat."
            ),
        ),
        (
            "KEAHLIAN",
            (
                "<b>Cara Membuka &amp; Pindah Halaman Peta Keahlian</b><br>"
                "• Klik tombol <b>KEAHLIAN</b> di dock bawah, <b>atau</b> ucapkan: "
                "\"Tampilkan keahlian\", \"Halaman 2\", \"Berikutnya\", \"Sebelumnya\", "
                "atau sebut nama kategori (<i>plugin / harian / dev &amp; file / kustom</i>).<br><br>"
                "<b>Halaman 1 — PLUGIN (9 simpul di peta)</b><br>"
                "Ringkas YouTube · Buat Laporan Word · Penelitian (<i>deep_research</i>) · "
                "Cek Dokumen · Google Drive · Buat Excel · Cari Isi File · Scan Dokumen · WhatsApp.<br>"
                "<i>(Pengontrol suara <b>peta_keahlian</b> berjalan di balik layar dan tidak ditampilkan sebagai simpul.)</i><br><br>"
                "<b>Halaman 2 — HARIAN (8 simpul)</b><br>"
                "Kamera &amp; Layar · Putar YouTube · Putar Musik · Cari di Internet · "
                "Cek Cuaca · Pengingat · Kegiatan Otomatis · Atur Komputer.<br><br>"
                "<b>Halaman 3 — DEV &amp; FILE (7 simpul)</b><br>"
                "Rapikan File · Baca Lampiran · Buka Situs Web · Atur Jendela · "
                "Bantu Buat Kode · Buat Aplikasi · Kondisi Komputer.<br><br>"
                "<b>Halaman 4 — KUSTOM (opsional)</b><br>"
                "Muncul otomatis bila Anda menambahkan pintasan sendiri lewat tombol <b>+ TAMBAH</b>.<br><br>"
                "<b>Mengatur Keahlian</b><br>"
                "Buka <b>PLUGIN</b> di dock bawah untuk menyalakan/mematikan plugin, atau "
                "<b>ATUR → Pengaturan Plugin</b> untuk folder simpan dan tautan Drive."
            ),
            (
                "Peta Keahlian terdiri dari tiga halaman utama, ditambah halaman Kustom jika Anda "
                "menambahkan pintasan sendiri. Halaman satu Plugin berisi sembilan keahlian: "
                "Ringkas YouTube, Buat Laporan Word, Penelitian, Cek Dokumen, Google Drive, "
                "Buat Excel, Cari Isi File, Scan Dokumen, dan WhatsApp. "
                "Halaman dua Harian berisi delapan keahlian: Kamera dan Layar, Putar YouTube, "
                "Putar Musik, Cari di Internet, Cek Cuaca, Pengingat, Kegiatan Otomatis, dan Atur Komputer. "
                "Halaman tiga Dev dan File berisi tujuh keahlian: Rapikan File, Baca Lampiran, "
                "Buka Situs Web, Atur Jendela, Bantu Buat Kode, Buat Aplikasi, dan Kondisi Komputer."
            ),
        ),
        (
            "WHATSAPP",
            (
                "<b>Menghubungkan WhatsApp</b><br>"
                "1. Klik <b>ATUR</b> di dock bawah, lalu pilih <b>WhatsApp &amp; QR</b>.<br>"
                "2. Jalankan <i>whatsapp-bridge</i> (atau ucapkan \"Jalankan bridge WhatsApp\").<br>"
                "3. Jika status menunjukkan <b>PERLU SCAN QR</b>, klik tampilkan QR "
                "(atau ucapkan \"Tampilkan QR WhatsApp\").<br>"
                "4. Di ponsel: buka <b>WhatsApp → Perangkat tertaut → Tautkan perangkat</b>, "
                "lalu pindai kode QR di layar.<br>"
                "5. Setelah tersambung, sembunyikan jendela QR — <i>bridge</i> tetap berjalan "
                "di latar belakang."
            ),
            (
                "Buka menu Atur, lalu pilih WhatsApp dan QR. Jalankan bridge, tampilkan kode QR, "
                "lalu pindai dari Perangkat Tertaut di WhatsApp ponsel Anda. Setelah tersambung, "
                "Anda bisa membaca dan mengirim pesan lewat suara."
            ),
        ),
        (
            "RISET & FILE",
            (
                "Tab ini mengatur <b>kelola file &amp; penyimpanan laporan riset</b> "
                "(termasuk folder lokal dan Google Drive). Jika laporan riset "
                "(<b>Deep Research</b>) tidak bisa menyimpan file <b>.docx</b> atau "
                "gagal terunggah, periksa menu <b>ATUR → Pengaturan Plugin</b>:<br><br>"
                "<b>Deep Research Engine (Word Output)</b><br>"
                "• <b>Folder Penyimpanan Laporan Riset (.docx):</b> Pastikan mengarah ke folder "
                "yang ada dan bisa ditulis (contoh: C:\\Users\\&lt;nama-user&gt;\\Documents\\LatoelNexus). "
                "Gunakan tombol <b>PILIH</b> agar path selalu valid.<br>"
                "• <b>Konfirmasi &amp; Pilih Folder di Sebelah Chat Dulu:</b> Biarkan <b>OFF</b> "
                "untuk langsung menyimpan ke folder default, atau <b>ON</b> jika ingin memilih folder "
                "tiap selesai riset.<br>"
                "• <b>Otomatis Unggah Laporan (.docx) ke Google Drive:</b> Aktifkan hanya jika URL "
                "Google Apps Script sudah aktif. Untuk simpan lokal saja, biarkan <b>OFF</b>.<br>"
                "• <b>Link Folder Google Drive Khusus Riset:</b> Boleh dikosongkan "
                "(otomatis ikut Drive Link Manager).<br>"
                "• <b>Model Gemini Teks Utama / Cadangan Laporan:</b> Default <b>gemini-2.5-flash</b>.<br><br>"
                "<b>Kelola File Google Drive (Link &amp; Batch Organizer)</b><br>"
                "• <b>Google Apps Script Web App URL (/exec):</b> Pastikan tautan lengkap dan "
                "berakhiran <b>/exec</b> (bukan /dev atau tautan edit).<br>"
                "• <b>Link Folder Google Drive Default (Opsional):</b> Isi jika semua unggahan "
                "dan pengelolaan file Drive ingin masuk ke satu folder khusus.<br><br>"
                "<b>Wajib klik ▸ SIMPAN</b> setelah mengubah pengaturan agar berlaku."
            ),
            (
                "Di bagian kelola file dan riset, Anda bisa mengatur lokasi penyimpanan laporan "
                "lokal maupun Google Drive. Kalau hasil riset tidak bisa tersimpan, buka "
                "Pengaturan Plugin, pastikan Folder Penyimpanan Laporan Riset mengarah ke folder "
                "yang ada lewat tombol Pilih, lalu tekan Simpan. Jika ingin otomatis naik ke "
                "Google Drive, pastikan URL Google Apps Script berakhiran garis miring exec "
                "sudah terpasang."
            ),
        ),
        (
            "KEAMANAN",
            (
                "<b>Konfirmasi Layar (Confirmation Gate)</b><br>"
                "Sebelum menjalankan tindakan sensitif, Latoel akan menampilkan banner "
                "<b>KONFIRMASI / BATAL</b> di layar dan <b>tidak akan mengeksekusi</b> "
                "sebelum Anda menyetujuinya:<br><br>"
                "• Menulis, mengubah, mengoptimasi, atau menjalankan kode "
                "(<i>code_helper</i> &amp; <i>dev_agent</i>).<br>"
                "• Mengirim pesan atau file (WhatsApp, Telegram, dll.) — selalu menampilkan "
                "penerima dan isi pesan lengkap.<br>"
                "• Aksi komputer berisiko (menutup aplikasi, menghapus isi kolom aktif, "
                "tombol Delete, shortcut Alt+F4 / Shift+Delete, dll.).<br><br>"
                "Fokus default berada di tombol <b>BATAL</b> agar aman jika tidak sengaja "
                "menekan Enter."
            ),
            (
                "Setiap tindakan penting seperti mengubah kode, menjalankan skrip, mengirim pesan, "
                "atau menutup aplikasi akan selalu saya tampilkan dulu di kotak Konfirmasi lengkap "
                "di layar. Tidak ada yang dijalankan sebelum Anda menekan tombol Konfirmasi."
            ),
        ),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            HelpOverlay {{
                background: rgba(0, 8, 13, 248);
                border: 1px solid {C.BORDER_B};
                border-radius: 6px;
            }}
        """)
        self.setFixedWidth(self._OW)
        self._active_idx = 0
        self._tab_btns: list[QPushButton] = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(10)

        hdr = QLabel("◈  PETUNJUK PENGGUNAAN LATOEL NEXUS")
        hdr.setFont(hud_font(12, QFont.Weight.Bold))
        hdr.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        lay.addWidget(hdr)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER}; margin: 0;")
        lay.addWidget(sep)

        tab_row = QHBoxLayout()
        tab_row.setSpacing(6)
        for i, (label, _html, _script) in enumerate(self.TABS):
            btn = QPushButton(label)
            btn.setFixedHeight(28)
            btn.setFont(hud_font(8, QFont.Weight.Bold))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, idx=i: self._select_tab(idx))
            tab_row.addWidget(btn)
            self._tab_btns.append(btn)
        lay.addLayout(tab_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumHeight(120)
        scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        scroll.setStyleSheet(
            f"QScrollArea {{ background: rgba(0, 20, 30, 165); "
            f"border: 1px solid {C.BORDER}; border-radius: 6px; }}" + scroll_css()
        )
        content_wrap = QWidget()
        content_wrap.setStyleSheet("background: transparent;")
        cw_lay = QVBoxLayout(content_wrap)
        cw_lay.setContentsMargins(12, 10, 12, 10)
        cw_lay.setSpacing(0)
        self._content = QLabel()
        self._content.setWordWrap(True)
        self._content.setTextFormat(Qt.TextFormat.RichText)
        self._content.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._content.setFont(hud_font(9))
        self._content.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent;")
        cw_lay.addWidget(self._content)
        cw_lay.addStretch(1)
        scroll.setWidget(content_wrap)
        lay.addWidget(scroll, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        speak_btn = QPushButton("▸  BACAKAN TOPIK INI")
        speak_btn.setFixedHeight(32)
        speak_btn.setFont(hud_font(9, QFont.Weight.Bold))
        speak_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        speak_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.PRI};
                border: 1px solid {C.PRI}; border-radius: 6px; padding: 0 12px; }}
            QPushButton:hover {{ background: rgba(34, 211, 238, 35); }}
        """)
        speak_btn.clicked.connect(self._on_speak_clicked)
        btn_row.addWidget(speak_btn)

        stop_btn = QPushButton("HENTIKAN SUARA")
        stop_btn.setFixedHeight(32)
        stop_btn.setFont(hud_font(9))
        stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        stop_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px; padding: 0 10px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        stop_btn.clicked.connect(self.stop_requested.emit)
        btn_row.addWidget(stop_btn)

        close_btn = QPushButton("TUTUP")
        close_btn.setFixedHeight(32)
        close_btn.setFont(hud_font(9))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 6px; padding: 0 12px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
        """)
        close_btn.clicked.connect(self.hide)
        btn_row.addWidget(close_btn)
        lay.addLayout(btn_row)

        self._select_tab(0)

    def _select_tab(self, idx: int) -> None:
        self._active_idx = max(0, min(len(self.TABS) - 1, idx))
        for i, btn in enumerate(self._tab_btns):
            active = (i == self._active_idx)
            if active:
                btn.setStyleSheet(f"""
                    QPushButton {{ background: rgba(34, 211, 238, 40); color: {C.PRI};
                        border: 1px solid {C.PRI}; border-radius: 5px; }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{ background: transparent; color: {C.TEXT_DIM};
                        border: 1px solid {C.BORDER}; border-radius: 5px; }}
                    QPushButton:hover {{ color: {C.TEXT}; border-color: {C.BORDER_B}; }}
                """)
        self._content.setText(self.TABS[self._active_idx][1])

    def _on_speak_clicked(self) -> None:
        script = self.TABS[self._active_idx][2]
        self.speak_requested.emit(script)


# ── Mark 58: every pop-up wears the HUD frame (gui/widgets.FrameDecor) ───────
from gui.widgets import FrameDecor as _FrameDecor  # noqa: E402


def _framed(cls):
    """Give every new instance of `cls` the HUD frame, after its own setup."""
    original = cls.__init__

    def __init__(self, *args, **kwargs):
        original(self, *args, **kwargs)
        try:
            _FrameDecor(self)
        except Exception as e:                         # cosmetic: never fatal
            print(f"[HUD] frame not added to {cls.__name__}: {e}")
    __init__.__wrapped__ = original
    cls.__init__ = __init__
    return cls


for _cls in (SetupOverlay, CustomizeOverlay, PluginManagerOverlay, ConfirmBanner,
             AudioDeviceOverlay, MemoryOverlay, PluginSettingsOverlay, RemoteKeyOverlay,
             AboutOverlay, HelpOverlay):
    _framed(_cls)