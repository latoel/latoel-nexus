"""gui/theme.py — Palette, typography and the configuration values every part of the HUD reads.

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

if platform.system() == "Windows":
    _WIN_HIDE: dict = {"creationflags": subprocess.CREATE_NO_WINDOW}
else:
    _WIN_HIDE: dict = {}

# Qt's video backend prints the ffmpeg stream banner — codec, bitrate, the
# whole signed googlevideo URL — to the console for every stream it opens. That
# is two screenfuls per video, it looks like an error to anyone reading the log,
# and it puts a URL carrying the viewer's IP address into a terminal people
# paste into bug reports. Silenced here, before Qt initialises its logging.
# An explicit setting from the user is left alone.
os.environ.setdefault("QT_LOGGING_RULES", "qt.multimedia.*=false")

from PyQt6.QtCore import (
    QEasingCurve, QLineF, QMimeData, QObject, QParallelAnimationGroup, QPointF,
    QPoint, QPropertyAnimation, QRect, QRectF, QSize, QSizeF, Qt, QTimer,
    QUrl, pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush, QColor, QConicalGradient, QDragEnterEvent, QDropEvent, QFont,
    QFontDatabase, QIcon, QKeySequence, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient, QShortcut,
)
# Video playback for the HUD. Part of PyQt6, so it costs no new dependency —
# but the multimedia plugins are a separate piece of the Qt install and can be
# absent on a stripped-down system, so a failure here disables one feature
# rather than stopping JARVIS from starting.
try:
    from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
    from PyQt6.QtMultimediaWidgets import QGraphicsVideoItem
    HAVE_VIDEO = True
except Exception as _e:            # noqa: BLE001 - reported, never fatal
    QAudioOutput = QMediaPlayer = QGraphicsVideoItem = None
    HAVE_VIDEO = False
    print(f"[Video] playback unavailable ({_e}) — the HUD will not show video.")

from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QGraphicsScene, QGraphicsView, QGraphicsPixmapItem,
    QStackedWidget, QTextEdit, QVBoxLayout, QWidget, QProgressBar, QSlider,
)

try:
    from core.avatar import HoloAvatar
except Exception:      # pragma: no cover — HUD must never die over cosmetics
    HoloAvatar = None


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR   = _base_dir()
CONFIG_DIR = BASE_DIR / "config"
API_FILE   = CONFIG_DIR / "api_keys.json"

# ── LOGO centrepiece (Holographic Logo Projector) ─────────────────────────────
# Uploaded logo images are copied into assets/ so the picture survives the
# original file being moved or deleted; the chosen path is also remembered in
# config/api_keys.json through memory/config_manager.
ASSETS_DIR      = BASE_DIR / "assets"
LOGO_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".svg")
LOGO_LABEL      = ""


def resolve_logo_path() -> str:
    """The custom logo to show: the saved path if its file still exists, else
    any assets/custom_logo.* left from an earlier upload, else '' (the painted
    AL emblem is drawn instead)."""
    try:
        from memory.config_manager import get_custom_logo_path
        p = get_custom_logo_path()
        if p and Path(p).is_file():
            return p
    except Exception:
        pass
    for ext in LOGO_IMAGE_EXTS:
        f = ASSETS_DIR / f"custom_logo{ext}"
        if f.is_file():
            return str(f)
    return ""


_WINDOW_ICON: QIcon | None = None


def _default_window_icon() -> QIcon:
    """File-scan fallback: assets/window_icon.ico, then assets/window_icon.png,
    then the built-in config/latoel.ico (the desktop-shortcut icon), then a
    null QIcon (Qt's own default). Never raises and never consults the custom
    logo, so update_window_icon() can fall back here without recursing."""
    for candidate in (ASSETS_DIR / "window_icon.ico",
                      ASSETS_DIR / "window_icon.png",
                      CONFIG_DIR / "latoel.ico"):
        try:
            if candidate.is_file():
                icon = QIcon(str(candidate))
                if not icon.isNull():
                    return icon
        except Exception:
            continue
    return QIcon()


def load_window_icon() -> QIcon:
    """The application icon for the title bar and the Windows taskbar.

    When a custom centre logo is active (the saved path or assets/custom_logo.*),
    the icon is re-synced from it first, so the title bar always matches the
    logo shown in the HUD — even if assets/window_icon.png was left stale by an
    earlier run. Without a custom logo the priority is assets/window_icon.ico,
    then assets/window_icon.png, then the built-in config/latoel.ico; a null
    QIcon (Qt's own default) is the last resort — never an error.
    Cached, because the picture can be large and both QApplication and the
    window ask for it. Call only after QApplication exists."""
    global _WINDOW_ICON
    if _WINDOW_ICON is not None:
        return _WINDOW_ICON
    logo = resolve_logo_path()
    if logo and QApplication.instance() is not None:
        return update_window_icon(logo)
    _WINDOW_ICON = _default_window_icon()
    return _WINDOW_ICON


def update_window_icon(logo_path: str = "") -> QIcon:
    """Sync assets/window_icon.png with the chosen centre logo and return the
    refreshed application icon (title bar + taskbar).

    A raster logo is scaled down to 256 px; an SVG is rendered first. The
    returned QIcon is built from the in-memory pixmap, so replacing the file
    can never serve a stale picture from Qt's pixmap cache. An empty path
    removes the synced picture and falls back to the built-in default. Never
    raises — the previous icon is kept on failure.
    Call on the Qt thread, after QApplication exists."""
    global _WINDOW_ICON
    try:
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        dest = ASSETS_DIR / "window_icon.png"
        src = Path(logo_path) if logo_path else None
        if src is None:
            # Explicit reset (ATUR → reset): drop the synced picture and go
            # back to the built-in default icon.
            dest.unlink(missing_ok=True)
            _WINDOW_ICON = _default_window_icon()
            return _WINDOW_ICON
        if src.is_file():
            pm = QPixmap(str(src))
            if pm.isNull() and src.suffix.lower() == ".svg":
                try:
                    from PyQt6.QtSvg import QSvgRenderer
                    renderer = QSvgRenderer(str(src))
                    if renderer.isValid():
                        pm = QPixmap(512, 512)
                        pm.fill(Qt.GlobalColor.transparent)
                        pt = QPainter(pm)
                        renderer.render(pt)
                        pt.end()
                except Exception:
                    pm = QPixmap()
            if not pm.isNull():
                small = pm.scaled(256, 256,
                                  Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
                if small.save(str(dest), "PNG"):
                    _WINDOW_ICON = QIcon(small)
                    return _WINDOW_ICON
    except Exception:
        pass
    # Sync failed (unreadable picture, missing file, save refused): keep the
    # icon already on screen; scan the fallback files only when there is
    # nothing to keep.
    if _WINDOW_ICON is None:
        _WINDOW_ICON = _default_window_icon()
    return _WINDOW_ICON


def _read_full_config() -> dict:
    """Read api_keys.json config dict. Returns {} on any error."""
    try:
        return json.loads(API_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


# Single source of truth for the release name — the window title, the header
# badge and the readme must never disagree again.
APP_VERSION  = "v1.0"
APP_PROTOCOL = APP_VERSION.split()[-1]

# Spatial three-column layout (27% / 46% / 27%): the side columns are
# mirror-equal so the centre canvas — and the header status chip above it —
# sit exactly on the window's vertical midline.
_DEFAULT_W, _DEFAULT_H = 1280, 780
_MIN_W,     _MIN_H     = 1020, 620
# First launch: the window takes this fraction of the active screen's work
# area (availableGeometry — taskbar excluded) and opens centred on it. The
# minimum above still applies so no control is ever clipped; on a screen
# smaller than the minimum the window shrinks to fit instead of spilling over.
_STARTUP_SCREEN_FRACTION = 0.70
_LEFT_W  = 320
_RIGHT_W = 320   # must stay equal to _LEFT_W — the centre column is centred

_OS = platform.system()  # "Windows" | "Darwin" | "Linux"


class C:
    BG        = "#00060a"
    PANEL     = "#010d14"
    PANEL2    = "#010f18"
    BORDER    = "#0d3347"
    BORDER_B  = "#1f6b8d"
    BORDER_A  = "#0f4060"
    PRI       = "#00d4ff"
    PRI_DIM   = "#007a99"
    PRI_GHO   = "#001f2e"
    ACC       = "#ff6b00"
    ACC2      = "#ffcc00"
    # Mark 58 Deck: what needs attention (a value running high, the voice while
    # it speaks). Not linked to the accent the user picks, on purpose: amber
    # has to stay amber against any cyan, green or violet.
    AMB       = "#ffb547"
    GREEN     = "#00ff88"
    GREEN_D   = "#00aa55"
    RED       = "#ff3355"
    MUTED_C   = "#ff3366"
    TEXT      = "#8ffcff"
    TEXT_DIM  = "#3a8a9a"
    TEXT_MED  = "#5ab8cc"
    WHITE     = "#d8f8ff"
    DARK      = "#000d14"
    BAR_BG    = "#011520"


# Keys tied to the accent colour — status colours (ACC, GREEN, RED…) stay fixed
_HUE_LINKED = (
    "BG", "PANEL", "PANEL2", "BORDER", "BORDER_B", "BORDER_A",
    "PRI", "PRI_DIM", "PRI_GHO", "TEXT", "TEXT_DIM", "TEXT_MED",
    "WHITE", "DARK", "BAR_BG",
)
_PALETTE_DEFAULTS: dict[str, str] = {k: getattr(C, k) for k in _HUE_LINKED}

DEFAULT_UI_COLOR = _PALETTE_DEFAULTS["PRI"]


def apply_ui_accent(accent_hex: str) -> bool:
    """
    Re-derives the whole teal-family palette from the chosen accent colour
    (hue shift — brightness/saturation ratios are preserved, design stays intact).
    Painted elements (HUD, waveform, metrics) pick up the new colour on the next
    frame; stylesheet-based panels pick it up when they are rebuilt.
    """
    import colorsys

    accent_hex = (accent_hex or "").strip().lower()
    if not (accent_hex.startswith("#") and len(accent_hex) == 7):
        return False
    try:
        int(accent_hex[1:], 16)
    except ValueError:
        return False

    def _hsv(h: str) -> tuple[float, float, float]:
        r = int(h[1:3], 16) / 255
        g = int(h[3:5], 16) / 255
        b = int(h[5:7], 16) / 255
        return colorsys.rgb_to_hsv(r, g, b)

    base_h            = _hsv(_PALETTE_DEFAULTS["PRI"])[0]
    acc_h, acc_s, _av = _hsv(accent_hex)
    dh   = acc_h - base_h
    grey = acc_s < 0.08   # near-grey accent → the whole theme is desaturated

    for key, hex0 in _PALETTE_DEFAULTS.items():
        h, s, v = _hsv(hex0)
        if grey:
            s *= 0.15
        r, g, b = colorsys.hsv_to_rgb((h + dh) % 1.0, s, v)
        setattr(C, key, "#{:02x}{:02x}{:02x}".format(
            int(r * 255 + 0.5), int(g * 255 + 0.5), int(b * 255 + 0.5)))
    return True


def current_palette() -> dict[str, str]:
    """A snapshot of the accent-linked colours currently on class C."""
    return {k: getattr(C, k) for k in _HUE_LINKED}


def retheme_all_widgets(old: dict[str, str], new: dict[str, str]) -> None:
    """
    LIVE full theme change. Replaces the old palette colours with the new ones
    in EVERY widget's stylesheet across the app and repaints them. This way the
    colour change applies INSTANTLY across the whole interface — panels, buttons,
    borders included — not just the painted elements. No restart needed.
    """
    mapping = {old[k].lower(): new[k].lower()
               for k in old if old[k].lower() != new.get(k, old[k]).lower()}
    if not mapping:
        return
    app = QApplication.instance()
    if app is None:
        return
    for w in app.allWidgets():
        try:
            ss = w.styleSheet()
            if ss:
                s2 = ss
                for o, n in mapping.items():
                    if o in s2:
                        s2 = s2.replace(o, n)
                if s2 != ss:
                    w.setStyleSheet(s2)
            w.update()
        except Exception:
            pass


def qcol(h: str, a: int = 255) -> QColor:
    c = QColor(h); c.setAlpha(a); return c

