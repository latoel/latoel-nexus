"""gui/skill_map.py — Unified Home Deck (matching desain Nexus.jpg).

The single primary screen orbiting the REAL HOLO avatar / LN core:
  - Ultra-clean open top canvas (no cluttered search bar or extra buttons).
  - Cached hex-mesh + soft edge vignette (rebuilt only on resize -> low CPU).
  - Double-glow radial beams starting cleanly outside the avatar targeting ring.
  - Auto Slide 1 / Slide 2 pagination (up to 8 skills per slide) via < and >.
  - Bottom-center floating pill chat bar with:
        [ < ]  ( +  Tanya keahlian atau ketik perintah…  [Mic] [Stop] [KIRIM] )  [ > ]
  - Two live mini corner cards:
      * Bottom-left : SISTEM (CPU / MEM / WA Bridge status dot; clickable).
      * Bottom-right: Real-time CPU & Memori dual sparkline chart.
"""
from __future__ import annotations

import collections
import json
import math
import time
from pathlib import Path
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
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from gui.style import hud_font
from gui.theme import C, qcol

_CUSTOM_SKILLS_PATH = Path(__file__).resolve().parent.parent / "config" / "custom_skills.json"


def _load_custom_skills() -> list[dict]:
    if not _CUSTOM_SKILLS_PATH.is_file():
        return []
    try:
        data = json.loads(_CUSTOM_SKILLS_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [d for d in data if isinstance(d, dict) and d.get("title")]
    except Exception:
        pass
    return []


def _save_custom_skills(items: list[dict]) -> None:
    _CUSTOM_SKILLS_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CUSTOM_SKILLS_PATH.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _make_short_label(title: str, custom_short: str = "") -> str:
    txt = str(custom_short or "").strip().upper()
    if txt:
        parts = txt.replace("\n", " ").split()
        return "\n".join(parts[:2])[:18]
    words = [w.upper() for w in str(title or "").split() if w]
    if not words:
        return "KUSTOM"
    if len(words) == 1:
        return words[0][:10]
    return f"{words[0][:9]}\n{words[1][:9]}"


class _CustomSkillDialog(QDialog):
    """Compact Cyber Glass dialog to create/edit a custom skill shortcut."""

    import_plugin_requested = pyqtSignal()

    def __init__(self, existing: Optional[dict] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._existing = dict(existing or {})
        is_edit = bool(self._existing.get("name"))
        self.setWindowTitle("Edit Keahlian Kustom" if is_edit else "Tambah Keahlian Sendiri")
        self.setFixedWidth(440)
        self.setStyleSheet(
            f"QDialog {{ background: rgba(2, 14, 24, 248); color: {C.TEXT}; "
            f"border: 1px solid {_CYAN}; border-radius: 12px; }}"
            f"QLabel {{ color: {C.TEXT_DIM}; background: transparent; border: none; }}"
            f"QLineEdit, QTextEdit {{ background: rgba(4, 22, 34, 220); color: {C.TEXT}; "
            f"border: 1px solid rgba(0, 229, 255, 95); border-radius: 6px; padding: 6px 8px; }}"
            f"QLineEdit:focus, QTextEdit:focus {{ border-color: {_EMERALD}; }}"
        )

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 16)
        lay.setSpacing(8)

        hdr = QLabel("▸  EDIT PINTASAN KEAHLIAN" if is_edit else "▸  TAMBAH PINTASAN KEAHLIAN")
        hdr.setFont(hud_font(10, QFont.Weight.Bold))
        hdr.setStyleSheet(f"color: {_EMERALD};")
        lay.addWidget(hdr)

        sub = QLabel("Buat tombol pintasan perintah pribadi tanpa koding. Langsung muncul di orbit.")
        sub.setFont(hud_font(7))
        sub.setWordWrap(True)
        lay.addWidget(sub)

        lbl_name = QLabel("NAMA KEAHLIAN")
        lbl_name.setFont(hud_font(7, QFont.Weight.Bold))
        lay.addWidget(lbl_name)
        self.in_title = QLineEdit(str(self._existing.get("title") or ""))
        self.in_title.setPlaceholderText("Mis. Rekap WA Harian")
        self.in_title.setFont(hud_font(9))
        lay.addWidget(self.in_title)

        row2 = QHBoxLayout()
        row2.setSpacing(10)
        col_s = QVBoxLayout()
        col_s.setSpacing(3)
        ls = QLabel("LABEL BULAT (OPSIONAL)")
        ls.setFont(hud_font(6, QFont.Weight.Bold))
        col_s.addWidget(ls)
        self.in_short = QLineEdit(str(self._existing.get("short") or "").replace("\n", " "))
        self.in_short.setPlaceholderText("Mis. REKAP WA")
        self.in_short.setFont(hud_font(8))
        col_s.addWidget(self.in_short)
        row2.addLayout(col_s, 1)

        col_b = QVBoxLayout()
        col_b.setSpacing(3)
        lb = QLabel("KETERANGAN SINGKAT")
        lb.setFont(hud_font(6, QFont.Weight.Bold))
        col_b.addWidget(lb)
        self.in_benefit = QLineEdit(str(self._existing.get("benefit") or ""))
        self.in_benefit.setPlaceholderText("Mis. Ringkas grup kantor")
        self.in_benefit.setFont(hud_font(8))
        col_b.addWidget(self.in_benefit)
        row2.addLayout(col_b, 1)
        lay.addLayout(row2)

        lbl_p = QLabel("PERINTAH / PROMPT OTOMATIS")
        lbl_p.setFont(hud_font(7, QFont.Weight.Bold))
        lay.addWidget(lbl_p)
        self.in_prompt = QTextEdit(str(self._existing.get("prompt") or ""))
        self.in_prompt.setPlaceholderText(
            "Contoh: Baca pesan WhatsApp terbaru dari grup kantor lalu rangkum 3 poin penting."
        )
        self.in_prompt.setFont(hud_font(8))
        self.in_prompt.setFixedHeight(92)
        lay.addWidget(self.in_prompt)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_save = QPushButton("SIMPAN")
        btn_save.setFixedHeight(32)
        btn_save.setFont(hud_font(8, QFont.Weight.Bold))
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setStyleSheet(
            f"QPushButton {{ background: rgba(16, 232, 184, 52); color: {_EMERALD}; "
            f"border: 1px solid {_EMERALD}; border-radius: 6px; padding: 0 16px; }}"
            f"QPushButton:hover {{ background: {_EMERALD}; color: #021018; }}"
        )
        btn_save.clicked.connect(self._on_save)

        btn_cancel = QPushButton("BATAL")
        btn_cancel.setFixedHeight(32)
        btn_cancel.setFont(hud_font(8, QFont.Weight.Bold))
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {C.TEXT_DIM}; "
            f"border: 1px solid rgba(79,107,117,120); border-radius: 6px; padding: 0 14px; }}"
            f"QPushButton:hover {{ color: {C.TEXT}; border-color: {_CYAN}; }}"
        )
        btn_cancel.clicked.connect(self.reject)

        btn_row.addWidget(btn_save, 1)
        btn_row.addWidget(btn_cancel)
        lay.addLayout(btn_row)

        if not is_edit:
            imp_btn = QPushButton("Pasang paket plugin .lxp / .zip…")
            imp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            imp_btn.setFont(hud_font(7))
            imp_btn.setStyleSheet(
                f"QPushButton {{ background: transparent; border: none; color: {_CYAN}; "
                f"text-align: center; padding-top: 2px; }}"
                f"QPushButton:hover {{ color: #ffffff; }}"
            )
            imp_btn.clicked.connect(self._on_import)
            lay.addWidget(imp_btn)

    def _on_import(self) -> None:
        self.import_plugin_requested.emit()
        self.reject()

    def _on_save(self) -> None:
        title = self.in_title.text().strip()
        prompt = self.in_prompt.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Data Belum Lengkap", "Nama keahlian wajib diisi.")
            return
        if not prompt:
            QMessageBox.warning(self, "Data Belum Lengkap", "Perintah / prompt otomatis wajib diisi.")
            return
        self.accept()

    def result_item(self) -> dict:
        title = self.in_title.text().strip()
        raw_short = self.in_short.text().strip()
        benefit = self.in_benefit.text().strip() or "KUSTOM • Pintasan perintah"
        if "•" not in benefit:
            benefit = f"KUSTOM • {benefit}"
        prompt = self.in_prompt.toPlainText().strip()
        item_id = str(self._existing.get("name") or f"custom_{int(time.time() * 1000)}")
        return {
            "name": item_id,
            "short": _make_short_label(title, raw_short),
            "title": title,
            "benefit": benefit,
            "prompt": prompt,
            "description": prompt,
            "source": "custom",
            "builtin": False,
            "enabled": True,
            "valid": True,
            "plan": "free",
        }

_PAGE_SIZE = 8
_REVEAL_STAGGER = 0.08
_NODE_TRAVEL_DUR = 0.38
_CALLOUT_DUR = 0.28

_EMERALD = "#10E8B8"
_CYAN = "#00E5FF"
_TEAL = "#0B9A94"
_AMBER = "#FFB74D"
_RED = "#FF5370"
_DIM = "#4F6B75"

_FRIENDLY_META: dict[str, tuple[str, str, str]] = {
    "baca_youtube": (
        "RINGKAS\nYOUTUBE",
        "Ringkas YouTube",
        "VIDEO • Rangkum isi video",
    ),
    "buat_laporan_word": (
        "BUAT\nWORD",
        "Buat Laporan Word",
        "DOKUMEN • Bikin file Word",
    ),
    "deep_research": (
        "PENELITIAN",
        "Penelitian",
        "RISET • Cari info lengkap",
    ),
    "document_review": (
        "CEK\nDOKUMEN",
        "Cek Dokumen",
        "DOKUMEN • Baca & rangkum isi",
    ),
    "drive_link_manager": (
        "GOOGLE\nDRIVE",
        "Google Drive",
        "CLOUD • Simpan & cari file",
    ),
    "excel_writer": (
        "BUAT\nEXCEL",
        "Buat Excel",
        "DATA • Tabel & rumus otomatis",
    ),
    "pencari_isi_dokumen": (
        "CARI ISI\nFILE",
        "Cari Isi File",
        "DOKUMEN • Cari kata di file",
    ),
    "pindai_dokumen": (
        "SCAN\nFOTO",
        "Scan Dokumen",
        "SCAN • Ambil teks dari foto",
    ),
    "whatsapp": (
        "WHATSAPP",
        "WhatsApp",
        "PESAN • Baca & kirim WA",
    ),
    # ── Fitur Harian (8) ─────────────────────────────────────────────────────
    "kamera_visual": (
        "KAMERA &\nLAYAR",
        "Kamera & Layar",
        "LIHAT • Baca layar & kamera",
    ),
    "musik_youtube": (
        "PUTAR\nYOUTUBE",
        "Putar YouTube",
        "HIBURAN • Lagu & video YT",
    ),
    "pemutar_media": (
        "PUTAR\nMUSIK",
        "Putar Musik",
        "HIBURAN • Audio & video PC",
    ),
    "cari_web": (
        "CARI DI\nINTERNET",
        "Cari di Internet",
        "INFO • Berita & data terbaru",
    ),
    "info_cuaca": (
        "CEK\nCUACA",
        "Cek Cuaca",
        "HARIAN • Prakiraan cuaca",
    ),
    "pengingat": (
        "PENGINGAT",
        "Pengingat",
        "JADWAL • Alarm & agenda",
    ),
    "rutinitas": (
        "KEGIATAN\nHARIAN",
        "Kegiatan Otomatis",
        "HARIAN • Jalan otomatis",
    ),
    "kontrol_pc": (
        "ATUR\nKOMPUTER",
        "Atur Komputer",
        "PC • Suara, Wi-Fi & aplikasi",
    ),
    # ── File, Internet & Kerja (8) ───────────────────────────────────────────
    "kelola_file": (
        "RAPIKAN\nFILE",
        "Rapikan File",
        "FILE • Cari & pindah folder",
    ),
    "olah_lampiran": (
        "BACA\nLAMPIRAN",
        "Baca Lampiran",
        "FILE • Cek isi file kiriman",
    ),
    "kendali_browser": (
        "BUKA\nSITUS",
        "Buka Situs Web",
        "WEB • Buka & klik halaman",
    ),
    "atur_jendela": (
        "ATUR\nLAYAR",
        "Atur Jendela",
        "PC • Rapikan jendela app",
    ),
    "bantuan_koding": (
        "BANTU\nKODE",
        "Bantu Buat Kode",
        "KERJA • Tulis & cek kode",
    ),
    "agen_dev": (
        "BUAT\nAPLIKASI",
        "Buat Aplikasi",
        "KERJA • Rancang proyek baru",
    ),
    "status_sistem": (
        "KONDISI\nPC",
        "Kondisi Komputer",
        "PC • Cek kecepatan & memori",
    ),
}

_CORE_DAILY_NODES: tuple[dict, ...] = (
    {
        "name": "kamera_visual",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Melihat dan menganalisis tampilan layar PC atau kamera webcam secara langsung untuk membantu membaca dokumen, objek, atau kondisi di layar.",
    },
    {
        "name": "musik_youtube",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Mencari dan memutar musik, video, atau playlist langsung dari YouTube beserta kontrol pemutaran dasar.",
    },
    {
        "name": "pemutar_media",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Memutar dan mengontrol file audio atau video lokal di komputer (play, pause, lanjut, dan volume).",
    },
    {
        "name": "cari_web",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Mencari informasi terbaru, berita, referensi, dan fakta langsung dari internet secara real-time.",
    },
    {
        "name": "info_cuaca",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Menampilkan kondisi cuaca terkini dan prakiraan untuk lokasi Anda atau kota mana pun.",
    },
    {
        "name": "pengingat",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Membuat, menampilkan, dan menghapus pengingat atau agenda penting sesuai waktu yang diminta.",
    },
    {
        "name": "rutinitas",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Menjalankan dan mengatur rangkaian aksi otomatis harian agar pekerjaan berulang lebih cepat.",
    },
    {
        "name": "kontrol_pc",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Mengatur volume, kecerahan layar, Wi-Fi, Bluetooth, mode gelap, serta membuka atau menutup aplikasi Windows.",
    },
)

_CORE_PRO_NODES: tuple[dict, ...] = (
    {
        "name": "kelola_file",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Mencari, membuka, menyalin, memindahkan, mengganti nama, dan merapikan file atau folder di komputer.",
    },
    {
        "name": "olah_lampiran",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Membaca, mengekstrak, dan merangkum isi file yang dilampirkan langsung ke percakapan.",
    },
    {
        "name": "kendali_browser",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Membuka URL, mengelola tab, menavigasi halaman, dan membantu mengisi formulir di browser.",
    },
    {
        "name": "atur_jendela",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Mengatur posisi dan ukuran jendela aplikasi Windows (maximize, minimize, split, atau pindah fokus).",
    },
    {
        "name": "bantuan_koding",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Membantu menulis, menjelaskan, meninjau, dan memperbaiki potongan kode secara cepat.",
    },
    {
        "name": "agen_dev",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Merencanakan, membangun, dan menguji proyek kode atau skrip aplikasi secara otomatis.",
    },
    {
        "name": "status_sistem",
        "source": "core",
        "builtin": True,
        "enabled": True,
        "valid": True,
        "plan": "free",
        "description": "Memeriksa penggunaan CPU, RAM, suhu perangkat, penyimpanan, dan status koneksi jaringan.",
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


def _pretty_name(raw: str) -> str:
    special = {
        "youtube": "YouTube", "whatsapp": "WhatsApp", "word": "Word",
        "excel": "Excel", "pdf": "PDF", "ocr": "OCR", "ai": "AI",
        "url": "URL", "qr": "QR", "wa": "WA", "drive": "Drive",
    }
    parts = [w for w in str(raw or "").replace("-", "_").split("_") if w]
    return " ".join(special.get(w.lower(), w.capitalize()) for w in parts) or str(raw)


def _node_labels(node: dict) -> tuple[str, str, str]:
    raw_name = str(node.get("name") or "").strip().lower()
    if raw_name in _FRIENDLY_META:
        short, full, benefit = _FRIENDLY_META[raw_name]
        if node.get("source") == "user":
            benefit = (node.get("category") or "PLUGIN USER").upper()
        return short, full, benefit

    full = _pretty_name(raw_name)
    words = full.upper().split()
    if len(words) == 1:
        short = words[0][:10]
    else:
        short = f"{words[0][:9]}\n{words[1][:9]}"
    cat = str(node.get("category") or "").strip()
    if cat:
        benefit = cat.upper()
    elif node.get("source") == "user":
        benefit = "PLUGIN TAMBAHAN"
    else:
        benefit = "KEAHLIAN AKTIF"
    return short, full, benefit


def _plan_meta(plan: str) -> tuple[str, str]:
    return {
        "free": ("GRATIS", _DIM),
        "trial": ("TRIAL", _AMBER),
        "pro": ("PRO", _CYAN),
        "business": ("BISNIS", _EMERALD),
        "enterprise": ("ENT", _AMBER),
    }.get(str(plan or "free").lower(), ("GRATIS", _DIM))


class SkillMapOverlay(QWidget):
    """Single unified Home Deck orbiting the REAL HOLO avatar."""

    closed = pyqtSignal()
    settings_requested = pyqtSignal()
    plugin_manager_requested = pyqtSignal()
    wa_qr_requested = pyqtSignal()
    wa_panel_requested = pyqtSignal()
    attach_requested = pyqtSignal()
    mic_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    chat_submitted = pyqtSignal(str)
    state_changed = pyqtSignal()

    def __init__(
        self,
        plugins_cb: Optional[Callable[[], list[dict]]] = None,
        reload_cb: Optional[Callable[[], list[dict]]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._plugins_cb = plugins_cb
        self._reload_cb = reload_cb

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setStyleSheet("background: transparent;")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._all_nodes: list[dict] = []
        self._filtered: list[dict] = []
        self._page = 0
        self._hovered_idx = -1
        self._hovered_sys = False
        self._selected: Optional[dict] = None
        self._node_centers: list[tuple[QPointF, float, dict]] = []

        self._phase = 0.0
        self._revealed = False
        self._reveal_t = 0.0
        self._instant = False

        # Live telemetry state for 2 mini corner HUD cards
        self._cpu_hist: collections.deque[float] = collections.deque([0.0] * 26, maxlen=26)
        self._mem_hist: collections.deque[float] = collections.deque([0.0] * 26, maxlen=26)
        self._cpu_val = 0.0
        self._mem_val = 0.0
        self._wa_status = "MEMUAT"
        self._wa_detail = "Memeriksa WA…"
        self._telem_tick = 0.0
        self._sys_card_rect = QRectF()
        self._bg_cache: Optional[QPixmap] = None
        self._bg_cache_size = (0, 0)
        self._empty_retries = 0

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

        self._build_controls()
        self.reload_data()
        self._sample_telemetry()

    # ── UI chrome (clean unified Home Deck matching desain Nexus.jpg) ────────
    def _build_controls(self) -> None:
        nav_css = (
            f"QPushButton {{ background: rgba(0, 229, 255, 28); color: #ffffff; "
            f"border: 1.5px solid {_CYAN}; border-radius: 13px; }}"
            f"QPushButton:hover {{ background: {_CYAN}; color: #021018; }}"
            f"QPushButton:disabled {{ color: rgba(120, 148, 158, 95); "
            f"border: 1px solid rgba(79, 107, 117, 75); "
            f"background: rgba(2, 14, 22, 120); }}"
        )
        self._nav_pill = QFrame(self)
        self._nav_pill.setFixedHeight(36)
        self._nav_pill.setStyleSheet(
            f"QFrame {{ background: rgba(2, 16, 26, 232); "
            f"border: 1px solid rgba(0, 229, 255, 130); border-radius: 18px; }}"
        )
        np_lay = QHBoxLayout(self._nav_pill)
        np_lay.setContentsMargins(6, 4, 6, 4)
        np_lay.setSpacing(10)

        self._prev_btn = QPushButton("◀")
        self._prev_btn.setFixedSize(34, 26)
        self._prev_btn.setFont(hud_font(10, QFont.Weight.Bold))
        self._prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._prev_btn.setToolTip("Halaman sebelumnya")
        self._prev_btn.setStyleSheet(nav_css)
        self._prev_btn.clicked.connect(lambda: self._change_page(-1))
        np_lay.addWidget(self._prev_btn)

        self._page_lbl = QLabel("1 / 1  ·  0 keahlian")
        self._page_lbl.setFont(hud_font(8, QFont.Weight.Bold))
        self._page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._page_lbl.setStyleSheet(
            f"color: {C.TEXT}; background: transparent; border: none; padding: 0 4px;"
        )
        np_lay.addWidget(self._page_lbl)

        self._next_btn = QPushButton("▶")
        self._next_btn.setFixedSize(34, 26)
        self._next_btn.setFont(hud_font(10, QFont.Weight.Bold))
        self._next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._next_btn.setToolTip("Halaman berikutnya")
        self._next_btn.setStyleSheet(nav_css)
        self._next_btn.clicked.connect(lambda: self._change_page(1))
        np_lay.addWidget(self._next_btn)
        self._nav_pill.hide()

        self._add_btn = QPushButton("+ TAMBAH", self)
        self._add_btn.setFixedHeight(34)
        self._add_btn.setFont(hud_font(8, QFont.Weight.Bold))
        self._add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._add_btn.setToolTip("Tambah keahlian/pintasan sendiri atau pasang plugin .lxp/.zip")
        self._add_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(16, 232, 184, 34); color: {_EMERALD}; "
            f"border: 1.5px solid {_EMERALD}; border-radius: 17px; padding: 0 14px; }}"
            f"QPushButton:hover {{ background: {_EMERALD}; color: #021018; }}"
        )
        self._add_btn.clicked.connect(self._open_add_custom)
        self._add_btn.hide()

        # Bottom-center floating Chat Command Pill:
        # [ + ] [ Tanya keahlian atau ketik perintah langsung… ] [Mic] [Stop] [KIRIM]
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
            f"QPushButton {{ background: rgba(255, 83, 112, 32); color: {_RED}; "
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
            f"QPushButton:hover {{ background: {_EMERALD}; color: #021218; }}"
        )
        send_btn.clicked.connect(self._submit_chat)
        ch_lay.addWidget(send_btn)

        # Compact right-side detail card when a skill node is clicked
        self._detail_card = QFrame(self)
        self._detail_card.setFixedWidth(244)
        self._detail_card.setStyleSheet(
            f"QFrame {{ background: rgba(3, 18, 28, 240); "
            f"border: 1px solid rgba(0, 229, 255, 150); border-radius: 8px; }}"
        )
        dl = QVBoxLayout(self._detail_card)
        dl.setContentsMargins(12, 10, 12, 10)
        dl.setSpacing(5)

        hdr_row = QHBoxLayout()
        hdr_row.setContentsMargins(0, 0, 0, 0)
        self._d_title = QLabel("")
        self._d_title.setFont(hud_font(8, QFont.Weight.Bold))
        self._d_title.setStyleSheet(f"color: {_CYAN}; background: transparent; border: none;")
        hdr_row.addWidget(self._d_title, 1)
        d_x = QPushButton("×")
        d_x.setFixedSize(18, 18)
        d_x.setFont(hud_font(9, QFont.Weight.Bold))
        d_x.setCursor(Qt.CursorShape.PointingHandCursor)
        d_x.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; color: {_DIM}; }}"
            f"QPushButton:hover {{ color: {_RED}; }}"
        )
        d_x.clicked.connect(self._close_detail)
        hdr_row.addWidget(d_x)
        dl.addLayout(hdr_row)

        self._d_meta = QLabel("")
        self._d_meta.setFont(hud_font(6, QFont.Weight.Bold))
        self._d_meta.setStyleSheet(f"color: {_EMERALD}; background: transparent; border: none;")
        dl.addWidget(self._d_meta)

        self._d_scroll = QScrollArea()
        self._d_scroll.setWidgetResizable(True)
        self._d_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._d_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._d_scroll.setFixedHeight(112)
        self._d_scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
            f"QScrollBar:vertical {{ background: rgba(0, 20, 30, 80); width: 4px; border-radius: 2px; }}"
            f"QScrollBar::handle:vertical {{ background: rgba(0, 229, 255, 110); border-radius: 2px; min-height: 20px; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
        )
        self._d_desc = QLabel("")
        self._d_desc.setFont(hud_font(6))
        self._d_desc.setWordWrap(True)
        self._d_desc.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._d_desc.setStyleSheet(
            f"color: {C.TEXT_DIM}; background: transparent; border: none; padding-right: 6px;"
        )
        self._d_scroll.setWidget(self._d_desc)
        dl.addWidget(self._d_scroll)

        self._d_use_btn = QPushButton("▸  GUNAKAN KEAHLIAN INI")
        self._d_use_btn.setFixedHeight(26)
        self._d_use_btn.setFont(hud_font(6, QFont.Weight.Bold))
        self._d_use_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._d_use_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(16, 232, 184, 48); color: {_EMERALD}; "
            f"border: 1px solid {_EMERALD}; border-radius: 5px; padding: 0 8px; }}"
            f"QPushButton:hover {{ background: rgba(16, 232, 184, 92); color: #ffffff; }}"
        )
        self._d_use_btn.clicked.connect(self._use_selected)
        dl.addWidget(self._d_use_btn)

        self._d_extra_btn = QPushButton("PENGATURAN && QR WA")
        self._d_extra_btn.setFixedHeight(24)
        self._d_extra_btn.setFont(hud_font(6, QFont.Weight.Bold))
        self._d_extra_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._d_extra_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(0, 229, 255, 28); color: {_CYAN}; "
            f"border: 1px solid {_CYAN}; border-radius: 5px; padding: 0 8px; }}"
            f"QPushButton:hover {{ background: rgba(0, 229, 255, 65); }}"
        )
        self._d_extra_btn.clicked.connect(self._extra_action)
        dl.addWidget(self._d_extra_btn)

        self._d_hint = QLabel("Atur aktif/nonaktif lewat tombol PLUGIN")
        self._d_hint.setFont(hud_font(5))
        self._d_hint.setStyleSheet(f"color: {_DIM}; background: transparent; border: none; padding-top: 1px;")
        dl.addWidget(self._d_hint)

        self._d_edit_btn = QPushButton("EDIT KEAHLIAN")
        self._d_edit_btn.setFixedHeight(22)
        self._d_edit_btn.setFont(hud_font(6, QFont.Weight.Bold))
        self._d_edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._d_edit_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {_AMBER}; "
            f"border: 1px solid rgba(255, 183, 77, 140); border-radius: 5px; }}"
            f"QPushButton:hover {{ background: rgba(255, 183, 77, 40); }}"
        )
        self._d_edit_btn.clicked.connect(self._edit_selected_custom)
        dl.addWidget(self._d_edit_btn)

        self._d_rm_btn = QPushButton("HAPUS PLUGIN USER")
        self._d_rm_btn.setFixedHeight(22)
        self._d_rm_btn.setFont(hud_font(6, QFont.Weight.Bold))
        self._d_rm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._d_rm_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {_RED}; "
            f"border: 1px solid rgba(255, 83, 112, 120); border-radius: 5px; }}"
            f"QPushButton:hover {{ background: rgba(255, 83, 112, 40); }}"
        )
        self._d_rm_btn.clicked.connect(self._uninstall_selected)
        dl.addWidget(self._d_rm_btn)

        self._detail_card.hide()

    def _layout_controls(self) -> None:
        w, h = self.width(), self.height()
        show_cards = w >= 860
        max_chat_w = w - (442 if show_cards else 116)
        chat_w = min(560, max(280, max_chat_w))
        chat_y = h - 54
        self._chat_bar.setFixedWidth(chat_w)
        self._chat_bar.move((w - chat_w) // 2, chat_y)

        entries = self._build_slide_entries()
        total_pages = max(1, len(entries))
        total_skills = sum(len(s) for _l, s in entries)
        show_nav = bool(self._revealed) and total_pages > 1
        self._nav_pill.setVisible(show_nav)
        self._add_btn.setVisible(bool(self._revealed))
        if show_nav:
            cur_idx = max(0, min(self._page, total_pages - 1))
            cur_lbl = entries[cur_idx][0]
            self._page_lbl.setText(f"{cur_lbl}  ·  {cur_idx + 1} / {total_pages}  ·  {total_skills} keahlian")
            self._prev_btn.setEnabled(self._page > 0)
            self._next_btn.setEnabled(self._page < total_pages - 1)
            self._nav_pill.adjustSize()
            self._add_btn.adjustSize()
            group_w = self._nav_pill.width() + 8 + self._add_btn.width()
            start_x = max(14, (w - group_w) // 2)
            self._nav_pill.move(start_x, 12)
            self._add_btn.move(start_x + self._nav_pill.width() + 8, 13)
            self._nav_pill.raise_()
            self._add_btn.raise_()
        elif self._revealed:
            self._add_btn.adjustSize()
            self._add_btn.move((w - self._add_btn.width()) // 2, 13)
            self._add_btn.raise_()

        if self._detail_card.isVisible():
            self._detail_card.adjustSize()
            self._detail_card.move(w - self._detail_card.width() - 20, 22)

    # ── background cache (low CPU) ───────────────────────────────────────────
    def _ensure_bg_cache(self, w: int, h: int) -> QPixmap:
        if self._bg_cache is not None and self._bg_cache_size == (w, h):
            return self._bg_cache
        pm = QPixmap(max(1, w), max(1, h))
        pm.fill(QColor(0, 0, 0, 0))
        bp = QPainter(pm)
        bp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = w / 2.0, (h - 56.0) / 2.0

        edge = QRadialGradient(cx, cy, max(w, h) * 0.62)
        edge.setColorAt(0.0, QColor(0, 0, 0, 0))
        edge.setColorAt(0.42, QColor(0, 0, 0, 0))
        edge.setColorAt(0.80, QColor(1, 14, 22, 92))
        edge.setColorAt(1.0, QColor(1, 8, 14, 178))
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
                if dist < 0.48:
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

    # ── telemetry polling ────────────────────────────────────────────────────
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

    # ── data & lifecycle ─────────────────────────────────────────────────────
    def _build_slide_entries(self) -> list[tuple[str, list[dict]]]:
        entries: list[tuple[str, list[dict]]] = []
        plugins = list(self._filtered)
        if plugins:
            if len(plugins) <= 10:
                entries.append(("PLUGIN", plugins))
            else:
                chunks: list[list[dict]] = []
                for i in range(0, len(plugins), _PAGE_SIZE):
                    chunk = plugins[i:i + _PAGE_SIZE]
                    if len(chunk) <= 2 and chunks and len(chunks[-1]) + len(chunk) <= 10:
                        chunks[-1].extend(chunk)
                    else:
                        chunks.append(chunk)
                for idx, ch in enumerate(chunks, 1):
                    lbl = f"PLUGIN {idx}" if len(chunks) > 1 else "PLUGIN"
                    entries.append((lbl, ch))
        entries.append(("HARIAN", list(_CORE_DAILY_NODES)))
        entries.append(("DEV & FILE", list(_CORE_PRO_NODES)))
        custom_items = _load_custom_skills()
        if custom_items:
            if len(custom_items) <= 10:
                entries.append(("KUSTOM", custom_items))
            else:
                for i in range(0, len(custom_items), _PAGE_SIZE):
                    idx = (i // _PAGE_SIZE) + 1
                    entries.append((f"KUSTOM {idx}", custom_items[i:i + _PAGE_SIZE]))
        return entries

    def _build_slides(self) -> list[list[dict]]:
        return [nodes for _lbl, nodes in self._build_slide_entries()]

    def reload_data(self) -> None:
        try:
            items = list(self._plugins_cb() or []) if callable(self._plugins_cb) else []
        except Exception:
            items = []
        self._all_nodes = [
            it for it in items
            if str(it.get("name") or "").strip().lower() != "peta_keahlian"
        ]
        self._filtered = list(self._all_nodes)
        slides = self._build_slides()
        total_pages = max(1, len(slides))
        self._page = max(0, min(self._page, total_pages - 1))
        self._layout_controls()
        if not self._all_nodes and self._empty_retries < 5:
            self._empty_retries += 1
            QTimer.singleShot(1000, self.reload_data)
        elif self._all_nodes:
            self._empty_retries = 0
        self.update()

    def _current_page_nodes(self) -> list[dict]:
        slides = self._build_slides()
        idx = max(0, min(self._page, len(slides) - 1))
        return slides[idx]

    def get_slide_summary(self) -> list[dict]:
        out: list[dict] = []
        for idx, (lbl, nodes) in enumerate(self._build_slide_entries(), 1):
            items = []
            for n in nodes:
                _short, full, benefit = _node_labels(n)
                items.append({
                    "name": str(n.get("name") or "").strip().lower(),
                    "title": full,
                    "benefit": benefit,
                    "enabled": bool(n.get("enabled", True)),
                })
            out.append({"index": idx, "label": lbl, "items": items})
        return out

    def get_state_snapshot(self) -> dict:
        slides = self.get_slide_summary()
        total = max(1, len(slides))
        cur_idx = max(0, min(self._page, total - 1))
        cur_slide = slides[cur_idx] if slides else {"index": 1, "label": "PLUGIN", "items": []}
        return {
            "visible": bool(self.isVisible() and self._revealed),
            "page_index": cur_idx + 1,
            "total_pages": total,
            "current_label": cur_slide["label"],
            "current_items": cur_slide["items"],
            "slides": slides,
        }

    def go_to_category(self, category: str) -> None:
        cat = str(category or "").strip().lower()
        entries = self._build_slide_entries()
        target_map = {
            "plugin": ("PLUGIN",),
            "harian": ("HARIAN",),
            "dev": ("DEV & FILE", "DEV"),
            "kustom": ("KUSTOM",),
        }
        prefixes = target_map.get(cat, ())
        for i, (lbl, _nodes) in enumerate(entries):
            up = str(lbl or "").upper()
            if any(up == p or up.startswith(p + " ") for p in prefixes):
                self.go_to_page(i)
                return
        self.go_to_page(0)

    def _change_page(self, delta: int) -> None:
        total_pages = max(1, len(self._build_slides()))
        nxt = max(0, min(self._page + delta, total_pages - 1))
        if nxt == self._page:
            return
        self._page = nxt
        self._selected = None
        self._detail_card.hide()
        self.start_reveal(instant=False)
        self._layout_controls()
        self.state_changed.emit()

    def go_to_page(self, index: int) -> None:
        total_pages = max(1, len(self._build_slides()))
        target = max(0, min(int(index), total_pages - 1))
        self._page = target
        self._selected = None
        self._detail_card.hide()
        self.start_reveal(instant=False)
        self._layout_controls()
        self.state_changed.emit()

    def start_reveal(self, instant: bool = False) -> None:
        self._revealed = True
        self._instant = bool(instant)
        self._reveal_t = 999.0 if instant else 0.0
        self._layout_controls()
        self.update()
        self.state_changed.emit()

    def hide_nodes(self) -> None:
        self._revealed = False
        self._instant = False
        self._reveal_t = 0.0
        self._selected = None
        self._hovered_idx = -1
        self._node_centers.clear()
        self._detail_card.hide()
        self._layout_controls()
        self.update()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.reload_data()
        self._sample_telemetry()
        self._layout_controls()
        self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)
        self.closed.emit()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._bg_cache = None
        self._layout_controls()

    def _tick(self) -> None:
        self._phase += 0.033
        self._telem_tick += 0.033
        if self._telem_tick >= 1.5:
            self._telem_tick = 0.0
            self._sample_telemetry()
        if self._revealed and not self._instant:
            self._reveal_t += 0.033
        self.update()

    # ── interactions ─────────────────────────────────────────────────────────
    def _submit_chat(self) -> None:
        text = self._chat_input.text().strip()
        if not text:
            return
        self._chat_input.clear()
        low = text.lower()
        if any(k in low for k in (
            "keahlianmu", "apa saja keahlian", "apa yang kamu bisa",
            "bisa ngapain", "daftar plugin", "skill",
        )):
            self.start_reveal(instant=False)
        # Keep Home Deck visible; MainWindow opens the closable chat drawer!
        self.chat_submitted.emit(text)

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        hit = -1
        for i, (center, radius, _node) in enumerate(self._node_centers):
            if math.hypot(pos.x() - center.x(), pos.y() - center.y()) <= radius + 8:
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
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        if self._sys_card_rect.isValid() and self._sys_card_rect.contains(pos):
            self.wa_panel_requested.emit()
            return
        for _center, radius, node in self._node_centers:
            if math.hypot(pos.x() - _center.x(), pos.y() - _center.y()) <= radius + 8:
                self._show_detail(node)
                return
        self._close_detail()

    def _show_detail(self, node: dict) -> None:
        self._selected = node
        _short, full, benefit = _node_labels(node)
        ver = f" v{node['version']}" if node.get("version") else ""
        self._d_title.setText(f"{full}{ver}")
        plan_txt, _ = _plan_meta(node.get("plan", "free"))
        node_src = str(node.get("source") or "")
        if node_src == "user":
            src = "PLUGIN USER"
        elif node_src == "core":
            src = "FITUR INTI"
        elif node_src == "custom":
            src = "KUSTOM"
        else:
            src = "BAWAAN"
        status_txt = (
            "RUSAK" if not node.get("valid", True)
            else ("AKTIF" if (node.get("builtin") or node.get("enabled")) else "NONAKTIF")
        )
        self._d_meta.setText(f"{status_txt}  •  {plan_txt}  •  {src}")
        desc = node.get("description") if node.get("valid", True) else node.get("error", "")
        self._d_desc.setText(f"{benefit}\n\n{str(desc or '').strip()}")
        self._d_scroll.verticalScrollBar().setValue(0)

        is_wa = str(node.get("name", "")).lower() == "whatsapp"
        self._d_extra_btn.setVisible(is_wa)

        is_core = node_src == "core"
        is_custom = node_src == "custom"
        self._d_hint.setText(
            "Pintasan buatan Anda" if is_custom
            else ("Fitur bawaan sistem Latoel Nexus" if is_core else "Atur aktif/nonaktif lewat tombol PLUGIN")
        )
        self._d_edit_btn.setVisible(is_custom)

        is_user_pkg = node_src == "user" and bool(node.get("package_id"))
        self._d_rm_btn.setText("HAPUS KEAHLIAN KUSTOM" if is_custom else "HAPUS PLUGIN USER")
        self._d_rm_btn.setVisible(is_user_pkg or is_custom)

        self._detail_card.show()
        self._detail_card.adjustSize()
        self._layout_controls()

    def _close_detail(self) -> None:
        self._selected = None
        self._detail_card.hide()

    def _extra_action(self) -> None:
        self.wa_panel_requested.emit()

    def _open_add_custom(self) -> None:
        dlg = _CustomSkillDialog(parent=self)
        dlg.import_plugin_requested.connect(self.plugin_manager_requested.emit)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            items = _load_custom_skills()
            items.append(dlg.result_item())
            _save_custom_skills(items)
            entries = self._build_slide_entries()
            self._page = max(0, len(entries) - 1)
            self._layout_controls()
            self.start_reveal(instant=False)

    def _edit_selected_custom(self) -> None:
        if not self._selected or self._selected.get("source") != "custom":
            return
        dlg = _CustomSkillDialog(existing=self._selected, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            updated = dlg.result_item()
            target_id = self._selected.get("name")
            items = _load_custom_skills()
            for idx, it in enumerate(items):
                if it.get("name") == target_id:
                    items[idx] = updated
                    break
            _save_custom_skills(items)
            self._selected = updated
            self._show_detail(updated)
            self.update()

    def _use_selected(self) -> None:
        if not self._selected:
            return
        if self._selected.get("source") == "custom":
            prompt = str(self._selected.get("prompt") or "").strip()
            self._close_detail()
            self.hide_nodes()
            if prompt:
                self.chat_submitted.emit(prompt)
            return
        _s, full, _b = _node_labels(self._selected)
        self._close_detail()
        self.hide_nodes()
        self.chat_submitted.emit(
            f"Saya ingin menggunakan keahlian '{full}'. "
            f"Tolong tanyakan dengan singkat apa yang perlu saya berikan agar kamu bisa langsung mengerjakannya."
        )

    def _uninstall_selected(self) -> None:
        if not self._selected:
            return
        if self._selected.get("source") == "custom":
            _s, full, _b = _node_labels(self._selected)
            ans = QMessageBox.question(
                self,
                "Hapus Keahlian Kustom",
                f"Hapus pintasan '{full}' dari daftar keahlian Anda?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
            target_id = self._selected.get("name")
            items = [it for it in _load_custom_skills() if it.get("name") != target_id]
            _save_custom_skills(items)
            self._close_detail()
            self.reload_data()
            self.start_reveal(instant=False)
            return
        pid = self._selected.get("package_id", "")
        _s, full, _b = _node_labels(self._selected)
        ans = QMessageBox.question(
            self,
            "Hapus Plugin",
            f"Hapus plugin '{full}' dari komputer ini?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        from core.plugin_packages import uninstall_package
        ok, _msg = uninstall_package(pid)
        if ok:
            if callable(self._reload_cb):
                try:
                    self._reload_cb()
                except Exception:
                    pass
            self._close_detail()
            self.reload_data()
            self.update()

    # ── Mini corner cards ────────────────────────────────────────────────────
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
            sc = _RED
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

        # Mini circular CPU gauge on the left
        gr = QRectF(sr_l.x() + 10, sr_l.y() + 24, 30, 30)
        p.setPen(QPen(qcol(_TEAL, 65), 3.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(gr)
        p.setPen(QPen(qcol(_EMERALD, 235), 3.0))
        p.drawArc(gr, 90 * 16, int(-360.0 * max(0.0, min(100.0, self._cpu_val)) / 100.0 * 16))
        p.setPen(qcol(C.TEXT, 240))
        p.setFont(hud_font(6, QFont.Weight.Bold))
        p.drawText(gr, Qt.AlignmentFlag.AlignCenter, f"{self._cpu_val:.0f}")

        # Compact bars right of circular gauge (MEM & WA pulse)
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

    # ── QPainter rendering (transparent around real HOLO avatar) ─────────────
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        cx = w / 2.0
        # Match HudCanvas._band() + LogoCore.core_geometry() so the LN logo sits
        # dead-center inside the rotating orbital arcs and skill ring.
        fw = min(w, h)
        sy = min(h / 2.0 + fw * 0.40, h - 84.0)
        band_t = 30.0
        band_h = max(60.0, sy - 14.0 - band_t)
        logo_avail = max(80.0, band_h - 16.0)
        cy = band_t + logo_avail / 2.0 + 4.0

        p.drawPixmap(0, 0, self._ensure_bg_cache(int(w), int(h)))

        # Symmetric clearance above (nav pill) and below ([ LATOEL NEXUS ])
        top_clear = max(64.0, cy - 62.0)
        bot_clear = max(64.0, (sy - 14.0) - cy)
        half_v = min(top_clear, bot_clear)

        is_narrow = w < 920.0
        orbit_rx = max(136.0, min(w * (0.235 if is_narrow else 0.252), 312.0))
        orbit_ry = max(86.0, min(half_v * 0.92, 212.0))
        safe_rx = max(88.0, min(orbit_rx * 0.50, 152.0))
        safe_ry = max(68.0, min(orbit_ry * 0.62, 130.0))

        # Hide the rotating orbital arcs when a 3D dot-matrix face is active
        # so they never cut across the forehead or chin.
        _win = self.window()
        _hud = getattr(_win, "hud", None)
        _is_face = getattr(_hud, "hud_style", "") in ("face", "logo")
        if not _is_face:
            _is_face = getattr(self.parent(), "hud_style", "") in ("face", "logo")

        # Rotating subtle orbital arcs outside the real HOLO avatar
        if not _is_face:
            deg = self._phase * 26.0
            p.setBrush(Qt.BrushStyle.NoBrush)
            for dx, dy, col, width, span, starts, mult in (
                (10.0, 8.0, _CYAN, 1.5, 56, (20, 140, 260), 1.0),
                (22.0, 16.0, _EMERALD, 1.0, 72, (65, 245), -0.65),
            ):
                p.setPen(QPen(qcol(col, 120), width))
                rx_a, ry_a = safe_rx + dx, safe_ry + dy
                for st in starts:
                    p.drawArc(
                        QRectF(cx - rx_a, cy - ry_a, rx_a * 2, ry_a * 2),
                        int((st + deg * mult) * 16),
                        span * 16,
                    )

        # Subtle floating light motes
        p.setPen(Qt.PenStyle.NoPen)
        for ang_deg, p_off, p_spd, p_r in _PARTICLES:
            life = (self._phase * p_spd + p_off) % 1.0
            rad = math.radians(ang_deg + self._phase * 4.0)
            px = cx + math.cos(rad) * (safe_rx + 18.0 + life * 120.0)
            py = cy + math.sin(rad) * (safe_ry + 14.0 + life * 85.0)
            alpha = int(95 * math.sin(life * math.pi))
            p.setBrush(qcol(_CYAN if p_r > 1.7 else _EMERALD, alpha))
            p.drawEllipse(QPointF(px, py), p_r, p_r)

        # Orbit nodes
        self._node_centers.clear()
        nodes = self._current_page_nodes()
        n = len(nodes)

        if self._revealed and n > 0:
            p.setPen(QPen(qcol(_TEAL, 82), 1.0, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(cx, cy), orbit_rx, orbit_ry)
            p.setPen(QPen(qcol(_CYAN, 32), 1.0))
            p.drawEllipse(QPointF(cx, cy), orbit_rx + 16, orbit_ry + 12)

            if n == 5:
                angles = [math.radians(a) for a in (-50, 0, 50, 140, 220)]
            elif n == 6:
                angles = [math.radians(a) for a in (-54, 0, 54, 126, 180, 234)]
            elif n == 7:
                angles = [math.radians(a) for a in (-62, -20, 20, 62, 126, 180, 234)]
            elif n == 8:
                angles = [math.radians(a) for a in (-62, -20, 20, 62, 118, 160, 200, 242)]
            elif n == 9:
                angles = [math.radians(a) for a in (-62, -31, 0, 31, 62, 118, 160, 200, 242)]
            elif n == 10:
                angles = [math.radians(a) for a in (-60, -30, 0, 30, 60, 120, 150, 180, 210, 240)]
            else:
                angles = [-math.pi / 2.0 + (2.0 * math.pi * i / n) for i in range(n)]

            for i, node in enumerate(nodes):
                start_t = i * _REVEAL_STAGGER
                local_t = self._reveal_t - start_t
                if local_t <= 0.0:
                    continue
                move_p = _ease_out_cubic(local_t / _NODE_TRAVEL_DUR)
                callout_p = _ease_out_cubic((local_t - _NODE_TRAVEL_DUR * 0.78) / _CALLOUT_DUR)

                angle = angles[i]
                cos_a, sin_a = math.cos(angle), math.sin(angle)
                bx0 = cx + cos_a * (safe_rx + 6.0)
                by0 = cy + sin_a * (safe_ry + 6.0)
                tx = cx + cos_a * orbit_rx
                ty = cy + sin_a * orbit_ry
                nx = bx0 + (tx - bx0) * move_p
                ny = by0 + (ty - by0) * move_p

                if w < 820.0:
                    base_r = 28.0
                elif w < 960.0 or h < 520.0:
                    base_r = 32.0
                else:
                    base_r = 36.0
                node_r = base_r + (3.5 if i == self._hovered_idx else 0.0)
                raw_name = str(node.get("name") or "").strip().lower()
                is_valid = bool(node.get("valid", True))
                is_on = is_valid and (bool(node.get("builtin")) or bool(node.get("enabled")))
                plan = str(node.get("plan", "free")).lower()
                if not is_valid:
                    col_hex = _RED
                elif plan == "trial" or raw_name == "deep_research":
                    col_hex = _AMBER
                elif is_on:
                    col_hex = _EMERALD if i % 2 == 0 else _CYAN
                else:
                    col_hex = _DIM

                is_hov = (i == self._hovered_idx)
                short_txt, full_lbl, benefit_lbl = _node_labels(node)

                p.setPen(QPen(qcol(col_hex, int((84 if is_hov else 40) * move_p)),
                              6.0 if is_hov else 3.8))
                p.drawLine(QPointF(bx0, by0), QPointF(nx, ny))
                p.setPen(QPen(qcol(col_hex, int((235 if is_hov else 138) * move_p)),
                              2.0 if is_hov else 1.25))
                p.drawLine(QPointF(bx0, by0), QPointF(nx, ny))

                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(qcol(col_hex, int(210 * move_p)))
                p.drawEllipse(QPointF(bx0, by0), 2.4, 2.4)

                glow = QRadialGradient(nx, ny, node_r * 1.92)
                glow.setColorAt(0.0, qcol(col_hex, int((138 if is_hov else 85) * move_p)))
                glow.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.setBrush(QBrush(glow))
                p.drawEllipse(QPointF(nx, ny), node_r * 1.92, node_r * 1.92)

                p.setBrush(QColor(3, 21, 30, int(234 * move_p)))
                pen_style = Qt.PenStyle.SolidLine if (is_on or not is_valid) else Qt.PenStyle.DashLine
                p.setPen(QPen(qcol(col_hex, int((255 if is_hov else 220) * move_p)),
                              2.2 if is_hov else 1.5, pen_style))
                p.drawEllipse(QPointF(nx, ny), node_r, node_r)

                p.setPen(QPen(qcol(col_hex, int(112 * move_p)), 1.0))
                p.drawEllipse(QPointF(nx, ny), node_r - 5.5, node_r - 5.5)
                if is_on:
                    arc_deg = (self._phase * 42.0 + i * 47.0) % 360.0
                    p.setPen(QPen(qcol(col_hex, int(205 * move_p)), 1.8))
                    nr_a = node_r + 4.0
                    p.drawArc(
                        QRectF(nx - nr_a, ny - nr_a, nr_a * 2, nr_a * 2),
                        int(arc_deg * 16),
                        75 * 16,
                    )

                p.setPen(qcol(C.TEXT if is_on or is_hov else "#95ADB6", int(255 * move_p)))
                p.setFont(hud_font(6, QFont.Weight.Bold))
                p.drawText(
                    QRectF(nx - node_r + 4, ny - 16, (node_r - 4) * 2, 32),
                    Qt.AlignmentFlag.AlignCenter,
                    short_txt,
                )

                if plan in ("pro", "business", "enterprise", "trial"):
                    p_txt, p_col = _plan_meta(plan)
                    p.setPen(qcol(p_col, int(235 * move_p)))
                    p.setFont(hud_font(5, QFont.Weight.Bold))
                    p.drawText(QRectF(nx - 24, ny + 15, 48, 12), Qt.AlignmentFlag.AlignCenter, p_txt)

                if callout_p > 0.01:
                    side = 1.0 if cos_a >= -0.05 else -1.0
                    lx0 = nx + side * node_r
                    ly0 = ny
                    edge_pad = 12.0
                    avail = (w - edge_pad - lx0) if side > 0 else (lx0 - edge_pad)
                    seg1 = min(14.0, max(5.0, avail * 0.07)) * callout_p
                    seg2 = min(34.0, max(10.0, avail * 0.16)) * callout_p
                    lx1 = lx0 + side * seg1
                    ly1 = ly0 + (-9.0 if sin_a < 0 else 9.0) * callout_p
                    lx2 = lx1 + side * seg2
                    p.setPen(QPen(qcol(col_hex, int(195 * callout_p)), 1.3))
                    p.drawLine(QPointF(lx0, ly0), QPointF(lx1, ly1))
                    p.drawLine(QPointF(lx1, ly1), QPointF(lx2, ly1))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(qcol(col_hex, int(235 * callout_p)))
                    p.drawEllipse(QPointF(lx2, ly1), 2.5, 2.5)

                    rem_w = (w - edge_pad - (lx2 + 6.0)) if side > 0 else ((lx2 - 6.0) - edge_pad)
                    text_w = max(72.0, min(176.0, rem_w))
                    tx_rect = QRectF(
                        lx2 + 6.0 if side > 0 else max(edge_pad, lx2 - text_w - 6.0),
                        ly1 - 16.0,
                        text_w,
                        36.0,
                    )
                    align = Qt.AlignmentFlag.AlignLeft if side > 0 else Qt.AlignmentFlag.AlignRight
                    p.setPen(qcol(C.TEXT, int(250 * callout_p)))
                    p.setFont(hud_font(7 if w < 820 else 8, QFont.Weight.Bold))
                    p.drawText(tx_rect, align | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, full_lbl)
                    p.setPen(qcol(col_hex, int(218 * callout_p)))
                    p.setFont(hud_font(6, QFont.Weight.DemiBold))
                    p.drawText(
                        tx_rect.adjusted(0, 14, 0, 0),
                        align | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
                        benefit_lbl,
                    )

                if move_p > 0.65:
                    self._node_centers.append((QPointF(nx, ny), node_r, node))

        # Two live mini corner telemetry cards (SISTEM & CPU/MEMORI sparkline)
        self._paint_corner_cards(p, w, h)

        p.end()
