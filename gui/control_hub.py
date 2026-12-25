"""gui/control_hub.py — Unified 10-node radial orbit Control Hub (matching image_ef6a1e.jpg).

Consolidates NEXUS CONTROL HUB (ATUR) and NEXUS QUICK CONTROLS (KONTROL) into a
single transparent radial orbit around the real LN / HOLO core:
  - 5 nodes LEFT  (Sistem & Akses):
      remote, pin, autostart (toggle), shortcut, brief (toggle)
  - 5 nodes RIGHT (AI, Perangkat & Koneksi):
      providers, customize, audio, whatsapp, ptt (toggle)
  - Smooth staggered outward reveal animation AND smooth inward retract close.
  - Clean hex-mesh + soft edge vignette (cached QPixmap rebuilt on resize only).
"""
from __future__ import annotations

import collections
import math
from typing import Callable, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from gui.style import hud_font
from gui.theme import C, qcol

_REVEAL_STAGGER = 0.055
_NODE_TRAVEL_DUR = 0.36
_CALLOUT_DUR = 0.24
_CLOSE_DUR = 0.24

_EMERALD = "#10E8B8"
_CYAN = "#00E5FF"
_TEAL = "#0B9A94"
_AMBER = "#FFB74D"
_DIM = "#4F6B75"

# 11 unified nodes: 5 LEFT (angles 128..232 deg) + 6 RIGHT (angles -55..+55 deg)
# Ordered carefully so callouts sit cleanly in two symmetric vertical columns.
_NODES: tuple[dict, ...] = (
    # RIGHT wing (top to bottom)
    {
        "key": "providers",
        "short": "MESIN\n& AI",
        "title": "Mesin & AI",
        "sub": "INTI • Model & API provider",
        "angle": -55.0,
        "toggle": False,
        "accent": _AMBER,
    },
    {
        "key": "customize",
        "short": "ATUR\nASISTEN",
        "title": "Sesuaikan Asisten",
        "sub": "PROFIL • Nama, suara & persona",
        "angle": -33.0,
        "toggle": False,
        "accent": _CYAN,
    },
    {
        "key": "plugin_settings",
        "short": "FOLDER\n& DRIVE",
        "title": "Pengaturan Plugin",
        "sub": "SIMPAN • Folder riset, Drive & plugin",
        "angle": -11.0,
        "toggle": False,
        "accent": _CYAN,
    },
    {
        "key": "audio",
        "short": "AUDIO\nMIC/SPK",
        "title": "Perangkat Audio",
        "sub": "PERANGKAT • Pilih mic & speaker",
        "angle": 11.0,
        "toggle": False,
        "accent": _EMERALD,
    },
    {
        "key": "whatsapp",
        "short": "WHATSAPP\n& QR",
        "title": "WhatsApp & QR",
        "sub": "KONEKSI • Kontrol, log & scan QR",
        "angle": 33.0,
        "toggle": False,
        "accent": _CYAN,
    },
    {
        "key": "ptt",
        "short": "TEKAN-\nBICARA",
        "title": "Tekan-Bicara",
        "sub": "SUARA • Mode push-to-talk",
        "angle": 55.0,
        "toggle": True,
        "accent": _EMERALD,
    },
    # LEFT wing (top to bottom)
    {
        "key": "remote",
        "short": "JARAK\nJAUH",
        "title": "Kendali Jarak Jauh",
        "sub": "AKSES • Kontrol dari HP/web",
        "angle": 232.0,
        "toggle": False,
        "accent": _CYAN,
    },
    {
        "key": "pin",
        "short": "KUNCI\nPIN",
        "title": "PIN Kunci Layar",
        "sub": "KEAMANAN • Atur PIN masuk",
        "angle": 206.0,
        "toggle": False,
        "accent": _EMERALD,
    },
    {
        "key": "autostart",
        "short": "MULAI\nOTOMATIS",
        "title": "Mulai Otomatis",
        "sub": "SISTEM • Aktif saat PC nyala",
        "angle": 180.0,
        "toggle": True,
        "accent": _EMERALD,
    },
    {
        "key": "shortcut",
        "short": "PINTASAN\nDESKTOP",
        "title": "Pintasan Desktop",
        "sub": "SISTEM • Buat ikon di Desktop",
        "angle": 154.0,
        "toggle": False,
        "accent": _CYAN,
    },
    {
        "key": "brief",
        "short": "RINGKASAN\nPAGI",
        "title": "Ringkasan Pagi",
        "sub": "HARIAN • Kabar & jadwal pagi",
        "angle": 128.0,
        "toggle": True,
        "accent": _EMERALD,
    },
)

_PARTICLES: tuple[tuple[float, float, float, float], ...] = tuple(
    (
        (i * 47.0) % 360.0,
        ((i * 53) % 100) / 100.0,
        0.10 + ((i * 29) % 10) * 0.015,
        1.2 + (i % 3) * 0.65,
    )
    for i in range(18)
)


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _ease_in_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t ** 3


class ControlHubOverlay(QWidget):
    """Unified 11-node radial orbit Control Hub surrounding the real LN / HOLO core."""

    action_triggered = pyqtSignal(str)
    wa_panel_requested = pyqtSignal()
    attach_requested = pyqtSignal()
    mic_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    chat_submitted = pyqtSignal(str)
    closed = pyqtSignal()

    def __init__(
        self,
        state_cb: Optional[Callable[[], dict[str, bool]]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._state_cb = state_cb

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setStyleSheet("background: transparent;")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._states: dict[str, bool] = {}
        self._hovered_idx = -1
        self._hovered_sys = False
        self._node_centers: list[tuple[QPointF, float, dict]] = []
        self._sys_card_rect = QRectF()

        self._cpu_hist: collections.deque[float] = collections.deque([0.0] * 26, maxlen=26)
        self._mem_hist: collections.deque[float] = collections.deque([0.0] * 26, maxlen=26)
        self._cpu_val = 0.0
        self._mem_val = 0.0
        self._wa_status = "MEMUAT"
        self._wa_detail = "Memeriksa WA…"
        self._telem_tick = 0.0

        self._phase = 0.0
        self._anim_t = 0.0
        self._closing = False
        self._close_t = 0.0
        self._bg_cache: Optional[QPixmap] = None
        self._bg_cache_size = (0, 0)

        self._timer = QTimer(self)
        self._timer.setInterval(24)
        self._timer.timeout.connect(self._tick)

        self._build_chrome()
        self._sample_telemetry()

    def _build_chrome(self) -> None:
        self._badge = QLabel("▸  NEXUS CONTROL HUB  •  11 PENGATURAN", self)
        self._badge.setFont(hud_font(8, QFont.Weight.Bold))
        self._badge.setStyleSheet(
            f"color: {_EMERALD}; background: rgba(2, 18, 28, 200); "
            f"border: 1px solid rgba(16, 232, 184, 130); border-radius: 12px; "
            f"padding: 5px 14px;"
        )

        self._close_btn = QPushButton("×  KEMBALI", self)
        self._close_btn.setFixedHeight(28)
        self._close_btn.setFont(hud_font(7, QFont.Weight.Bold))
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(2, 18, 28, 215); color: {C.TEXT}; "
            f"border: 1px solid rgba(255, 83, 112, 135); border-radius: 14px; padding: 0 14px; }}"
            f"QPushButton:hover {{ background: rgba(255, 83, 112, 48); color: #ffffff; }}"
        )
        self._close_btn.clicked.connect(self.start_close)

        # Bottom-center floating Chat Command Pill (same as Home Deck)
        self._chat_bar = QFrame(self)
        self._chat_bar.setFixedHeight(44)
        self._chat_bar.setStyleSheet(
            f"QFrame {{ background: rgba(3, 18, 28, 232); "
            f"border: 1px solid rgba(16, 232, 184, 165); border-radius: 22px; }}"
        )
        ch_lay = QHBoxLayout(self._chat_bar)
        ch_lay.setContentsMargins(7, 4, 7, 4)
        ch_lay.setSpacing(6)

        attach_btn = QPushButton("+")
        attach_btn.setFixedSize(30, 30)
        attach_btn.setFont(hud_font(13, QFont.Weight.Bold))
        attach_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        attach_btn.setToolTip("Lampirkan file atau folder")
        attach_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(0, 229, 255, 22); color: {_CYAN}; "
            f"border: 1px solid rgba(0, 229, 255, 115); border-radius: 15px; }}"
            f"QPushButton:hover {{ background: rgba(0, 229, 255, 55); border-color: {_CYAN}; }}"
        )
        attach_btn.clicked.connect(self.attach_requested.emit)
        ch_lay.addWidget(attach_btn)

        self._chat_input = QLineEdit()
        self._chat_input.setPlaceholderText("Tanya keahlian atau ketik perintah langsung…")
        self._chat_input.setFont(hud_font(9))
        self._chat_input.setStyleSheet(
            f"QLineEdit {{ background: transparent; border: none; color: {C.TEXT}; padding: 0 4px; }}"
        )
        self._chat_input.returnPressed.connect(self._submit_chat)
        ch_lay.addWidget(self._chat_input, 1)

        mic_btn = QPushButton("●")
        mic_btn.setFixedSize(26, 26)
        mic_btn.setFont(hud_font(9, QFont.Weight.Bold))
        mic_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        mic_btn.setToolTip("Bisukan / aktifkan mikrofon [F4]")
        mic_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(16, 232, 184, 34); color: {_EMERALD}; "
            f"border: 1px solid rgba(16, 232, 184, 150); border-radius: 6px; }}"
            f"QPushButton:hover {{ background: rgba(16, 232, 184, 80); }}"
        )
        mic_btn.clicked.connect(self.mic_requested.emit)
        ch_lay.addWidget(mic_btn)

        stop_btn = QPushButton("■")
        stop_btn.setFixedSize(26, 26)
        stop_btn.setFont(hud_font(8, QFont.Weight.Bold))
        stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        stop_btn.setToolTip("Hentikan asisten berbicara [ESC]")
        stop_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(255, 83, 112, 32); color: #FF5370; "
            f"border: 1px solid rgba(255, 83, 112, 150); border-radius: 6px; }}"
            f"QPushButton:hover {{ background: rgba(255, 83, 112, 80); }}"
        )
        stop_btn.clicked.connect(self.stop_requested.emit)
        ch_lay.addWidget(stop_btn)

        send_btn = QPushButton("KIRIM")
        send_btn.setFixedHeight(32)
        send_btn.setFont(hud_font(8, QFont.Weight.Bold))
        send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        send_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(16, 232, 184, 52); color: {_EMERALD}; "
            f"border: 1px solid {_EMERALD}; border-radius: 16px; padding: 0 16px; }}"
            f"QPushButton:hover {{ background: rgba(16, 232, 184, 96); color: #ffffff; }}"
        )
        send_btn.clicked.connect(self._submit_chat)
        ch_lay.addWidget(send_btn)

    def _submit_chat(self) -> None:
        text = self._chat_input.text().strip()
        if not text:
            return
        self._chat_input.clear()
        self.chat_submitted.emit(text)

    def _layout_chrome(self) -> None:
        w, h = self.width(), self.height()
        self._badge.adjustSize()
        self._badge.move(18, 14)
        self._close_btn.adjustSize()
        self._close_btn.move(max(18, w - self._close_btn.width() - 18), 12)
        show_cards = w >= 860
        max_chat_w = w - (442 if show_cards else 116)
        chat_w = min(560, max(280, max_chat_w))
        chat_y = h - 54
        self._chat_bar.setFixedWidth(chat_w)
        self._chat_bar.move((w - chat_w) // 2, chat_y)

    def refresh_states(self) -> None:
        if callable(self._state_cb):
            try:
                self._states = dict(self._state_cb() or {})
            except Exception:
                pass
        self.update()

    def start_open(self) -> None:
        self.refresh_states()
        self._closing = False
        self._close_t = 0.0
        self._anim_t = 0.0
        self._hovered_idx = -1
        self._layout_chrome()
        self.show()
        self.raise_()
        self.setFocus()
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def start_close(self) -> None:
        if self._closing or not self.isVisible():
            return
        self._closing = True
        self._close_t = 0.0
        if not self._timer.isActive():
            self._timer.start()

    def is_closing(self) -> bool:
        return self._closing

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.start_close()
            return
        super().keyPressEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._bg_cache = None
        self._layout_chrome()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _sample_telemetry(self) -> None:
        try:
            import psutil
            self._cpu_val = float(psutil.cpu_percent(interval=None))
            self._mem_val = float(psutil.virtual_memory().percent)
            self._cpu_hist.append(self._cpu_val)
            self._mem_hist.append(self._mem_val)
        except Exception:
            pass
        try:
            from core import bridge_manager
            snap = bridge_manager.manager().snapshot() or {}
            st = str(snap.get("status") or "BERHENTI").upper()
            if st == "BERJALAN":
                self._wa_status = "WA AKTIF"
                self._wa_detail = f"PID {snap.get('pid') or '-'}"
            elif "QR" in st:
                self._wa_status = "PERLU QR"
                self._wa_detail = "Klik scan QR"
            elif st == "ERROR":
                self._wa_status = "WA ERROR"
                self._wa_detail = "Cek jaringan"
            else:
                self._wa_status = "WA STANDBY"
                self._wa_detail = "Klik atur"
        except Exception:
            self._wa_status = "OFFLINE"
            self._wa_detail = "Bridge mati"

    def _tick(self) -> None:
        dt = 0.024
        self._phase += dt
        self._telem_tick += dt
        if self._telem_tick >= 1.5:
            self._telem_tick = 0.0
            self._sample_telemetry()
        if self._closing:
            self._close_t += dt
            if self._close_t >= _CLOSE_DUR:
                self._closing = False
                self._timer.stop()
                self.hide()
                self.closed.emit()
                return
        else:
            self._anim_t += dt
        self.update()

    def _ensure_bg_cache(self, w: int, h: int) -> QPixmap:
        if self._bg_cache is not None and self._bg_cache_size == (w, h):
            return self._bg_cache
        pm = QPixmap(max(1, w), max(1, h))
        pm.fill(QColor(0, 0, 0, 0))
        bp = QPainter(pm)
        bp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = w / 2.0, h / 2.0

        edge = QRadialGradient(cx, cy, max(w, h) * 0.65)
        edge.setColorAt(0.0, QColor(0, 0, 0, 0))
        edge.setColorAt(0.38, QColor(0, 0, 0, 0))
        edge.setColorAt(0.78, QColor(1, 12, 22, 118))
        edge.setColorAt(1.0, QColor(1, 8, 14, 198))
        bp.fillRect(0, 0, w, h, edge)

        hex_r = 28.0
        dx = hex_r * 1.5
        dy = hex_r * math.sqrt(3.0)
        bp.setPen(QPen(qcol(_TEAL, 20), 0.8))
        bp.setBrush(Qt.BrushStyle.NoBrush)
        for c in range(int(w / dx) + 2):
            hx = c * dx
            for r in range(int(h / dy) + 2):
                hy = r * dy + (dy / 2.0 if c % 2 else 0.0)
                dist = math.hypot((hx - cx) / max(1.0, w * 0.45), (hy - cy) / max(1.0, h * 0.45))
                if dist < 0.44:
                    continue
                path = QPainterPath()
                for k in range(6):
                    a = math.radians(k * 60)
                    px = hx + math.cos(a) * hex_r
                    py = hy + math.sin(a) * hex_r
                    path.moveTo(px, py) if k == 0 else path.lineTo(px, py)
                path.closeSubpath()
                bp.drawPath(path)

        bp.end()
        self._bg_cache = pm
        self._bg_cache_size = (w, h)
        return pm

    def mouseMoveEvent(self, event) -> None:
        if self._closing:
            return
        pos = event.position()
        hit = -1
        for i, (center, radius, _node) in enumerate(self._node_centers):
            if math.hypot(pos.x() - center.x(), pos.y() - center.y()) <= radius + 10:
                hit = i
                break
        sys_hov = self._sys_card_rect.isValid() and self._sys_card_rect.contains(pos)
        if hit != self._hovered_idx or sys_hov != self._hovered_sys:
            self._hovered_idx = hit
            self._hovered_sys = sys_hov
            self.setCursor(
                Qt.CursorShape.PointingHandCursor if (hit >= 0 or sys_hov) else Qt.CursorShape.ArrowCursor
            )
            self.update()

    def mousePressEvent(self, event) -> None:
        if self._closing or event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        if self._sys_card_rect.isValid() and self._sys_card_rect.contains(pos):
            self.wa_panel_requested.emit()
            return
        for _center, radius, node in self._node_centers:
            if math.hypot(pos.x() - _center.x(), pos.y() - _center.y()) <= radius + 10:
                key = node["key"]
                self.action_triggered.emit(key)
                if node["toggle"]:
                    QTimer.singleShot(80, self.refresh_states)
                return
        # Click on empty space smoothly retracts back to Home Deck
        self.start_close()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        cx = w / 2.0
        # Match HudCanvas._band() + LogoCore.core_geometry() so the LN logo sits
        # dead-center inside the Control Hub orbital arcs.
        fw = min(w, h)
        sy = min(h / 2.0 + fw * 0.40, h - 84.0)
        band_t = 30.0
        band_h = max(60.0, sy - 14.0 - band_t)
        logo_avail = max(80.0, band_h - 16.0)
        cy = band_t + logo_avail / 2.0 + 4.0

        close_factor = 1.0 - _ease_in_cubic(self._close_t / _CLOSE_DUR) if self._closing else 1.0
        p.setOpacity(max(0.0, min(1.0, close_factor)))
        p.drawPixmap(0, 0, self._ensure_bg_cache(int(w), int(h)))

        top_clear = max(64.0, cy - 62.0)
        bot_clear = max(64.0, (sy - 14.0) - cy)
        half_v = min(top_clear, bot_clear)

        orbit_rx = max(140.0, min(w * 0.245, 290.0))
        orbit_ry = max(86.0, min(half_v * 0.92, 212.0))
        safe_rx = max(92.0, min(orbit_rx * 0.50, 152.0))
        safe_ry = max(68.0, min(orbit_ry * 0.60, 132.0))

        # Rotating subtle orbital arcs outside the real LN / HOLO core
        deg = self._phase * 24.0
        p.setBrush(Qt.BrushStyle.NoBrush)
        for dx, dy, col, width, span, starts, mult in (
            (10.0, 8.0, _CYAN, 1.5, 58, (20, 140, 260), 1.0),
            (22.0, 16.0, _EMERALD, 1.0, 72, (65, 245), -0.65),
        ):
            p.setPen(QPen(qcol(col, 118), width))
            rx_a, ry_a = safe_rx + dx, safe_ry + dy
            for st in starts:
                p.drawArc(
                    QRectF(cx - rx_a, cy - ry_a, rx_a * 2, ry_a * 2),
                    int((st + deg * mult) * 16),
                    span * 16,
                )

        # Floating ambient motes
        p.setPen(Qt.PenStyle.NoPen)
        for ang_deg, p_off, p_spd, p_r in _PARTICLES:
            life = (self._phase * p_spd + p_off) % 1.0
            rad = math.radians(ang_deg + self._phase * 4.0)
            px = cx + math.cos(rad) * (safe_rx + 18.0 + life * 120.0)
            py = cy + math.sin(rad) * (safe_ry + 14.0 + life * 85.0)
            alpha = int(90 * math.sin(life * math.pi))
            p.setBrush(qcol(_CYAN if p_r > 1.7 else _EMERALD, alpha))
            p.drawEllipse(QPointF(px, py), p_r, p_r)

        # Outer subtle dashed orbit ring
        p.setPen(QPen(qcol(_TEAL, 82), 1.0, Qt.PenStyle.DashLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), orbit_rx, orbit_ry)

        self._node_centers.clear()

        for i, node in enumerate(_NODES):
            if self._closing:
                move_p = close_factor
                callout_p = max(0.0, (close_factor - 0.35) / 0.65)
            else:
                local_t = self._anim_t - (i % 5) * _REVEAL_STAGGER
                if local_t <= 0.0:
                    continue
                move_p = _ease_out_cubic(local_t / _NODE_TRAVEL_DUR)
                callout_p = _ease_out_cubic((local_t - _NODE_TRAVEL_DUR * 0.72) / _CALLOUT_DUR)

            angle = math.radians(node["angle"])
            cos_a, sin_a = math.cos(angle), math.sin(angle)
            bx0 = cx + cos_a * (safe_rx + 6.0)
            by0 = cy + sin_a * (safe_ry + 6.0)
            tx = cx + cos_a * orbit_rx
            ty = cy + sin_a * orbit_ry
            nx = bx0 + (tx - bx0) * move_p
            ny = by0 + (ty - by0) * move_p

            is_hov = (i == self._hovered_idx)
            node_r = 33.0 + (3.5 if is_hov else 0.0)
            is_toggle = bool(node["toggle"])
            is_on = bool(self._states.get(node["key"], False)) if is_toggle else True
            col_hex = node["accent"] if is_on else _DIM
            status_tag = ("AKTIF" if is_on else "NONAKTIF") if is_toggle else ""

            # Double-glow radial beam
            p.setPen(QPen(qcol(col_hex, int((82 if is_hov else 38) * move_p)),
                          5.6 if is_hov else 3.4))
            p.drawLine(QPointF(bx0, by0), QPointF(nx, ny))
            p.setPen(QPen(qcol(col_hex, int((235 if is_hov else 138) * move_p)),
                          2.0 if is_hov else 1.25))
            p.drawLine(QPointF(bx0, by0), QPointF(nx, ny))

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qcol(col_hex, int(210 * move_p)))
            p.drawEllipse(QPointF(bx0, by0), 2.4, 2.4)

            # Node halo + circle
            glow = QRadialGradient(nx, ny, node_r * 1.88)
            glow.setColorAt(0.0, qcol(col_hex, int((136 if is_hov else 82) * move_p)))
            glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(QBrush(glow))
            p.drawEllipse(QPointF(nx, ny), node_r * 1.88, node_r * 1.88)

            p.setBrush(QColor(3, 21, 30, int(236 * move_p)))
            pen_style = Qt.PenStyle.SolidLine if is_on else Qt.PenStyle.DashLine
            p.setPen(QPen(qcol(col_hex, int((255 if is_hov else 220) * move_p)),
                          2.2 if is_hov else 1.5, pen_style))
            p.drawEllipse(QPointF(nx, ny), node_r, node_r)

            p.setPen(QPen(qcol(col_hex, int(105 * move_p)), 1.0))
            p.drawEllipse(QPointF(nx, ny), node_r - 5.0, node_r - 5.0)
            if is_on:
                arc_deg = (self._phase * 40.0 + i * 37.0) % 360.0
                p.setPen(QPen(qcol(col_hex, int(205 * move_p)), 1.7))
                nr_a = node_r + 3.8
                p.drawArc(
                    QRectF(nx - nr_a, ny - nr_a, nr_a * 2, nr_a * 2),
                    int(arc_deg * 16),
                    72 * 16,
                )

            p.setPen(qcol(C.TEXT if is_on or is_hov else "#95ADB6", int(255 * move_p)))
            p.setFont(hud_font(6, QFont.Weight.Bold))
            p.drawText(
                QRectF(nx - node_r + 4, ny - 15, (node_r - 4) * 2, 30),
                Qt.AlignmentFlag.AlignCenter,
                node["short"],
            )

            if status_tag:
                p.setPen(qcol(_EMERALD if is_on else _DIM, int(235 * move_p)))
                p.setFont(hud_font(5, QFont.Weight.Bold))
                p.drawText(QRectF(nx - 26, ny + 14, 52, 12), Qt.AlignmentFlag.AlignCenter, status_tag)

            if callout_p > 0.01:
                side = 1.0 if cos_a >= 0.0 else -1.0
                lx0 = nx + side * node_r
                ly0 = ny
                edge_pad = 14.0
                avail = (w - edge_pad - lx0) if side > 0 else (lx0 - edge_pad)
                seg1 = min(14.0, max(5.0, avail * 0.08)) * callout_p
                seg2 = min(32.0, max(10.0, avail * 0.16)) * callout_p
                lx1 = lx0 + side * seg1
                ly1 = ly0 + (-6.0 if sin_a < 0 else (6.0 if sin_a > 0 else 0.0)) * callout_p
                lx2 = lx1 + side * seg2
                p.setPen(QPen(qcol(col_hex, int(195 * callout_p)), 1.3))
                p.drawLine(QPointF(lx0, ly0), QPointF(lx1, ly1))
                p.drawLine(QPointF(lx1, ly1), QPointF(lx2, ly1))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(qcol(col_hex, int(235 * callout_p)))
                p.drawEllipse(QPointF(lx2, ly1), 2.5, 2.5)

                rem_w = (w - edge_pad - (lx2 + 6.0)) if side > 0 else ((lx2 - 6.0) - edge_pad)
                text_w = max(84.0, min(184.0, rem_w))
                tx_rect = QRectF(
                    lx2 + 6.0 if side > 0 else max(edge_pad, lx2 - text_w - 6.0),
                    ly1 - 15.0,
                    text_w,
                    34.0,
                )
                align = Qt.AlignmentFlag.AlignLeft if side > 0 else Qt.AlignmentFlag.AlignRight
                p.setPen(qcol(C.TEXT, int(250 * callout_p)))
                p.setFont(hud_font(7 if w < 900 else 8, QFont.Weight.Bold))
                p.drawText(tx_rect, align | Qt.AlignmentFlag.AlignTop, node["title"])
                p.setPen(qcol(col_hex, int(218 * callout_p)))
                p.setFont(hud_font(6, QFont.Weight.DemiBold))
                sub_txt = node["sub"]
                if is_toggle:
                    sub_txt = f"{'ON' if is_on else 'OFF'} • {sub_txt}"
                p.drawText(
                    tx_rect.adjusted(0, 14, 0, 0),
                    align | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
                    sub_txt,
                )

            if not self._closing and move_p > 0.65:
                self._node_centers.append((QPointF(nx, ny), node_r, node))

        self._paint_corner_cards(p, w, h)
        p.end()

    def _paint_corner_cards(self, p: QPainter, w: float, h: float) -> None:
        if w < 860:
            self._sys_card_rect = QRectF()
            return

        card_w, card_h = 166.0, 64.0
        y = h - card_h - 10.0

        # 1) Bottom-left: SISTEM + WA Bridge status indicator (clickable)
        sr_l = QRectF(14.0, y, card_w, card_h)
        self._sys_card_rect = sr_l
        if self._wa_status == "WA AKTIF":
            sc = _EMERALD
        elif self._wa_status == "PERLU QR":
            sc = _AMBER
        elif self._wa_status == "WA ERROR":
            sc = "#FF5370"
        else:
            sc = _DIM

        p.setBrush(QColor(2, 18, 28, 224 if self._hovered_sys else 206))
        p.setPen(QPen(qcol(sc if self._hovered_sys else _TEAL, 200 if self._hovered_sys else 120), 1.2))
        p.drawRoundedRect(sr_l, 9.0, 9.0)

        p.setPen(qcol(_CYAN, 210))
        p.setFont(hud_font(6, QFont.Weight.Bold))
        p.drawText(QRectF(sr_l.x() + 10, sr_l.y() + 7, 72, 14), Qt.AlignmentFlag.AlignLeft, "SISTEM")
        p.setPen(qcol(sc, 230))
        p.drawText(QRectF(sr_l.right() - 82, sr_l.y() + 7, 72, 14), Qt.AlignmentFlag.AlignRight, self._wa_status)

        gr = QRectF(sr_l.x() + 10, sr_l.y() + 24, 30, 30)
        p.setPen(QPen(qcol(_TEAL, 65), 3.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(gr)
        p.setPen(QPen(qcol(_EMERALD, 235), 3.0))
        p.drawArc(gr, 90 * 16, int(-360.0 * max(0.0, min(100.0, self._cpu_val)) / 100.0 * 16))
        p.setPen(qcol(C.TEXT, 240))
        p.setFont(hud_font(6, QFont.Weight.Bold))
        p.drawText(gr, Qt.AlignmentFlag.AlignCenter, f"{self._cpu_val:.0f}")

        bx = sr_l.x() + 48
        bw = card_w - 58
        p.setPen(qcol(C.TEXT_DIM, 220))
        p.setFont(hud_font(6))
        p.drawText(QRectF(bx, sr_l.y() + 22, bw, 12), Qt.AlignmentFlag.AlignLeft, f"MEM  {self._mem_val:.0f}%")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qcol(_TEAL, 55))
        p.drawRoundedRect(QRectF(bx, sr_l.y() + 35, bw, 4.5), 2.0, 2.0)
        p.setBrush(qcol(_CYAN, 220))
        p.drawRoundedRect(QRectF(bx, sr_l.y() + 35, bw * max(0.0, min(100.0, self._mem_val)) / 100.0, 4.5), 2.0, 2.0)

        pulse = 0.65 + 0.35 * math.sin(self._phase * 3.8)
        p.setBrush(qcol(sc, int(245 * pulse)))
        p.drawEllipse(QPointF(bx + 4, sr_l.y() + 49), 3.0, 3.0)
        p.setPen(qcol(sc, 215))
        p.setFont(hud_font(6))
        p.drawText(QRectF(bx + 11, sr_l.y() + 42, bw - 11, 14), Qt.AlignmentFlag.AlignLeft, self._wa_detail)

        # 2) Bottom-right: Live CPU / Memori dual sparkline card
        sr_r = QRectF(w - card_w - 14.0, y, card_w, card_h)
        p.setBrush(QColor(2, 18, 28, 206))
        p.setPen(QPen(qcol(_TEAL, 120), 1.2))
        p.drawRoundedRect(sr_r, 9.0, 9.0)

        p.setPen(qcol(_CYAN, 210))
        p.setFont(hud_font(6, QFont.Weight.Bold))
        p.drawText(QRectF(sr_r.x() + 10, sr_r.y() + 7, 82, 14), Qt.AlignmentFlag.AlignLeft, "CPU / MEMORI")
        p.setPen(qcol(_EMERALD, 240))
        p.drawText(QRectF(sr_r.right() - 74, sr_r.y() + 7, 32, 14), Qt.AlignmentFlag.AlignRight, f"{self._cpu_val:.0f}%")
        p.setPen(qcol(_CYAN, 240))
        p.drawText(QRectF(sr_r.right() - 40, sr_r.y() + 7, 32, 14), Qt.AlignmentFlag.AlignRight, f"{self._mem_val:.0f}%")

        plot = QRectF(sr_r.x() + 10, sr_r.y() + 24, card_w - 20, card_h - 33)
        p.setPen(QPen(qcol(_TEAL, 45), 0.7))
        p.drawLine(QPointF(plot.left(), plot.center().y()), QPointF(plot.right(), plot.center().y()))
        p.drawLine(QPointF(plot.left(), plot.bottom()), QPointF(plot.right(), plot.bottom()))

        def _draw_spark(vals, color_hex: str) -> None:
            pts = list(vals)
            if len(pts) < 2:
                return
            step = plot.width() / max(1, len(pts) - 1)
            line = QPainterPath()
            area = QPainterPath()
            for i, v in enumerate(pts):
                px = plot.left() + i * step
                py = plot.bottom() - max(0.0, min(100.0, v)) / 100.0 * plot.height()
                if i == 0:
                    line.moveTo(px, py)
                    area.moveTo(px, plot.bottom())
                    area.lineTo(px, py)
                else:
                    line.lineTo(px, py)
                    area.lineTo(px, py)
            area.lineTo(plot.right(), plot.bottom())
            area.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qcol(color_hex, 36))
            p.drawPath(area)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(qcol(color_hex, 225), 1.5))
            p.drawPath(line)

        _draw_spark(self._mem_hist, _CYAN)
        _draw_spark(self._cpu_hist, _EMERALD)
