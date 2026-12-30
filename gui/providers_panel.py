"""gui/providers_panel.py — ENGINE & PROVIDERS — the panel that chooses what holds the conversation.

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
    QEvent, QEasingCurve, QLineF, QMimeData, QObject, QParallelAnimationGroup, QPointF,
    QPoint, QPropertyAnimation, QRect, QRectF, QSize, QSizeF, Qt, QTimer,
    QUrl, pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush, QColor, QConicalGradient, QDragEnterEvent, QDropEvent, QFont,
    QFontDatabase, QKeySequence, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient, QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QGraphicsScene, QGraphicsView, QGraphicsPixmapItem,
    QStackedWidget, QTextEdit, QVBoxLayout, QWidget, QProgressBar, QSlider,
)

from gui.theme import (
    C,
)
from gui.overlays import (
    _HudOverlay,
    _ScrollSafeCombo,
)

from gui.style import hud_font


class ProvidersOverlay(_HudOverlay):
    """Choose what runs the assistant: Gemini Live, or your own stack.

    WHAT THE FIRST VERSION GOT WRONG, AND WHY IT IS WORTH WRITING DOWN
        It listed the PROVIDERS, and a provider here covers thirteen services at
        once because they all speak the same protocol. That is the right shape
        for the code — it is why `llm_openai.py` is one file instead of thirteen
        — and it is the wrong shape for a person.

        Watched in use: somebody who wanted to run a model on their own machine
        opened the dropdown, saw a single entry reading "OpenAI-compatible", and
        concluded the feature was not there. They were right to. Nobody looking
        for Ollama searches for the name of a protocol, and "OpenAI" is the last
        word you expect to find under "run it locally".

        So the panel now lists what people are actually looking for — Ollama, LM
        Studio, Groq, DeepSeek — from each provider's own `catalog`. One file
        behind the scenes, thirteen recognisable names in front of them.

    THE OTHER TWO CHANGES
        It was 560 pixels of stacked dropdowns with no grouping, which reads as
        a form to be endured rather than three decisions to be made. It is 760
        wide now, and the three parts of a conversation are three numbered boxes
        that say what they do in plain words.

        And every field a provider declares was shown at once — download folders,
        stability weights, thread counts. A setting almost nobody changes costs
        more in the confusion it adds to the five that matter than it saves for
        the one person who wants it, so `advanced` fields sit behind MORE.

    WHAT IT COSTS WHEN NOBODY OPENS IT
        Nothing. The button is built with the rest of the SETUP drawer, but the
        `providers` package is imported inside `__init__` of THIS class — on the
        click. Same lesson as the wake-word check that spent a measured 2.104
        seconds importing `openwakeword` on the Qt thread and made the drawer
        look broken.
    """

    changed = pyqtSignal()          # emitted on APPLY when the engine moved
    # Emitted from a worker thread when something the machine had to be asked
    # for — the installed voices — has arrived. A signal rather than a direct
    # call because the worker must not touch a widget.
    _live_ready = pyqtSignal()
    # (provider id, [(value, label), ...]) from a worker that went and asked an
    # endpoint what it offers.
    _models_ready = pyqtSignal(str, list)
    _test_ready = pyqtSignal(str, bool, str, object)
    _list_ready = pyqtSignal(str, str, list, str)
    _OW = 800                       # the window's own minimum is 820

    # Which provider fills each slot, and what the slot is FOR — in the words
    # somebody configuring it would use, not the words the code uses.
    _SLOTS = (
        ("stt", "①", "MENDENGAR", "mengubah ucapan Anda menjadi teks"),
        ("llm", "②", "BERPIKIR",  "memahami, memutuskan, memakai tool Anda"),
        ("tts", "③", "BERBICARA", "membacakan jawaban dengan suara"),
    )

    _POPULAR_KEYS = (
        ("gemini", "Gemini", "Google AI Studio · ada kuota gratis"),
        ("openai_compat@groq", "Groq", "Sangat cepat · ada paket gratis"),
        ("openai_compat@openrouter", "OpenRouter", "1 key untuk banyak model AI"),
        ("openai_compat@deepseek", "DeepSeek", "Hemat & kuat untuk logika/kode"),
        ("openai_compat@openai", "OpenAI", "Seri GPT · butuh API key"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        # Imported HERE, on the click — never at startup. See the class docstring.
        from memory.config_manager import (get_coding_provider, get_pipeline,
                                           get_provider_config,
                                           get_provider_mode, get_sidecar_first,
                                           get_sidecar_provider)
        from providers import registry

        self._registry = registry
        self._get_cfg = get_provider_config
        # What the running engine was built from, before any edit here — see
        # _apply for why this cannot be read at APPLY time.
        self._opened_engine = self._engine_fingerprint()
        # Warm anything a provider can only learn by asking the machine, off
        # this thread. The installed voice list costs a PowerShell subprocess —
        # measured at 1.70 seconds — and the form asks for it on every rebuild,
        # so without this the panel freezes for most of two seconds every time
        # a dropdown is touched. Started here rather than at startup, because
        # nothing in this folder may run before somebody opens it.
        self._live_ready.connect(self._on_live_ready)
        self._models_ready.connect(self._on_models_ready)
        self._test_ready.connect(self._on_test_ready)
        self._list_ready.connect(self._on_list_ready)
        self._model_cache: dict[str, list] = {}
        self._fetching: set = set()
        for _kind in ("tts", "stt", "llm"):
            for _decl in registry.discover(_kind):
                try:
                    _mod = __import__(f"providers.{_decl['_module']}",
                                      fromlist=["prefetch"])
                    _pf = getattr(_mod, "prefetch", None)
                    if _pf:
                        _pf(self._live_ready.emit)
                except Exception:
                    pass
        self._edits: dict[str, dict] = {}       # provider id -> {key: (widget, Field)}
        self._status: dict[str, QLabel] = {}    # provider id -> status line
        self._more: dict[str, bool] = {}        # provider id -> advanced shown
        # Fields deliberately not drawn — the catalog already answered them, or
        # they are behind MORE. Tracked rather than asked of Qt: see _fields_into.
        self._hidden: dict[str, set] = {}

        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("""
            ProvidersOverlay {
                background: rgba(2, 12, 22, 242);
                border: 1.5px solid rgba(16, 232, 184, 185);
                border-radius: 14px;
            }
        """)
        self.setFixedWidth(self._OW)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── Sleek glass header row with bottom divider & × close ────────────
        hdr_wrap = QFrame()
        hdr_wrap.setStyleSheet(
            "QFrame { background: transparent; border: none; "
            "border-bottom: 1px solid rgba(16, 232, 184, 70); }"
        )
        hdr_row = QHBoxLayout(hdr_wrap)
        hdr_row.setContentsMargins(24, 16, 20, 14)
        hdr_row.setSpacing(10)
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("◈  MESIN & PENYEDIA AI")
        title.setFont(hud_font(12, QFont.Weight.Bold))
        title.setStyleSheet("color: #10E8B8; background: transparent; border: none;")
        title_col.addWidget(title)
        sub = QLabel("Atur mesin utama, API Key Gemini, dan model pendukung.")
        sub.setFont(hud_font(7))
        sub.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
        title_col.addWidget(sub)
        hdr_row.addLayout(title_col, 1)

        top_x = QPushButton("×")
        top_x.setFixedSize(28, 28)
        top_x.setFont(hud_font(12, QFont.Weight.Bold))
        top_x.setCursor(Qt.CursorShape.PointingHandCursor)
        top_x.setStyleSheet(
            f"QPushButton {{ background: rgba(255,255,255,10); color: {C.TEXT_MED}; "
            "border: 1px solid rgba(79,107,117,110); border-radius: 14px; }"
            "QPushButton:hover { color: #FF5370; border-color: #FF5370; }"
        )
        top_x.clicked.connect(self.hide)
        hdr_row.addWidget(top_x, 0, Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(hdr_wrap, 0)

        # ── Two-column split body: Left Sidebar + Vertical Divider + Right Detail ──
        split_row = QHBoxLayout()
        split_row.setContentsMargins(0, 0, 0, 0)
        split_row.setSpacing(0)

        # Left sidebar with stacked mode cards
        left_panel = QFrame()
        left_panel.setFixedWidth(258)
        left_panel.setStyleSheet(
            "QFrame { background: rgba(2, 16, 26, 110); border: none; "
            "border-right: 1px solid rgba(16, 232, 184, 58); }"
        )
        left_lay = QVBoxLayout(left_panel)
        left_lay.setContentsMargins(18, 18, 18, 18)
        left_lay.setSpacing(12)

        self._mode = get_provider_mode()
        self._view = self._mode
        self._expanded_key = ""
        self._key_vault_status: dict[str, tuple[str, str]] = {}
        self._gemini_key_edit: Optional[QLineEdit] = None
        self._gemini_key_initial = ""
        self._gemini_key_status: Optional[QLabel] = None
        self._show_api_guide = False
        try:
            from memory.config_manager import get_gemini_key, load_api_keys, update_config
            self._gemini_key_initial = str(get_gemini_key() or "").strip()
            _cfg = load_api_keys() or {}
            if not _cfg.get("api_key_guide_shown") and not self._gemini_key_initial:
                self._show_api_guide = True
                update_config(api_key_guide_shown=True)
        except Exception:
            self._gemini_key_initial = ""

        self._card_gemini = self._mode_card(
            "GEMINI LIVE",
            "Satu koneksi langsung untuk suara, transkrip, dan tool. Tercepat (±0,5 detik).",
            "gemini")
        self._card_local = self._mode_card(
            "RAKITAN SENDIRI",
            "Susun sendiri mesin mendengar, berpikir, dan berbicara. Bisa berjalan lokal/offline.",
            "pipeline")
        left_lay.addWidget(self._card_gemini)
        left_lay.addWidget(self._card_local)

        sep_lbl = QLabel("PENYIMPANAN KEY")
        sep_lbl.setFont(hud_font(6, QFont.Weight.Bold))
        sep_lbl.setStyleSheet(
            f"color: {C.TEXT_DIM}; background: transparent; border: none; "
            "padding: 4px 2px 0 2px;"
        )
        left_lay.addWidget(sep_lbl)

        self._card_keys = self._mode_card(
            "API KEY LAINNYA",
            "Simpan key Groq, OpenRouter, DeepSeek, OpenAI & lainnya di satu tempat.",
            "keys")
        left_lay.addWidget(self._card_keys)
        left_lay.addStretch(1)
        split_row.addWidget(left_panel, 0)

        # Right detail column (scroll area + solid footer bar)
        right_col = QVBoxLayout()
        right_col.setContentsMargins(22, 16, 22, 16)
        right_col.setSpacing(10)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
            "QScrollBar:vertical { background: rgba(0,20,30,110); width: 8px; "
            "margin: 2px 0; border-radius: 4px; }"
            "QScrollBar::handle:vertical { background: rgba(0,229,255,155); "
            "border-radius: 4px; min-height: 28px; }"
            "QScrollBar::handle:vertical:hover { background: #10E8B8; }"
            "QScrollBar::add-line, QScrollBar::sub-line { height: 0; }"
            "QScrollBar::add-page, QScrollBar::sub-page { background: none; }")
        self._scroll.setMinimumHeight(140)
        self._scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_col.addWidget(self._scroll, 1)

        self._body = QWidget()
        self._body.setStyleSheet("background: transparent;")
        self._body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._body_lay = QVBoxLayout(self._body)
        self._body_lay.setContentsMargins(0, 2, 10, 8)
        self._body_lay.setSpacing(10)
        self._scroll.setWidget(self._body)

        # Footer anchored cleanly inside the right column
        footer_bar = QFrame()
        footer_bar.setStyleSheet(
            "QFrame { background: rgba(2, 12, 22, 220); "
            "border: none; border-top: 1px solid rgba(16, 232, 184, 52); }"
        )
        footer_lay = QVBoxLayout(footer_bar)
        footer_lay.setContentsMargins(0, 10, 0, 2)
        footer_lay.setSpacing(9)

        self._footer = QLabel("")
        self._footer.setWordWrap(True)
        self._footer.setFont(hud_font(7))
        self._footer.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")

        self._pipe = {slot: self._normalise(sid, slot)
                      for slot, sid in dict(get_pipeline()).items()}
        self._sidecar = self._normalise(get_sidecar_provider(), "llm")
        self._coding = self._normalise(get_coding_provider(), "llm")
        self._sidecar_first = get_sidecar_first()
        self._rebuild_body()

        footer_lay.addWidget(self._footer)

        row = QHBoxLayout(); row.setSpacing(10)
        apply_btn = QPushButton("▸  SIMPAN  &&  TERAPKAN")
        apply_btn.setFixedHeight(36)
        apply_btn.setFont(hud_font(8, QFont.Weight.Bold))
        apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        apply_btn.setStyleSheet("""
            QPushButton { background: rgba(16, 232, 184, 48); color: #10E8B8;
                border: 1px solid #10E8B8; border-radius: 18px; padding: 0 20px; }
            QPushButton:hover { background: #10E8B8; color: #021218; }
        """)
        apply_btn.clicked.connect(self._apply)
        row.addWidget(apply_btn, 2)

        close = QPushButton("TUTUP")
        close.setFixedHeight(36)
        close.setFont(hud_font(8))
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setStyleSheet(f"""
            QPushButton {{ background: rgba(255,255,255,10); color: {C.TEXT_MED};
                border: 1px solid rgba(79,107,117,140); border-radius: 18px; }}
            QPushButton:hover {{ color: {C.TEXT}; border-color: #00E5FF; }}
        """)
        close.clicked.connect(self.hide)
        row.addWidget(close, 1)
        footer_lay.addLayout(row)
        right_col.addWidget(footer_bar, 0)

        split_row.addLayout(right_col, 1)
        outer.addLayout(split_row, 1)
        self._refresh_cards()

    # ── pieces ───────────────────────────────────────────────────────────────
    def _mode_card(self, title: str, body: str, value: str) -> QPushButton:
        b = QPushButton()
        b.setCheckable(True)
        b.setMinimumHeight(78)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(lambda _=0, v=value: self._set_mode(v))
        b.setProperty("modeValue", value)

        lay = QVBoxLayout(b)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(8)
        dot = QLabel("●")
        dot.setFixedWidth(14)
        dot.setFont(hud_font(9))
        dot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        t_lbl = QLabel(title)
        t_lbl.setFont(hud_font(9, QFont.Weight.Bold))
        t_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        badge = QLabel("AKTIF")
        badge.setFont(hud_font(6, QFont.Weight.Bold))
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedHeight(16)
        badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        top.addWidget(dot)
        top.addWidget(t_lbl, 1)
        top.addWidget(badge)
        lay.addLayout(top)

        b_lbl = QLabel(body)
        b_lbl.setWordWrap(True)
        b_lbl.setFont(hud_font(7))
        b_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(b_lbl, 1)

        b._dot = dot
        b._title_lbl = t_lbl
        b._badge = badge
        b._body_lbl = b_lbl
        b._hovered = False
        b.installEventFilter(self)
        return b

    def eventFilter(self, obj, event):
        cards = (
            getattr(self, "_card_gemini", None),
            getattr(self, "_card_local", None),
            getattr(self, "_card_keys", None),
        )
        if obj in cards:
            if event.type() == QEvent.Type.Enter:
                obj._hovered = True
                self._apply_card_visual(obj)
            elif event.type() == QEvent.Type.Leave:
                obj._hovered = False
                self._apply_card_visual(obj)
        return super().eventFilter(obj, event)

    def _apply_card_visual(self, card: QPushButton) -> None:
        val = card.property("modeValue")
        on = val == getattr(self, "_view", self._mode)
        is_engine = val == self._mode
        hov = bool(getattr(card, "_hovered", False))
        card.setChecked(on)
        if on:
            bg = "rgba(16, 82, 86, 242)" if hov else "rgba(12, 62, 68, 228)"
            bd = "2px solid #10E8B8"
            dot_col = "#5EFFDA" if hov else "#10E8B8"
            title_col = "#10E8B8" if hov else "#FFFFFF"
            body_col = "#FFFFFF" if hov else C.TEXT
            badge_css = (
                "background: rgba(16, 232, 184, 85); color: #021218; "
                "border: 1px solid #10E8B8; border-radius: 8px; padding: 0 7px;"
                if hov else
                "background: rgba(16, 232, 184, 52); color: #10E8B8; "
                "border: 1px solid #10E8B8; border-radius: 8px; padding: 0 7px;"
            )
        else:
            bg = "rgba(10, 50, 66, 218)" if hov else "rgba(4, 18, 28, 165)"
            bd = "1px solid #00E5FF" if hov else "1px solid rgba(79,107,117,110)"
            dot_col = "#00E5FF" if hov else ("#10E8B8" if is_engine else C.TEXT_DIM)
            title_col = "#00E5FF" if hov else C.TEXT_MED
            body_col = "#E8F8F5" if hov else C.TEXT_DIM
            badge_css = (
                "background: rgba(0, 229, 255, 45); color: #FFFFFF; "
                "border: 1px solid #00E5FF; border-radius: 8px; padding: 0 7px;"
                if hov else
                (
                    "background: rgba(16, 232, 184, 28); color: #10E8B8; "
                    "border: 1px solid rgba(16, 232, 184, 120); border-radius: 8px; padding: 0 7px;"
                    if is_engine else
                    f"background: transparent; color: {C.TEXT_DIM}; "
                    "border: 1px solid rgba(79,107,117,90); border-radius: 8px; padding: 0 7px;"
                )
            )
        card.setStyleSheet(f"""
            QPushButton {{
                background: {bg};
                border: {bd};
                border-radius: 12px;
            }}
        """)
        if hasattr(card, "_dot"):
            card._dot.setText("●" if (on or is_engine) else "○")
            card._dot.setStyleSheet(f"color: {dot_col}; background: transparent; border: none;")
            card._title_lbl.setStyleSheet(f"color: {title_col}; background: transparent; border: none;")
            if hasattr(card, "_badge"):
                if val == "keys":
                    card._badge.setText("DIBUKA" if on else "LIHAT")
                else:
                    card._badge.setText("AKTIF" if is_engine else "PILIH")
                card._badge.setStyleSheet(badge_css)
            card._body_lbl.setStyleSheet(f"color: {body_col}; background: transparent; border: none;")

    def _refresh_cards(self) -> None:
        for card in (self._card_gemini, self._card_local, self._card_keys):
            self._apply_card_visual(card)

    def _on_live_ready(self) -> None:
        """A machine-supplied list has arrived — redraw once so it appears."""
        if not self.isHidden():
            self._rebuild_body()

    # ── Asking an endpoint what it has, without being asked to ──────────────
    def _fetch_models(self, pid: str) -> None:
        """Go and get the model list in the background.

        Pressing LIST worked, and making somebody press it was still wrong: at
        the moment a local server is chosen, the one thing they need is the list
        of models on it, and the app can simply go and read it. A button whose
        only job is "now do the obvious next thing" is a button that should not
        exist.

        Off the interface thread, because it is a network call — a local server
        answers in milliseconds and a cloud one does not, and a panel that
        freezes while it finds out is worse than one that fills in a second
        later. Failure is silent: not reaching the endpoint yet is the normal
        state while somebody is still typing an address, and TEST is where a
        real answer about reachability belongs."""
        import threading

        if not pid or pid in self._fetching:
            return
        try:
            values = self._values(pid) or dict(self._get_cfg(pid))
        except Exception:
            values = dict(self._get_cfg(pid))
        if not values.get("base_url") and not values.get("api_key"):
            return
        self._fetching.add(pid)
        try:
            self._say(pid, "Memuat daftar model…", C.TEXT_MED)
        except Exception:
            pass

        def work():
            items = []
            try:
                inst = self._registry.build(pid, values)
                if hasattr(inst, "models"):
                    items = [(m, m) for m in inst.models(timeout=6.0)]
                elif hasattr(inst, "voices"):
                    items = list(inst.voices())
            except Exception:
                items = []
            finally:
                self._fetching.discard(pid)
            if items:
                self._models_ready.emit(pid, items)
                QTimer.singleShot(0, lambda p=pid, n=len(items): self._say(
                    p, f"●  {n} model siap dipilih", C.GREEN))
            else:
                QTimer.singleShot(0, lambda p=pid: self._say(
                    p, "Daftar model belum tersedia — periksa koneksi atau klik TEST", C.TEXT_DIM))

        threading.Thread(target=work, daemon=True).start()

    def _prepare(self, pid: str) -> None:
        """Let a provider get itself ready as soon as it is configured.

        Piper uses it to download the chosen voice. Generic on purpose: the
        panel asks whether the module has a `prepare`, and providers that do not
        need one are simply skipped — nothing here knows what a voice is."""
        import threading

        try:
            decl = self._registry.get_declaration(pid)
            mod = __import__(f"providers.{decl['_module']}", fromlist=["prepare"])
            fn = getattr(mod, "prepare", None)
        except Exception:
            fn = None
        if fn is None:
            return
        values = self._values(pid) or dict(self._get_cfg(pid))

        def report(ok, msg):
            colour = C.TEXT_DIM if ok is None else (C.GREEN if ok else C.RED)
            mark = "" if ok is None else ("✓  " if ok else "✕  ")
            QTimer.singleShot(0, lambda: self._say(pid, mark + msg, colour))

        threading.Thread(target=lambda: fn(values, report), daemon=True).start()

    def _on_models_ready(self, pid: str, items: list) -> None:
        self._model_cache[pid] = list(items)
        if self.isHidden():
            return
        key = "voice_id" if any(v != l for v, l in items) else "model"
        entry = self._edits.get(pid, {}).get(key)
        if entry is None:
            entry = self._edits.get(pid, {}).get("model")
        if entry is None or not isinstance(entry[0], QComboBox):
            return
        box = entry[0]
        keep = self._combo_value(box)
        box.clear()
        for value, label in items:
            box.addItem(str(label), str(value))
        # By value first; by label for a setting saved as a name before the
        # panel stored values, so it lands on the real entry instead of on text.
        j = box.findData(keep)
        if j < 0 and keep:
            j = box.findText(keep)
        if j >= 0:
            box.setCurrentIndex(j)
        elif keep:
            box.setCurrentText(keep)
        self._say(pid, f"{len(items)} model ditemukan di server ini "
                       f"— pilih satu di atas.", C.TEXT_DIM)

    def _set_mode(self, value: str) -> None:
        if value == "keys":
            if self._view == "keys":
                self._refresh_cards()
                return
            self._remember_edits()
            self._view = "keys"
            self._refresh_cards()
            QTimer.singleShot(0, self._rebuild_body)
            return
        if value == self._mode and self._view == value:
            self._refresh_cards()
            return
        self._remember_edits()
        self._mode = value
        self._view = value
        self._refresh_cards()
        if hasattr(self, "_scroll"):
            self._scroll.verticalScrollBar().setValue(0)
        QTimer.singleShot(0, self._rebuild_body)

    def _box(self, title_widgets: list) -> tuple[QWidget, QVBoxLayout]:
        """A bordered section. Grouping is the difference between three
        decisions and eleven controls."""
        w = QFrame()
        w.setStyleSheet(
            f"QFrame {{ background: {C.PANEL}; border: 1px solid {C.BORDER}; "
            f"border-radius: 8px; }}"
        )
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 10, 12, 11)
        lay.setSpacing(6)
        for tw in title_widgets:
            lay.addWidget(tw)
        return w, lay

    def _label(self, text: str, size: int = 8, colour: str = None,
               bold: bool = False) -> QLabel:
        lb = QLabel(text)
        lb.setWordWrap(True)
        lb.setFont(hud_font(size,
                         QFont.Weight.Bold if bold else QFont.Weight.Normal))
        lb.setStyleSheet(f"color: {colour or C.TEXT_MED}; background: transparent; "
                         f"border: none;")
        return lb

    def _combo(self) -> QComboBox:
        box = _ScrollSafeCombo()
        box.setFont(hud_font(8))
        box.setFixedHeight(29)
        box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        box.setMinimumContentsLength(14)
        box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        box.setStyleSheet(
            f"QComboBox {{ background: {C.DARK}; color: {C.TEXT}; "
            f"border: 1px solid {C.BORDER}; border-radius: 4px; padding: 3px 9px; }}"
            f"QComboBox:hover {{ background: #082736; border-color: #00E5FF; color: #FFFFFF; }}"
            f"QComboBox:focus {{ border-color: #10E8B8; }}"
            f"QComboBox::drop-down {{ border: none; width: 18px; }}"
            f"QComboBox QAbstractItemView {{ background: #04131E; color: {C.TEXT}; "
            f"border: 1px solid #00E5FF; padding: 4px; outline: 0; "
            f"selection-background-color: #0E5E68; selection-color: #FFFFFF; }}"
            f"QComboBox QAbstractItemView::item {{ padding: 6px 10px; border-radius: 4px; "
            f"min-height: 24px; color: #CFEAEF; }}"
            f"QComboBox QAbstractItemView::item:hover {{ background: #10E8B8; "
            f"color: #021218; font-weight: bold; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: #0E6E78; "
            f"color: #FFFFFF; font-weight: bold; }}")
        return box

    def _line(self, text: str = "") -> QLineEdit:
        w = QLineEdit(text)
        w.setFont(hud_font(8))
        w.setFixedHeight(27)
        w.setStyleSheet(
            f"QLineEdit {{ background: {C.DARK}; color: {C.TEXT}; "
            f"border: 1px solid {C.BORDER}; border-radius: 3px; padding: 2px 9px; }}"
            f"QLineEdit:focus {{ border-color: {C.PRI_DIM}; }}")
        return w

    def _btn(self, text: str, slot, colour: str = None) -> QPushButton:
        b = QPushButton(text)
        b.setFixedHeight(25)
        b.setFont(hud_font(7, QFont.Weight.Bold))
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        col = colour or C.TEXT_MED
        b.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {col};
                border: 1px solid {C.BORDER}; border-radius: 3px; padding: 0 12px; }}
            QPushButton:hover {{ background: rgba(16, 232, 184, 30); border-color: #10E8B8; color: #10E8B8; }}
        """)
        b.clicked.connect(slot)
        return b

    # ── catalog ──────────────────────────────────────────────────────────────
    def _catalog(self, kind: str) -> list[tuple[str, str, dict, dict]]:
        """(provider id, entry id, entry, declaration) for one slot.

        A provider with no catalog contributes itself as a single entry, so
        nothing has to declare one to appear."""
        out = []
        for decl in self._registry.discover(kind):
            entries = decl.get("catalog") or (
                {"id": decl["id"], "label": decl["label"],
                 "note": decl.get("hint", ""), "local": None, "values": {}},)
            for e in entries:
                out.append((decl["id"], e["id"], e, decl))
        return out

    def _current_entry(self, kind: str, pid: str) -> str:
        """Which catalog entry is selected.

        STORED, not derived. The first version worked it out by comparing the
        saved address against each entry's — which is elegant and wrong, and it
        showed up immediately: pick "Whisper on this computer", reopen the
        panel, and the box reads "— not set —" while the form beneath it is
        fully drawn. That entry's address is the empty string, so any config
        whose address had ever been touched matched nothing and fell through to
        no selection at all.

        The entry is a CHOICE somebody made, not a fact about the settings.
        Choices get stored. The derivation is kept only as a fallback for a
        config written before this key existed."""
        if not pid:
            return ""
        cfg = self._get_cfg(pid)
        saved = str(cfg.get("catalog") or "").strip()
        entries = [(eid, entry) for _p, eid, entry, _d in self._catalog(kind)
                   if _p == pid]
        if saved and any(eid == saved for eid, _e in entries):
            return saved

        # Written before the key existed: work it out once, from the address.
        best = ""
        for eid, entry in entries:
            vals = entry.get("values") or {}
            if not vals:
                best = best or eid            # a catch-all like "Something else"
                continue
            if all(str(cfg.get(k, "")).rstrip("/") == str(v).rstrip("/")
                   for k, v in vals.items() if k in ("base_url", "backend")):
                return eid
        return best or (entries[0][0] if len(entries) == 1 else "")

    def _sid(self, pid: str, eid: str) -> str:
        """The service id for one catalog row: "openai_compat@minimax", or the
        bare provider id for a provider without a catalog."""
        if not pid:
            return ""
        decl = self._registry.get_declaration(pid) or {}
        return f"{pid}@{eid}" if decl.get("catalog") and eid else pid

    def _parts(self, sid: str, kind: str) -> tuple[str, str]:
        """(provider id, catalog entry id) for a service id."""
        if not sid:
            return "", ""
        base, entry = self._registry.split_id(sid)
        if "@" not in sid:
            entry = self._current_entry(kind, base) or base
        return base, entry

    def _normalise(self, sid: str, kind: str) -> str:
        """A stored id in its current shape.

        config_manager converts every config that recorded which service it was
        for. What is left is a provider id with no record of that, from before
        the record existed: the service is worked out from the address once,
        and its settings come along to the new id."""
        if not sid or "@" in sid:
            return sid
        base, eid = self._parts(sid, kind)
        new = self._sid(base, eid)
        if new != sid and not self._get_cfg(new) and self._get_cfg(sid):
            from memory.config_manager import save_provider_config
            save_provider_config(new, dict(self._get_cfg(sid), catalog=eid))
        return new

    def _service_combo(self, kind: str, first: tuple, fmt) -> QComboBox:
        """A dropdown of every service for one slot. `first` is the row for
        "nothing chosen"; `fmt(entry, decl)` is the text for each service."""
        box = self._combo()
        box.addItem(*first)
        for pid, eid, entry, decl in self._catalog(kind):
            box.addItem(fmt(entry, decl), self._sid(pid, eid))
        return box

    def _select(self, box: QComboBox, sid: str) -> None:
        i = box.findData(sid) if sid else 0
        box.setCurrentIndex(max(0, i))

    def _apply_entry(self, kind: str, sid: str) -> None:
        """Store a service's shortcut values, the first time it is picked.

        Each service keeps its own settings now, so picking MiniMax again after
        trying OpenAI brings back the MiniMax model and key as they were left.
        Only a preset address is always rewritten — that one belongs to the
        service, not to the person.

        The open form's widgets are dropped afterwards, because the redraw that
        follows saves whatever they hold, and the redraw must not write one
        service's fields into another's settings."""
        from memory.config_manager import save_provider_config
        pid, eid = self._parts(sid, kind)
        stored = self._get_cfg(sid)
        for _p, _e, entry, _d in self._catalog(kind):
            if _p == pid and _e == eid:
                values = {k: v for k, v in (entry.get("values") or {}).items()
                          if k == "base_url" or k not in stored}
                values["catalog"] = eid
                save_provider_config(sid, values)
                break
        self._edits.pop(sid, None)

    # ── body ─────────────────────────────────────────────────────────────────
    def _clear(self, lay) -> None:
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
            elif item.layout() is not None:
                self._clear(item.layout())

    def _rebuild_body(self) -> None:
        # Keep whatever is in the boxes before they are destroyed.
        #
        # A redraw can be triggered by things the person did not do: a model
        # list arriving from a background fetch, a slot changing, the panel
        # settling after a click. Every one of those replaces the widgets, and
        # anything typed but not yet saved went with them — most visibly a model
        # name entered by hand, which came back empty on SAVE with no
        # indication that it had been dropped.
        self._remember_edits()
        self._first_combo = None
        self._sidecar_combo = None
        self._coding_combo = None
        self._gemini_key_edit = None
        self._clear(self._body_lay)
        self._edits.clear()
        self._status.clear()

        if getattr(self, "_view", self._mode) == "keys":
            self._keys_vault_body()
            self._body_lay.addStretch(1)
            self._update_footer()
            return

        if self._mode == "pipeline":
            for slot, num, name, what in self._SLOTS:
                self._body_lay.addWidget(self._slot_box(slot, num, name, what))
        else:
            # Flat Gemini API Key section matching the clean right-column layout
            key_card = QFrame()
            key_card.setStyleSheet(
                "QFrame { background: transparent; border: none; }"
            )
            kl = QVBoxLayout(key_card)
            kl.setContentsMargins(0, 2, 0, 4)
            kl.setSpacing(7)

            khdr = QHBoxLayout()
            k_title = QLabel("🔑  API KEY GEMINI")
            k_title.setFont(hud_font(8, QFont.Weight.Bold))
            k_title.setStyleSheet("color: #00E5FF; background: transparent; border: none;")
            khdr.addWidget(k_title)
            khdr.addStretch()

            has_key = bool(self._gemini_key_initial)
            k_status = QLabel("●  TERPASANG" if has_key else "○  BELUM DIISI")
            k_status.setFont(hud_font(6, QFont.Weight.Bold))
            k_status.setStyleSheet(
                f"color: {'#10E8B8' if has_key else '#FFB74D'}; "
                "background: transparent; border: none;"
            )
            self._gemini_key_status = k_status
            khdr.addWidget(k_status)
            kl.addLayout(khdr)

            krow = QHBoxLayout()
            krow.setSpacing(8)
            k_edit = QLineEdit()
            k_edit.setEchoMode(QLineEdit.EchoMode.Password)
            k_edit.setFixedHeight(32)
            k_edit.setFont(hud_font(8))
            if has_key:
                tail = self._gemini_key_initial[-4:] if len(self._gemini_key_initial) >= 4 else ""
                k_edit.setPlaceholderText(f"Terpasang (••••{tail}) — ketik key baru untuk mengganti")
            else:
                k_edit.setPlaceholderText("Tempel API key Gemini (AIza…)")
            k_edit.setStyleSheet(
                "QLineEdit { background: rgba(2, 14, 22, 220); color: #E8F8F5; "
                "border: 1px solid rgba(0, 229, 255, 110); border-radius: 6px; padding: 0 10px; }"
                "QLineEdit:focus { border-color: #10E8B8; }"
            )
            self._gemini_key_edit = k_edit
            krow.addWidget(k_edit, 1)

            eye_btn = QPushButton("TAMPIL")
            eye_btn.setFixedSize(68, 32)
            eye_btn.setFont(hud_font(6, QFont.Weight.Bold))
            eye_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            eye_btn.setCheckable(True)
            eye_btn.setStyleSheet(
                "QPushButton { background: rgba(0, 229, 255, 22); color: #00E5FF; "
                "border: 1px solid rgba(0, 229, 255, 115); border-radius: 6px; }"
                "QPushButton:checked { background: rgba(16, 232, 184, 38); color: #10E8B8; "
                "border-color: #10E8B8; }"
            )

            def _toggle_eye(checked: bool, e=k_edit, b=eye_btn):
                e.setEchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)
                b.setText("SEMBUNYI" if checked else "TAMPIL")
            eye_btn.toggled.connect(_toggle_eye)
            krow.addWidget(eye_btn)
            kl.addLayout(krow)

            k_hint = QLabel(
                "Kosongkan jika tidak ingin mengganti key. Key baru langsung tersimpan "
                "aman di komputer ini dan otomatis terhubung ulang."
            )
            k_hint.setWordWrap(True)
            k_hint.setFont(hud_font(6))
            k_hint.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
            kl.addWidget(k_hint)

            if getattr(self, "_show_api_guide", False):
                guide_card = QFrame()
                guide_card.setStyleSheet(
                    f"QFrame {{ background: {C.PANEL}; "
                    f"border: 1px solid {C.BORDER_B}; border-radius: 8px; }}"
                )
                gl = QVBoxLayout(guide_card)
                gl.setContentsMargins(12, 10, 12, 10)
                gl.setSpacing(6)

                ghdr = QHBoxLayout()
                g_title = QLabel("◈  PETUNJUK SINGKAT API KEY GEMINI")
                g_title.setFont(hud_font(7, QFont.Weight.Bold))
                g_title.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
                ghdr.addWidget(g_title)
                ghdr.addStretch()

                g_close = QPushButton("MENGERTI")
                g_close.setFixedHeight(24)
                g_close.setFont(hud_font(6, QFont.Weight.Bold))
                g_close.setCursor(Qt.CursorShape.PointingHandCursor)
                g_close.setStyleSheet(
                    f"QPushButton {{ background: rgba(0, 229, 255, 22); color: {C.PRI}; "
                    f"border: 1px solid {C.BORDER_B}; border-radius: 6px; padding: 0 10px; }}"
                    f"QPushButton:hover {{ border-color: {C.PRI}; }}"
                )

                def _dismiss_guide(card=guide_card):
                    self._show_api_guide = False
                    card.hide()

                g_close.clicked.connect(_dismiss_guide)
                ghdr.addWidget(g_close)
                gl.addLayout(ghdr)

                g_steps = QLabel(
                    "1. Buka Google AI Studio: "
                    "<a href='https://aistudio.google.com/api-keys' "
                    f"style='color:{C.PRI};'>https://aistudio.google.com/api-keys</a><br>"
                    "2. Masuk dengan akun Google Anda, lalu klik <b>Create API key</b>.<br>"
                    "3. Salin key (diawali <code>AIza…</code>), tempel di kolom di atas, "
                    "lalu klik <b>SIMPAN &amp; TERAPKAN</b>.<br>"
                    "<i>Panduan ini hanya tampil sekali saat pertama kali aplikasi dibuka.</i>"
                )
                g_steps.setWordWrap(True)
                g_steps.setOpenExternalLinks(True)
                g_steps.setTextFormat(Qt.TextFormat.RichText)
                g_steps.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
                g_steps.setFont(hud_font(7))
                g_steps.setStyleSheet(f"color: {C.TEXT}; background: transparent; border: none;")
                gl.addWidget(g_steps)
                kl.addWidget(guide_card)

            self._body_lay.addWidget(key_card)

        self._body_lay.addWidget(self._sidecar_box_widget())
        self._body_lay.addWidget(self._coding_box_widget())
        self._body_lay.addStretch(1)
        self._update_footer()

    def _slot_box(self, slot: str, num: str, name: str, what: str) -> QWidget:
        head = self._label(f"{num}  {name}", 9, C.PRI, bold=True)
        w, lay = self._box([head, self._label(what, 7, C.TEXT_DIM)])

        def fmt(entry, decl):
            label = entry["label"]
            if entry.get("local") is True:
                label = f"●  {label}"
            elif entry.get("local") is False:
                label = f"●  {label}"
            else:
                label = f"    {label}"
            note = entry.get("note") or ""
            if not decl.get("_available", True):
                note = (note + " · perlu dipasang").strip(" ·")
            return f"{label}{'   —  ' + note if note else ''}"

        box = self._service_combo(slot, ("— belum diatur —", ""), fmt)
        sid = self._pipe.get(slot, "")
        self._select(box, sid)
        box.currentIndexChanged.connect(
            lambda _i, s=slot, b=box: self._slot_changed(s, b))
        if sid:
            QTimer.singleShot(0, lambda p=sid: self._prepare(p))
        lay.addWidget(box)

        if sid:
            self._fields_into(lay, slot, sid)
            # If a list was already fetched, use it; if not, go and get one.
            if self._model_cache.get(sid):
                QTimer.singleShot(0, lambda p=sid: self._on_models_ready(
                    p, self._model_cache[p]))
            else:
                QTimer.singleShot(0, lambda p=sid: self._fetch_models(p))
        return w

    def _slot_changed(self, slot: str, box: QComboBox) -> None:
        sid = box.currentData() or ""
        self._remember_edits()
        self._pipe[slot] = sid
        if sid:
            # Applying the shortcut is the entire point of the catalog: pick
            # Ollama and the address is already right.
            self._apply_entry(slot, sid)
            self._fetch_models(sid)
        QTimer.singleShot(0, self._rebuild_body)

    def _fields_into(self, lay, slot: str, sid: str) -> None:
        from dataclasses import replace

        from providers.base import Field

        # Everything this form stores, shows and tests is keyed by the SERVICE
        # id, so two services of one provider never share a box or a setting.
        pid = sid
        base, eid = self._parts(sid, slot)
        decl = self._registry.get_declaration(base)
        if decl is None:
            return
        stored = dict(self._get_cfg(pid))
        entry = next((e for p, i, e, _ in self._catalog(slot)
                      if p == base and i == eid), {})
        is_local = entry.get("local") is True
        entry_values = entry.get("values") or {}
        # An entry that MENTIONS the address has answered it — including
        # answering it with "", which is what the local speech recogniser does
        # because it does not use one at all. Testing the value rather than the
        # presence of the key is what put an empty "API address" box under
        # "Whisper on this computer", inviting somebody to fill in a field that
        # backend never reads.
        custom = "base_url" not in entry_values

        # Three buckets, tracked explicitly.
        #
        # `isHidden()` is NOT a usable test for "I hid this on purpose": a widget
        # that has not been added to a layout yet is already hidden, so asking it
        # returned True for every field and the form came up completely empty.
        # Which of these a field lands in is a decision made here, so it is kept
        # here rather than inferred from Qt afterwards.
        shown: dict = {}        # drawn now
        carried: dict = {}      # kept for saving, never drawn — answered by the catalog
        advanced: list = []     # drawn only behind MORE

        for f in decl.get("needs", ()):
            if not isinstance(f, Field):
                continue
            # Do not show what the catalog entry already answered. The address
            # somebody did not have to type is one more thing to read and one
            # more thing to break; a key a local server never asks for is a box
            # that makes people think they need an account.
            if f.key == "base_url" and not custom:
                cw = self._line(str(stored.get(f.key, f.default) or ""))
                cw.setParent(self._body); cw.hide()
                carried[f.key] = (cw, f)
                continue
            if f.key == "api_key" and is_local:
                cw = self._line(str(stored.get(f.key, "") or ""))
                cw.setParent(self._body); cw.hide()
                carried[f.key] = (cw, f)
                continue
            # The provider declares the key optional because local servers take
            # none — and that one declaration was printing "(optional)" and
            # "Local servers usually need none" under MiniMax and OpenAI, which
            # refuse every request without one.
            if f.key == "api_key" and entry.get("local") is False:
                f = replace(f, required=True,
                            hint=f"Diperlukan — buat di akun {entry['label']} Anda")
            if f.key == "backend":
                cw = self._line(
                    str(entry.get("values", {}).get("backend")
                        or stored.get(f.key, f.default) or ""))
                cw.setParent(self._body); cw.hide()
                carried[f.key] = (cw, f)
                continue
            w = self._make_widget(pid, f, stored.get(f.key, f.default))
            if f.advanced:
                advanced.append((f, w))
            else:
                shown[f.key] = (w, f)

        for _key, (w, f) in shown.items():
            lay.addWidget(self._label(
                f.label + ("" if f.required else "   (opsional)"), 7, C.TEXT_DIM))
            lay.addWidget(w)
            # A text box already shows its hint as placeholder text. Adding the
            # label as well printed every hint twice, which is how the panel
            # came to look careless.
            if f.hint and not isinstance(w, QLineEdit):
                lay.addWidget(self._label(f.hint, 7, C.TEXT_DIM))

        fields = dict(shown)
        fields.update(carried)
        self._hidden[pid] = set(carried) | {f.key for f, _w in advanced}

        # Buttons and status.
        status = self._label("", 7, C.TEXT_DIM)
        self._status[pid] = status

        brow = QHBoxLayout(); brow.setSpacing(6)
        brow.addWidget(self._btn("TES", lambda _=0, p=pid: self._test(p), C.PRI))
        # Not "LIST" any more: the list arrives on its own when a service is
        # chosen. This is the button for when it did not — the server was
        # starting up, or a model has just been pulled.
        if any(k in shown for k in ("model", "voice_id", "voice")):
            brow.addWidget(self._btn("↻ SEGARKAN", lambda _=0, p=pid: self._list(p)))
        if advanced:
            brow.addWidget(self._btn(
                ("⌃ LEBIH SEDIKIT" if self._more.get(pid) else "⌄ LEBIH BANYAK"),
                lambda _=0, p=pid: self._toggle_more(p)))
        if not decl.get("_available", True) and decl.get("install"):
            brow.addWidget(self._btn(f"PASANG {decl['install']}",
                                     lambda _=0, p=pid: self._install(p), C.ACC2))
        brow.addStretch(1)
        holder = QWidget()
        holder.setStyleSheet("background: transparent; border: none;")
        holder.setLayout(brow)
        lay.addWidget(holder)
        lay.addWidget(status)

        if self._more.get(pid):
            lay.addWidget(self._label("─" * 46, 7, C.BORDER))
            for f, w in advanced:
                lay.addWidget(self._label(f"{f.label}   (opsional)", 7, C.TEXT_DIM))
                lay.addWidget(w)
                if f.hint and not isinstance(w, QLineEdit):
                    lay.addWidget(self._label(f.hint, 7, C.TEXT_DIM))
                fields[f.key] = (w, f)
                self._hidden[pid].discard(f.key)
        else:
            for f, w in advanced:
                fields[f.key] = (w, f)

        self._edits[pid] = fields

    def _make_widget(self, pid: str, f, value):
        if f.kind == "choice":
            w = self._combo()
            choices = list(self._live_choices(pid, f.key) or f.choices)
            if not f.required:
                w.addItem("— bawaan —", "")
            for c in choices:
                w.addItem(str(c), str(c))
            w.setEditable(f.key in ("base_url", "model", "voice_id"))
            if w.isEditable():
                w.lineEdit().setStyleSheet(f"color: {C.TEXT}; background: transparent;")
            if value:
                j = w.findData(str(value))
                if j < 0:
                    w.addItem(str(value), str(value))
                    j = w.count() - 1
                w.setCurrentIndex(j)
                if w.isEditable():
                    w.setCurrentText(str(value))
            return w
        if f.kind == "bool":
            w = self._combo()
            w.addItem("tidak", "")
            w.addItem("ya", "1")
            w.setCurrentIndex(1 if str(value) in ("1", "True", "true") else 0)
            return w
        w = self._line(str(value if value is not None else ""))
        if f.kind == "secret":
            w.setEchoMode(QLineEdit.EchoMode.Password)
        if f.hint:
            w.setPlaceholderText(f.hint[:64])
        return w

    def _toggle_more(self, pid: str) -> None:
        self._more[pid] = not self._more.get(pid)
        self._remember_edits()
        QTimer.singleShot(0, self._rebuild_body)

    def _sidecar_box_widget(self) -> QWidget:
        head = self._label("◈  TUGAS LATAR", 9, C.PRI, bold=True)
        w, lay = self._box([head])
        lay.addWidget(self._label(
            "AI khusus untuk membaca dokumen, melihat layar, dan tugas di balik layar "
            "(terpisah dari suara obrolan). Jika kuota teks Gemini habis, pilih AI "
            "cadangan agar fitur ini tetap jalan.",
            7, C.TEXT_DIM))

        # Read the stored choice BEFORE the box exists. The first version asked
        # the combo — and at this point that is the empty box being built, so
        # the answer was always "nothing chosen" and the form never appeared.
        sid = self._sidecar

        def fmt(entry, _decl):
            mark = "Lokal" if entry.get("local") else (
                "Cloud" if entry.get("local") is False else "AI")
            return f"●  {mark} · {entry['label']}"

        self._sidecar_combo = self._service_combo(
            "llm", ("Pakai Gemini saja (bawaan)", ""), fmt)
        self._select(self._sidecar_combo, sid)
        self._sidecar_combo.currentIndexChanged.connect(self._sidecar_changed)
        lay.addWidget(self._sidecar_combo)

        self._first_combo = self._combo()
        self._first_combo.addItem("Utamakan Gemini (lebih cepat)", "after")
        self._first_combo.addItem(
            "Utamakan AI cadangan (hemat kuota Gemini)", "before")
        self._first_combo.setCurrentIndex(1 if self._sidecar_first else 0)
        self._first_combo.currentIndexChanged.connect(
            lambda _i, c=self._first_combo: setattr(self, "_sidecar_first", c.currentData() == "before")
        )
        lay.addWidget(self._first_combo)

        # In pipeline mode the model chosen for ② THINKING may answer these too,
        # and then there is nothing more to fill in. In Gemini mode there IS no
        # ② section, so a service picked here gets its own form, right here.
        if sid:
            if self._mode == "pipeline" and sid == self._pipe.get("llm"):
                lay.addWidget(self._label(
                    "Memakai AI yang sama dengan ② BERPIKIR.", 7, C.TEXT_DIM))
            else:
                self._fields_into(lay, "llm", sid)
        else:
            lay.addWidget(self._label(
                "Jika tidak diubah, semua tugas tetap memakai Gemini.", 7, C.TEXT_DIM))
        return w

    def _coding_box_widget(self) -> QWidget:
        """Which model dev_agent writes code with.

        Separate from background requests because it is the one job where the
        model makes the most difference and the requests are the longest — a
        whole source file at a time. Whatever is picked is tried FIRST for code,
        with Gemini behind it, so a service having a bad day still produces a
        project instead of nothing."""
        head = self._label("🛠  KODING", 9, C.PRI, bold=True)
        w, lay = self._box([head])
        lay.addWidget(self._label(
            "AI khusus untuk membuat dan memperbaiki proyek kode saat Anda memintanya. "
            "Hasil proyek disimpan di Desktop/LatoelProjects.",
            7, C.TEXT_DIM))

        sid = self._coding

        def fmt(entry, _decl):
            mark = "Lokal" if entry.get("local") else (
                "Cloud" if entry.get("local") is False else "AI")
            star = "   ★ disarankan" if entry.get("id") == "minimax" else ""
            return f"{mark}  ·  {entry['label']}{star}"

        self._coding_combo = self._service_combo(
            "llm", ("Ikuti pengaturan tugas latar", ""), fmt)
        # The sponsor's model sits directly under the default, where it is the
        # first real choice anybody sees — not buried twelfth in the list.
        for i in range(self._coding_combo.count()):
            if (self._coding_combo.itemData(i) or "").endswith("@minimax"):
                text = self._coding_combo.itemText(i)
                data = self._coding_combo.itemData(i)
                self._coding_combo.removeItem(i)
                self._coding_combo.insertItem(1, text, data)
                break
        self._select(self._coding_combo, sid)
        self._coding_combo.currentIndexChanged.connect(self._coding_changed)
        lay.addWidget(self._coding_combo)

        if not sid:
            lay.addWidget(self._label(
                "Memakai AI yang sama dengan pengaturan tugas latar di atas.",
                7, C.TEXT_DIM))
        elif sid == self._sidecar:
            lay.addWidget(self._label(
                "Memakai pengaturan di TUGAS LATAR.", 7, C.TEXT_DIM))
        elif self._mode == "pipeline" and sid == self._pipe.get("llm"):
            lay.addWidget(self._label(
                "Memakai AI yang sama dengan ② BERPIKIR.", 7, C.TEXT_DIM))
        else:
            self._fields_into(lay, "llm", sid)
        return w

    def _sidecar_changed(self, _ix) -> None:
        sid = self._sidecar_combo.currentData() or ""
        self._remember_edits()
        self._sidecar = sid
        if sid:
            self._apply_entry("llm", sid)
            self._fetch_models(sid)
        QTimer.singleShot(0, self._rebuild_body)

    def _coding_changed(self, _ix) -> None:
        sid = self._coding_combo.currentData() or ""
        self._remember_edits()
        self._coding = sid
        if sid:
            self._apply_entry("llm", sid)
            self._fetch_models(sid)
        QTimer.singleShot(0, self._rebuild_body)

    def _get_vault_key(self, sid: str) -> str:
        if sid == "gemini":
            return str(self._gemini_key_initial or "").strip()
        try:
            cfg = self._get_cfg(sid)
            return str(cfg.get("api_key") or "").strip()
        except Exception:
            return ""

    def _keys_vault_body(self) -> None:
        head = self._label("🔑  DAFTAR API KEY POPULER", 9, C.PRI, bold=True)
        sub = self._label(
            "Simpan key Anda sekali di sini — otomatis siap dipakai di Tugas Latar, "
            "Koding, maupun Rakitan Sendiri.",
            7, C.TEXT_DIM
        )
        self._body_lay.addWidget(head)
        self._body_lay.addWidget(sub)

        popular_ids = {sid for sid, _lbl, _note in self._POPULAR_KEYS}
        rows: list[tuple[str, str, str]] = list(self._POPULAR_KEYS)

        # Include any other cloud LLM provider that already has a key saved or is currently expanded
        extra_choices: list[tuple[str, str]] = []
        for pid, eid, entry, _decl in self._catalog("llm"):
            sid = self._sid(pid, eid)
            if sid in popular_ids or entry.get("local") is True:
                continue
            label = str(entry.get("label") or eid)
            if self._get_vault_key(sid) or sid == self._expanded_key:
                rows.append((sid, label, "Penyedia tambahan"))
            else:
                extra_choices.append((sid, label))

        for sid, label, note in rows:
            self._body_lay.addWidget(self._key_vault_row(sid, label, note))

        if extra_choices:
            add_row = QHBoxLayout()
            add_row.setSpacing(8)
            add_lbl = self._label("+  Tambah penyedia lain:", 7, C.TEXT_DIM)
            add_row.addWidget(add_lbl)
            combo = self._combo()
            combo.addItem("— pilih penyedia cloud lainnya —", "")
            for sid, label in extra_choices:
                combo.addItem(label, sid)

            def _on_pick(_ix, c=combo):
                picked = c.currentData() or ""
                if picked:
                    self._expanded_key = picked
                    QTimer.singleShot(0, self._rebuild_body)

            combo.currentIndexChanged.connect(_on_pick)
            add_row.addWidget(combo, 1)
            holder = QWidget()
            holder.setStyleSheet("background: transparent; border: none;")
            holder.setLayout(add_row)
            self._body_lay.addWidget(holder)

    def _key_vault_row(self, sid: str, label: str, note: str) -> QWidget:
        current_key = self._get_vault_key(sid)
        has_key = bool(current_key)
        expanded = self._expanded_key == sid

        card = QFrame()
        card.setStyleSheet(
            f"QFrame {{ background: {'rgba(6, 30, 44, 210)' if expanded else 'rgba(4, 18, 28, 175)'}; "
            f"border: 1px solid {'rgba(16, 232, 184, 150)' if expanded else 'rgba(79, 107, 117, 95)'}; "
            "border-radius: 8px; }"
        )
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 9, 12, 9)
        lay.setSpacing(7)

        top = QHBoxLayout()
        top.setSpacing(8)

        dot = QLabel("●" if has_key else "○")
        dot.setFixedWidth(12)
        dot.setFont(hud_font(8))
        dot.setStyleSheet(
            f"color: {'#10E8B8' if has_key else C.TEXT_DIM}; background: transparent; border: none;"
        )
        top.addWidget(dot)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        name_lbl = QLabel(label)
        name_lbl.setFont(hud_font(8, QFont.Weight.Bold))
        name_lbl.setStyleSheet(
            f"color: {'#FFFFFF' if has_key else C.TEXT}; background: transparent; border: none;"
        )
        note_lbl = QLabel(note)
        note_lbl.setFont(hud_font(6))
        note_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
        text_col.addWidget(name_lbl)
        text_col.addWidget(note_lbl)
        top.addLayout(text_col, 1)

        badge = QLabel("TERPASANG" if has_key else "KOSONG")
        badge.setFont(hud_font(6, QFont.Weight.Bold))
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedHeight(18)
        badge.setStyleSheet(
            "background: rgba(16, 232, 184, 42); color: #10E8B8; "
            "border: 1px solid rgba(16, 232, 184, 150); border-radius: 8px; padding: 0 7px;"
            if has_key else
            f"background: transparent; color: {C.TEXT_DIM}; "
            "border: 1px solid rgba(79,107,117,90); border-radius: 8px; padding: 0 7px;"
        )
        top.addWidget(badge)

        toggle_btn = self._btn(
            "TUTUP" if expanded else ("UBAH" if has_key else "ISI"),
            lambda _=0, s=sid: self._toggle_vault_row(s),
            C.PRI if not expanded else C.TEXT_MED
        )
        toggle_btn.setFixedWidth(62)
        top.addWidget(toggle_btn)
        lay.addLayout(top)

        if expanded:
            in_row = QHBoxLayout()
            in_row.setSpacing(6)
            edit = QLineEdit()
            edit.setEchoMode(QLineEdit.EchoMode.Password)
            edit.setFixedHeight(30)
            edit.setFont(hud_font(8))
            if has_key:
                tail = current_key[-4:] if len(current_key) >= 4 else ""
                edit.setPlaceholderText(f"Terpasang (••••{tail}) — ketik key baru untuk mengganti")
            else:
                edit.setPlaceholderText(f"Tempel API key {label} di sini…")
            edit.setStyleSheet(
                "QLineEdit { background: rgba(2, 14, 22, 225); color: #E8F8F5; "
                "border: 1px solid rgba(0, 229, 255, 120); border-radius: 5px; padding: 0 9px; }"
                "QLineEdit:focus { border-color: #10E8B8; }"
            )
            in_row.addWidget(edit, 1)

            eye_btn = QPushButton("TAMPIL")
            eye_btn.setFixedSize(64, 30)
            eye_btn.setFont(hud_font(6, QFont.Weight.Bold))
            eye_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            eye_btn.setCheckable(True)
            eye_btn.setStyleSheet(
                "QPushButton { background: rgba(0, 229, 255, 22); color: #00E5FF; "
                "border: 1px solid rgba(0, 229, 255, 115); border-radius: 5px; }"
                "QPushButton:checked { background: rgba(16, 232, 184, 38); color: #10E8B8; "
                "border-color: #10E8B8; }"
            )
            eye_btn.toggled.connect(
                lambda checked, e=edit, b=eye_btn: (
                    e.setEchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password),
                    b.setText("SEMBUNYI" if checked else "TAMPIL"),
                )
            )
            in_row.addWidget(eye_btn)

            save_btn = QPushButton("SIMPAN")
            save_btn.setFixedSize(68, 30)
            save_btn.setFont(hud_font(6, QFont.Weight.Bold))
            save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            save_btn.setStyleSheet(
                "QPushButton { background: rgba(16, 232, 184, 48); color: #10E8B8; "
                "border: 1px solid #10E8B8; border-radius: 5px; }"
                "QPushButton:hover { background: #10E8B8; color: #021218; }"
            )
            save_btn.clicked.connect(lambda _=0, s=sid, e=edit: self._save_vault_key(s, e.text().strip()))
            in_row.addWidget(save_btn)
            lay.addLayout(in_row)

            msg, col = self._key_vault_status.get(sid, ("", C.TEXT_DIM))
            if msg:
                lay.addWidget(self._label(msg, 6, col))

        return card

    def _toggle_vault_row(self, sid: str) -> None:
        self._expanded_key = "" if self._expanded_key == sid else sid
        QTimer.singleShot(0, self._rebuild_body)

    def _save_vault_key(self, sid: str, new_key: str) -> None:
        if not new_key:
            self._key_vault_status[sid] = ("Ketik API key terlebih dahulu sebelum menyimpan.", "#FFB74D")
            QTimer.singleShot(0, self._rebuild_body)
            return
        try:
            if sid == "gemini":
                from memory.config_manager import save_api_keys
                save_api_keys(new_key)
                self._gemini_key_initial = new_key
            else:
                from memory.config_manager import save_provider_config
                pid, eid = self._parts(sid, "llm")
                stored = dict(self._get_cfg(sid))
                for _p, _e, entry, _d in self._catalog("llm"):
                    if _p == pid and _e == eid:
                        for k, v in (entry.get("values") or {}).items():
                            if k == "base_url" or k not in stored:
                                stored[k] = v
                        stored["catalog"] = eid
                        break
                stored["api_key"] = new_key
                save_provider_config(sid, stored)
            self._key_vault_status[sid] = ("✓  Key tersimpan aman dan siap dipakai.", "#10E8B8")
        except Exception as e:
            self._key_vault_status[sid] = (f"✕  Gagal menyimpan key: {e}", "#FF5370")
        QTimer.singleShot(0, self._rebuild_body)

    def _update_footer(self) -> None:
        if getattr(self, "_view", self._mode) == "keys":
            self._footer.setText(
                "Key yang disimpan di sini otomatis tersedia untuk Tugas Latar, Koding, dan Rakitan Sendiri.")
            return
        if self._mode != "pipeline":
            self._footer.setText(
                "Mode aktif: Gemini Live. Pengaturan di kanan tidak mengubah suara obrolan utama.")
            return
        missing = [name for slot, _n, name, _w in self._SLOTS
                   if not self._pipe.get(slot)]
        if "BERPIKIR" in missing:
            self._footer.setText(
                "◈  ② BERPIKIR belum dipilih — sementara asisten tetap memakai Gemini Live.")
        elif missing:
            words = " dan ".join(f"{m.lower()}" for m in missing)
            self._footer.setText(
                f"Hanya {words} yang belum dipilih — fitur lain tetap berjalan.")
        else:
            self._footer.setText(
                "Semua siap. Klik SIMPAN & TERAPKAN untuk menyambung ulang.")

    # ── actions ──────────────────────────────────────────────────────────────
    def _live_choices(self, pid: str, key: str) -> tuple:
        try:
            decl = self._registry.get_declaration(pid)
            mod = __import__(f"providers.{decl['_module']}", fromlist=["choices_for"])
            fn = getattr(mod, "choices_for", None)
            return tuple(fn(key)) if fn else ()
        except Exception:
            return ()

    @staticmethod
    def _combo_value(w: QComboBox) -> str:
        """What a dropdown stands for, as opposed to what it shows.

        A listed entry SHOWS a label and STANDS FOR its data — a voice's name
        and its ID. An editable box used to be read by its text alone, so
        picking "Gideon" from the ElevenLabs list saved the name where the ID
        belongs and every sentence failed with "invalid ID". Text that matches
        the selected entry's label is that entry, so its data is the value; any
        other text was typed, and is its own value.
        """
        if not w.isEditable():
            return str(w.currentData() or "")
        text = w.currentText().strip()
        index = w.currentIndex()
        if index >= 0 and text == w.itemText(index).strip():
            data = w.itemData(index)
            return str(data if data is not None else text).strip()
        return text

    def _values(self, pid: str) -> dict:
        out = {}
        hidden = self._hidden.get(pid, set())
        stored = self._get_cfg(pid)
        for key, (w, _f) in self._edits.get(pid, {}).items():
            if isinstance(w, QComboBox):
                value = self._combo_value(w)
            else:
                value = w.text().strip()
            # A field nobody can see must never blank out a setting that has
            # one. These widgets are rebuilt on every redraw, and a redraw that
            # raced a background fetch could recreate a hidden address as empty
            # and then save that over a working one — leaving a pipeline that
            # had been configured correctly pointing at nothing, with no visible
            # cause. Clearing a value is still possible; it just has to be done
            # in a box that is on screen.
            if not value and key in hidden and stored.get(key):
                continue
            out[key] = value
        return out

    def _remember_edits(self) -> None:
        """Keep what has been typed when the form is rebuilt.

        Without it, changing the speech engine wiped an API key somebody had
        just entered into the box above."""
        from memory.config_manager import save_provider_config
        for pid in list(self._edits):
            try:
                save_provider_config(pid, self._values(pid))
            except Exception:
                pass

    def _say(self, pid: str, text: str, colour: str) -> None:
        lb = self._status.get(pid)
        if lb is not None:
            lb.setText(text)
            lb.setStyleSheet(f"color: {colour}; background: transparent; border: none;")

    def _validate_fields(self, pid: str, values: dict) -> str:
        """Validasi cepat input URL di kolom Model dan prefiks API key."""
        model = str(values.get("model") or "").strip()
        if model.lower().startswith(("http://", "https://")):
            return (
                "Kolom Model tidak boleh berisi URL. "
                "Masukkan nama model (mis. 'whisper-1' atau 'moonshotai/kimi-k3.1-pro')."
            )
        api_key = str(values.get("api_key") or "").strip()
        if not api_key or api_key.startswith("dpapi:"):
            return ""
        pid_low = (pid or "").lower()
        if pid_low.endswith("@openai") and not api_key.startswith("sk-"):
            return "API key untuk OpenAI seharusnya diawali 'sk-'."
        if pid_low.endswith("@nim") and not api_key.startswith("nvapi-"):
            return "API key untuk NVIDIA NIM seharusnya diawali 'nvapi-'."
        if pid_low.endswith("@groq") and not api_key.startswith("gsk_"):
            return "API key untuk Groq seharusnya diawali 'gsk_'."
        return ""

    def _test(self, pid: str) -> None:
        # Read the boxes on the Qt thread BEFORE launching the worker — a
        # rebuild can delete QWidgets, and network I/O must never block Qt.
        values = self._values(pid)
        warn = self._validate_fields(pid, values)
        if warn:
            self._say(pid, f"✕  {warn}", C.RED)
            return
        self._say(pid, "memeriksa…", C.TEXT_DIM)

        def work():
            try:
                inst = self._registry.build(pid, values)
                probe = getattr(inst, "probe", None)
                if probe is None:
                    self._test_ready.emit(pid, False, "__NONE__", None)
                    return
                ok, msg = probe()
                seen = (getattr(inst, "caps", {}) or {}).get("vision") if ok else None
                self._test_ready.emit(pid, bool(ok), str(msg), seen)
            except Exception as e:
                self._test_ready.emit(
                    pid, False, f"__ERR__{type(e).__name__}: {str(e)[:150]}", None
                )

        threading.Thread(target=work, daemon=True, name=f"prov-test-{pid}").start()

    def _on_test_ready(self, pid: str, ok: bool, msg: str, seen) -> None:
        if msg == "__NONE__":
            self._say(pid, "Tidak ada yang bisa diperiksa untuk yang ini.", C.TEXT_DIM)
            return
        if msg.startswith("__ERR__"):
            self._say(pid, f"✕  {msg[7:]}", C.RED)
            return
        self._say(pid, ("✓  " if ok else "✕  ") + msg, C.GREEN if ok else C.ACC)
        if ok and seen is not None:
            from memory.config_manager import save_provider_config
            save_provider_config(pid, {"vision": "1" if seen else ""})
            entry = self._edits.get(pid, {}).get("vision")
            if entry is not None and isinstance(entry[0], QComboBox):
                entry[0].setCurrentIndex(1 if seen else 0)

    def _list(self, pid: str) -> None:
        values = self._values(pid)
        self._say(pid, "membaca…", C.TEXT_DIM)

        def work():
            try:
                inst = self._registry.build(pid, values)
                if hasattr(inst, "models"):
                    items, key = [(m, m) for m in inst.models()], "model"
                elif hasattr(inst, "voices"):
                    items, key = list(inst.voices()), "voice_id"
                else:
                    self._list_ready.emit(pid, "", [], "__NONE__")
                    return
                self._list_ready.emit(pid, key, items, "")
            except Exception as e:
                self._list_ready.emit(
                    pid, "", [], f"{type(e).__name__}: {str(e)[:150]}"
                )

        threading.Thread(target=work, daemon=True, name=f"prov-list-{pid}").start()

    def _on_list_ready(self, pid: str, key: str, items: list, err: str) -> None:
        if err == "__NONE__":
            self._say(pid, "Tidak ada daftar untuk yang ini.", C.TEXT_DIM)
            return
        if err:
            self._say(pid, f"✕  {err}", C.RED)
            return
        entry = self._edits.get(pid, {}).get(key)
        if entry is None or not items:
            self._say(pid, f"✓  {len(items)} ditemukan." if items else "Tidak ada yang ditemukan.",
                      C.GREEN if items else C.TEXT_DIM)
            return
        box = entry[0]
        if isinstance(box, QComboBox):
            keep = self._combo_value(box)
            box.clear()
            for value, label in items:
                box.addItem(str(label), str(value))
            j = box.findData(keep)
            if j < 0 and keep:
                j = box.findText(keep)
            box.setCurrentIndex(j if j >= 0 else 0)
        else:
            self._say(pid, f"✓  {len(items)} tersedia: "
                           f"{', '.join(str(v) for v, _ in items[:8])}", C.GREEN)
            return
        self._say(pid, f"✓  {len(items)} tersedia — pilih satu di atas.", C.GREEN)

    def _install(self, pid: str) -> None:
        """Fetch a provider's optional dependency, off the Qt thread — pip takes
        tens of seconds and a frozen window looks like a crashed one."""
        import subprocess
        import sys as _sys
        import threading

        decl = self._registry.get_declaration(pid) or {}
        pkg = decl.get("install")
        if not pkg:
            return
        self._say(pid, f"memasang {pkg} — bisa memakan waktu semenit…", C.ACC2)

        def work():
            try:
                r = subprocess.run(
                    [_sys.executable, "-m", "pip", "install", pkg],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
                good = r.returncode == 0
                tail = r.stdout.decode("utf-8", "replace").strip().splitlines()
                msg = ("✓  terpasang — tutup dan buka lagi panel ini"
                       if good else (tail[-1][:150] if tail else "pip gagal"))
            except Exception as e:
                good, msg = False, f"{type(e).__name__}: {str(e)[:120]}"
            QTimer.singleShot(0, lambda: self._say(pid, msg,
                                                   C.GREEN if good else C.RED))

        threading.Thread(target=work, daemon=True).start()

    def _apply(self) -> None:
        from memory.config_manager import save_api_keys, save_providers

        gemini_key_changed = False
        if self._gemini_key_edit is not None:
            new_key = self._gemini_key_edit.text().strip()
            if new_key and new_key != self._gemini_key_initial:
                try:
                    save_api_keys(new_key)
                    self._gemini_key_initial = new_key
                    gemini_key_changed = True
                except Exception as e:
                    print(f"[Providers] Failed to save Gemini API key: {e}")

        # ONE write, not five. See save_providers for what the five cost.
        creds = {sid: self._values(sid) for sid in list(self._edits)}

        sidecar_first = self._sidecar_first
        fc = getattr(self, "_first_combo", None)
        if fc is not None:
            try:
                sidecar_first = fc.currentData() == "before"
            except RuntimeError:
                pass

        save_providers(
            mode=self._mode,
            pipeline={"stt": self._pipe.get("stt", ""),
                      "llm": self._pipe.get("llm", ""),
                      "tts": self._pipe.get("tts", "")},
            creds=creds,
            sidecar=self._sidecar,
            sidecar_first=sidecar_first,
            coding=self._coding,
        )

        # Providers are cached by configuration; a changed setting must not go
        # on being served by an object built from the old one.
        try:
            self._registry.reset()
        except Exception:
            pass

        self.hide()
        if gemini_key_changed or self._engine_fingerprint() != self._opened_engine:
            self.changed.emit()

    @staticmethod
    def _engine_fingerprint() -> str:
        """Everything the conversation engine is built from, as one string."""
        from memory.config_manager import (get_pipeline, get_provider_config,
                                           get_provider_mode)
        mode, pipe = get_provider_mode(), dict(get_pipeline())
        used = {sid: get_provider_config(sid) for sid in pipe.values() if sid} \
            if mode == "pipeline" else {}
        return json.dumps([mode, pipe, used], sort_keys=True, default=str)


# Mark 58: the HUD frame, as on every other pop-up (gui/overlays._framed).
from gui.overlays import _framed  # noqa: E402
_framed(ProvidersOverlay)
