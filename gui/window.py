"""gui/window.py — MainWindow — lays the HUD out and owns every signal the rest of the app talks to.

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
    QEasingCurve, QEvent, QLineF, QMimeData, QObject, QParallelAnimationGroup, QPointF,
    QPoint, QPropertyAnimation, QRect, QRectF, QSize, QSizeF, Qt, QTimer,
    QUrl, pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush, QColor, QConicalGradient, QCursor, QDragEnterEvent, QDropEvent,
    QFont, QFontDatabase, QKeySequence, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QPolygonF, QRadialGradient, QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMenu, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QGraphicsScene, QGraphicsView, QGraphicsPixmapItem,
    QStackedWidget, QSystemTrayIcon, QTextEdit, QVBoxLayout, QWidget, QProgressBar, QSlider,
)

from gui.theme import (
    API_FILE,
    APP_PROTOCOL,
    APP_VERSION,
    ASSETS_DIR,
    BASE_DIR,
    C,
    CONFIG_DIR,
    DEFAULT_UI_COLOR,
    HAVE_VIDEO,
    QAudioOutput,
    QGraphicsVideoItem,
    QMediaPlayer,
    _DEFAULT_H,
    _DEFAULT_W,
    _LEFT_W,
    _MIN_H,
    _MIN_W,
    _OS,
    _RIGHT_W,
    _STARTUP_SCREEN_FRACTION,
    _read_full_config,
    apply_ui_accent,
    current_palette,
    load_window_icon,
    qcol,
    retheme_all_widgets,
    update_window_icon,
)
from gui.metrics import (
    _metrics,
)
from gui.hud import (
    HudCanvas,
)
from gui.widgets import (
    FileDropZone,
    LogWidget,
    MetricBar,
    _CameraPreview,
    _FILE_ICONS,
    _file_category,
    _fmt_size,
)
from gui.overlays import (
    AboutOverlay,
    AudioDeviceOverlay,
    ClipboardPanel,
    ConfirmBanner,
    CustomizeOverlay, HelpOverlay, LogoOverlay,
    MemoryOverlay,
    PluginManagerOverlay,
    PluginSettingsOverlay,
    RemoteKeyOverlay,
    SetupOverlay,
)
from gui.providers_panel import (
    ProvidersOverlay,
)

from PyQt6.QtWidgets import QGridLayout

from gui.style import CORNER_R, DISPLAY_CSS, btn_css, hud_font, px_font, scroll_css, with_alpha
from gui.look import LOOK, AppearanceOverlay, Dock, DockButton, HudRoot, connector
from gui.overlays import _framed as _hud_framed
_hud_framed(AppearanceOverlay)
from gui.widgets import (AppTiles, ArcLogo, BridgePanel, BridgeQrWindow, CommandFrame, CommandInput,
                         DataRow, GlassFrame, HeaderBar, HoloPanel, IconButton, PanelText,
                         RingGauge, RoutineRow, Sparkline,
                         StateChip, StatusStrip, SubsystemStrip, TaskRow)


class MainWindow(QMainWindow):
    _log_sig        = pyqtSignal(str)
    _state_sig      = pyqtSignal(str)
    _content_sig    = pyqtSignal(str, str)   # (title, text) — thread-safe content display
    _codejob_sig    = pyqtSignal(object)     # dev_agent job state — live coding panel
    _reconfig_sig   = pyqtSignal()           # trigger setup overlay from any thread
    _camera_sig     = pyqtSignal(bytes)      # show camera frame preview (small overlay)
    _cam_stream_sig = pyqtSignal(bool)       # True=start live stream, False=stop
    _cam_frame_sig  = pyqtSignal(bytes)      # live camera frame → HUD area
    _apps_sig       = pyqtSignal(list)       # Deck: the open apps, looked up off the UI thread
    _video_open_sig  = pyqtSignal(str, str, bool, str)  # video, title, muted, audio
    _image_open_sig  = pyqtSignal(str, str)   # still picture on the HUD: path, title
    _wake_btns_sig   = pyqtSignal()          # wake state resolved off-thread
    _video_close_sig = pyqtSignal()
    _video_mute_sig  = pyqtSignal(bool)
    _video_seek_sig  = pyqtSignal(float, bool)          # seconds, relative
    _video_pause_sig = pyqtSignal(bool)
    _clipboard_sig  = pyqtSignal(str)        # clipboard text changed (thread-safe)
    _confirm_sig    = pyqtSignal(str, str)   # (title, detail) — irreversible-action gate
    _confirm_hide_sig = pyqtSignal()
    _wake_dl_sig    = pyqtSignal(bool, str)  # wake-word install finished (ok, message)
    _quiz_sig       = pyqtSignal(str, object, object)  # (topic, questions, grader)
    _quiz_hide_sig  = pyqtSignal()
    _review_sig     = pyqtSignal(str, str, object, object)  # document review payload
    _bridge_status_sig = pyqtSignal(str, str)  # (status, detail) — whatsapp-bridge process
    _bridge_log_sig = pyqtSignal(str)          # one filtered bridge log line
    _bridge_open_sig = pyqtSignal()            # open the bridge control panel
    _bridge_qr_show_sig = pyqtSignal()         # show the bridge QR window (any thread)
    _bridge_qr_hide_sig = pyqtSignal()         # hide it back to the background
    _restore_sig    = pyqtSignal()           # single-instance SHOW → restore from tray
    _minimize_sig   = pyqtSignal()           # auto-minimize when opening native browser
    _skill_map_sig  = pyqtSignal(str)        # "open" | "close" | "toggle" unified HOLO skill map
    _ui_menu_sig    = pyqtSignal(str)        # voice trigger for bottom dock / internal Latoel Nexus menus

    def __init__(self, face_path: str):
        super().__init__()
        self._face_path = face_path

        # Load customization from config
        _cfg = _read_full_config()
        self._assistant_name: str = (_cfg.get("assistant_name") or "Latoel Nexus").strip()
        _display = self._assistant_name.upper()

        # Apply the saved UI colour BEFORE panels/stylesheets are built
        _ui_color = (_cfg.get("ui_color") or "").strip()
        if _ui_color and _ui_color.lower() != DEFAULT_UI_COLOR:
            apply_ui_accent(_ui_color)

        self.setWindowTitle(f"{_display} — {APP_VERSION}")
        # Title bar + taskbar: the same synced icon on the window and on the
        # application, so both always match the active centre logo.
        _icon = load_window_icon()
        self.setWindowIcon(_icon)
        _app = QApplication.instance()
        if _app is not None:
            _app.setWindowIcon(_icon)
        self.setMinimumSize(_MIN_W, _MIN_H)

        # Initial geometry: ~70% of the active screen's work area, centred.
        # Before the window is shown the "active" screen is the one under the
        # cursor (primary screen as fallback). availableGeometry() excludes the
        # taskbar, and its x/y offset must be honoured on multi-monitor setups.
        # Nothing here maximizes or fullscreens the window — that stays a user
        # action (F11 / the controls drawer). No saved geometry exists to
        # override this: every launch starts at this proportional size.
        _scr = (QApplication.screenAt(QCursor.pos())
                or QApplication.primaryScreen())
        _avail = _scr.availableGeometry() if _scr is not None else None
        if _avail is not None and _avail.width() > 0 and _avail.height() > 0:
            # A screen smaller than the safe minimum relaxes the minimum just
            # enough to fit, so the window never spills off-screen.
            self.setMinimumSize(min(_MIN_W, _avail.width()),
                                min(_MIN_H, _avail.height()))
            _w = min(_avail.width(),
                     max(_MIN_W, int(_avail.width() * _STARTUP_SCREEN_FRACTION)))
            _h = min(_avail.height(),
                     max(_MIN_H, int(_avail.height() * _STARTUP_SCREEN_FRACTION)))
            self.resize(_w, _h)
            self.move(
                _avail.x() + (_avail.width()  - _w) // 2,
                _avail.y() + (_avail.height() - _h) // 2,
            )
        else:
            # No screen reported (headless / driver hiccup) — fixed fallback.
            self.resize(_DEFAULT_W, _DEFAULT_H)

        self.on_text_command   = None
        self.on_remote_clicked = None   # callable: () -> (url, key) | None
        self.on_interrupt      = None   # callable: () -> None — stop JARVIS mid-speech
        self.on_voice_change   = None   # callable: () -> None — rebuild session with new voice
        self.on_audio_device_change = None  # callable: () -> None — reopen audio streams
        self._confirm_overlay  = None   # live ConfirmBanner, if one is on screen
        self.get_plugins       = None   # callable: () -> list[dict], set by JarvisLive
        self.get_plugin_settings = None # callable: () -> list[dict] settings schemas, set by JarvisLive
        self.reload_plugins    = None   # callable: () -> list[dict] hot-reload plugins, set by JarvisLive
        self.on_wake_toggle    = None   # callable: (enable: bool) -> str, set by JarvisLive
        self.on_wake_manual    = None   # callable: () -> None — manual sleep/wake
        self.on_push_to_talk   = None   # callable: (enable: bool) -> str scope
        self.ptt_hold          = None   # callable: (held: bool) -> None — windowed chord
        self.wake_get_state    = None   # callable: () -> dict {enabled, awake, ready}
        self._muted            = False
        self._current_file: str | None = None
        self._remote_overlay: RemoteKeyOverlay | None = None
        self._customize_overlay: CustomizeOverlay | None = None

        central = HudRoot()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_header())

        # Spatial three-column body: 27% left, 46% centre, 27% right. The
        # side columns share the same stretch and minimum width so the
        # centre column sits exactly on the window's vertical midline.
        body = QHBoxLayout()
        body.setContentsMargins(8, 8, 8, 8)
        body.setSpacing(8)

        self._left_panel = self._build_left_panel()
        body.addWidget(self._left_panel, stretch=27)

        # Center column: HUD + resizable content panel via QSplitter
        self.hud = HudCanvas(face_path, _display)
        self.hud.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._content_panel = self._build_content_panel()
        self._quiz_panel = self._build_quiz_panel()

        # Live camera container — replaces HUD when camera stream is active
        _cam_cont = QWidget()
        _cam_cont.setStyleSheet(f"background: {C.BG};")
        _cam_v = QVBoxLayout(_cam_cont)
        _cam_v.setContentsMargins(0, 0, 0, 0)
        _cam_v.setSpacing(0)
        _cam_hdr = QHBoxLayout()
        _cam_hdr.setContentsMargins(8, 5, 8, 5)
        _cam_title = QLabel("◈  UMPAN KAMERA")
        _cam_title.setFont(hud_font(8, QFont.Weight.Bold))
        _cam_title.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        _cam_hdr.addWidget(_cam_title)
        _cam_hdr.addStretch()
        _cam_x = IconButton("close_hex", 28, "TUTUP", C.RED)
        _cam_x.setFixedWidth(98)
        _cam_x.setToolTip("Tutup umpan kamera")
        _cam_x.clicked.connect(self.stop_camera_stream)
        _cam_hdr.addWidget(_cam_x)
        _cam_v.addLayout(_cam_hdr)
        self._cam_live_lbl = QLabel()
        self._cam_live_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._cam_live_lbl.setStyleSheet("background: transparent;")
        self._cam_live_lbl.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        _cam_v.addWidget(self._cam_live_lbl, stretch=1)

        # ── Video surface ────────────────────────────────────────────────
        self._video_split = False
        self._video_auto_muted = False
        self._video_on = False
        self._video_cont = QWidget()
        self._video_cont.setStyleSheet(f"background: {C.BG};")
        _vid_v = QVBoxLayout(self._video_cont)
        _vid_v.setContentsMargins(8, 6, 8, 8)
        _vid_v.setSpacing(4)

        _vid_hdr = QHBoxLayout()
        self._video_title = QLabel("▶  VIDEO")
        self._video_title.setFont(hud_font(9, QFont.Weight.Bold))
        self._video_title.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        _vid_hdr.addWidget(self._video_title)
        _vid_hdr.addStretch()

        self._video_mute_btn = IconButton("sound_off", 28, "SUARA MATI", C.AMB)
        self._video_mute_btn.setFixedWidth(138)
        self._video_mute_btn.setToolTip("Nyalakan atau bisukan suara video")
        self._video_mute_btn.clicked.connect(self._toggle_video_mute)
        _vid_hdr.addWidget(self._video_mute_btn)
        _vid_hdr.addSpacing(6)

        _vid_x = IconButton("close_hex", 28, "TUTUP", C.RED)
        _vid_x.setFixedWidth(98)
        _vid_x.setToolTip("Tutup pemutar video")
        _vid_x.clicked.connect(self.stop_video)
        _vid_hdr.addWidget(_vid_x)
        _vid_v.addLayout(_vid_hdr)

        self._video_scene = QGraphicsScene(self)
        self._image_item = QGraphicsPixmapItem()
        self._image_item.setTransformationMode(
            Qt.TransformationMode.SmoothTransformation)
        self._image_item.setVisible(False)
        self._video_scene.addItem(self._image_item)
        self._video_widget = QGraphicsView(self._video_scene)
        self._video_widget.setStyleSheet("background: #000; border: none;")
        self._video_widget.setFrameShape(QGraphicsView.Shape.NoFrame)
        self._video_widget.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._video_widget.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._video_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        _vid_v.addWidget(self._video_widget, stretch=1)

        if HAVE_VIDEO:
            self._video_item = QGraphicsVideoItem()
            self._video_scene.addItem(self._video_item)

            self._video_audio = QAudioOutput()
            self._video_audio.setVolume(1.0)
            self._video_audio.setMuted(True)
            self._video_player = QMediaPlayer()
            self._video_player.setVideoOutput(self._video_item)
            self._video_item.nativeSizeChanged.connect(self._fit_video)
            self._video_player.setAudioOutput(self._video_audio)
            self._video_player.errorOccurred.connect(self._on_video_error)
            self._video_player.positionChanged.connect(self._on_video_position)
            self._video_player.durationChanged.connect(self._on_video_duration)
            self._video_player.playbackStateChanged.connect(self._on_video_playback)

            self._video_sound = QMediaPlayer()
            self._video_sound_out = QAudioOutput()
            self._video_sound_out.setVolume(1.0)
            self._video_sound_out.setMuted(True)
            self._video_sound.setAudioOutput(self._video_sound_out)
            self._video_sound.errorOccurred.connect(self._on_video_sound_error)
            self._video_sound.mediaStatusChanged.connect(
                lambda st: print(f"[Video] sound status={st.name}")
            )
            self._apply_video_audio_device()

            self._video_sync = QTimer(self)
            self._video_sync.setInterval(1000)
            self._video_sync.timeout.connect(self._sync_video_sound)
        else:
            self._video_item = None
            self._video_player = None
            self._video_audio = None
            self._video_sound = None
            self._video_sound_out = None
            self._video_sync = None

        # Stack: 0 = animated HUD, 1 = live camera, 2 = video
        self._hud_cam_stack = QStackedWidget()
        self._hud_cam_stack.addWidget(self.hud)
        self._hud_cam_stack.addWidget(_cam_cont)
        self._hud_cam_stack.addWidget(self._video_cont)

        # Centre column: the existing HUD canvas stack — ARC CORE / REACTOR /
        # FACE and the camera/video surfaces, all unchanged — inside a softly
        # rounded glass frame. The one and only live status badge is the
        # StateChip in the header; under the core HudCanvas paints the fixed
        # "LATOEL - ASISTEN AI" identity line and the sound waveform. The
        # duplicate CentreStatus label that used to sit here was removed.
        self._centre_stage = GlassFrame()
        _stage_v = QVBoxLayout(self._centre_stage)
        _stage_v.setContentsMargins(8, 8, 8, 6)
        _stage_v.setSpacing(2)
        _stage_v.addWidget(self._hud_cam_stack, stretch=1)
        # Breathing room where the second status label used to be, so the
        # painted state line / waveform and the subsystem strip stay balanced.
        _stage_v.addSpacing(6)
        # Four subsystem indicators (NEURAL / VOICE / MEMORY / NETWORK) with
        # mini bar visualizers, alive while the assistant listens, thinks or
        # speaks. The HUD feeds it the same smoothed audio level it paints.
        self._subsys = SubsystemStrip()
        _stage_v.addWidget(self._subsys)
        self.hud.on_level = self._subsys.set_level

        # Centered floating pill composer (matched to SkillMapOverlay chat pill)
        self._drop_zone = FileDropZone()
        self._drop_zone.file_selected.connect(self._on_file_selected)
        self._drop_zone.hide()

        self._mute_btn = IconButton("mic", 28)
        self._mute_btn.setToolTip("Bisukan atau aktifkan mikrofon  [F4]")
        self._mute_btn.clicked.connect(self._toggle_mute)
        self._style_mute_btn()

        self._interrupt_btn = IconButton("stop", 28, "", "MUTED_C")
        self._interrupt_btn.setToolTip("Hentikan asisten saat berbicara  [ESC]")
        self._interrupt_btn.clicked.connect(self._do_interrupt)

        self._cmd_panel = QWidget()
        self._cmd_panel.setStyleSheet("background: transparent;")
        _cmd_v = QVBoxLayout(self._cmd_panel)
        _cmd_v.setContentsMargins(10, 4, 10, 2)
        _cmd_v.setSpacing(2)
        _cmd_v.addWidget(self._build_input_row())
        self._file_hint = QLabel("Tidak ada file dimuat")
        self._file_hint.setFont(px_font(9))
        self._file_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._file_hint.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        _cmd_v.addWidget(self._file_hint)
        _stage_v.addWidget(self._cmd_panel)

        # LOGO centrepiece: report an uploaded / refused logo in the log.
        self.hud._logo.logo_changed.connect(self._on_logo_changed)
        self.hud._logo.logo_failed.connect(self._on_logo_failed)

        self._center_split = QSplitter(Qt.Orientation.Vertical)
        self._center_split.setHandleWidth(10)
        self._center_split.setStyleSheet(f"""
            QSplitter::handle {{ background: transparent; }}
            QSplitter::handle:hover {{ background: {C.PRI_GHO}; }}
        """)
        self._center_split.addWidget(self._centre_stage)
        self._center_split.addWidget(self._content_panel)
        self._center_split.addWidget(self._quiz_panel)
        self._center_split.setStretchFactor(0, 3)
        self._center_split.setStretchFactor(1, 1)
        self._center_split.setCollapsible(0, False)
        self._center_split.splitterMoved.connect(lambda *_a: self._update_connectors())
        self._hud_cam_stack.currentChanged.connect(lambda *_a: self._update_connectors())
        body.addWidget(self._center_split, stretch=46)

        self._right_panel = self._build_right_panel()
        body.addWidget(self._right_panel, stretch=27)

        root.addLayout(body, stretch=1)
        root.addWidget(self._build_footer())
        self._build_edge_tabs()
        QTimer.singleShot(0, self._fit_edge_tabs)

        # Quick-access drawers (dock: + FILE, ATUR, KONTROL)
        self._quick_drawer = self._build_quick_drawer()
        self._ctrl_drawer = self._build_controls_drawer()
        self._file_drawer = self._build_file_drawer()
        self.setAcceptDrops(True)   # a file dropped anywhere loads, as before
        self._warm_wake_state()
        self._update_autostart_btn(self._check_autostart())
        from memory.config_manager import get_brief_enabled as _gbe
        self._update_brief_btn(_gbe())

        self._log._ai_name_lc = self._assistant_name.lower()

        self._clock_tmr = QTimer(self)
        self._clock_tmr.timeout.connect(self._tick_clock)
        self._clock_tmr.start(1000)
        self._tick_clock()

        # Metric update timer
        self._metric_tmr = QTimer(self)
        self._metric_tmr.timeout.connect(self._update_metrics)
        self._metric_tmr.start(2000)
        self._update_metrics()

        self._apps_sig.connect(self._show_apps)
        self._apps_busy = False
        self._apps_tmr = QTimer(self)
        self._apps_tmr.timeout.connect(self._poll_apps)
        if _OS == "Windows":
            self._apps_tmr.start(3000)
            QTimer.singleShot(1500, self._poll_apps)

        self._log_sig.connect(self._log.append_log)
        self._state_sig.connect(self._apply_state)
        self._content_sig.connect(self._show_content)
        self._codejob_sig.connect(self._show_code_job)
        self._reconfig_sig.connect(self._show_setup)
        self._camera_sig.connect(self._show_camera_frame)
        self._confirm_sig.connect(self._show_confirm_banner)
        self._confirm_hide_sig.connect(self._hide_confirm_banner)
        self._cam_stream_sig.connect(self._on_cam_stream)
        self._cam_frame_sig.connect(self._on_cam_frame)
        self._wake_btns_sig.connect(self._refresh_wake_btns)
        self._video_open_sig.connect(self._on_video_open)
        self._image_open_sig.connect(self._on_image_open)
        self._video_close_sig.connect(self._on_video_close)
        self._video_mute_sig.connect(self._on_video_mute)
        self._video_seek_sig.connect(self._on_video_seek)
        self._video_pause_sig.connect(self._on_video_pause)
        self._clipboard_sig.connect(self._show_clipboard_panel)
        self._wake_dl_sig.connect(self._on_wake_install_done)
        self._quiz_sig.connect(self._show_quiz)
        self._quiz_hide_sig.connect(self._hide_quiz)
        self._review_sig.connect(self._show_review)
        self._cam_stop = threading.Event()

        # Camera preview overlay
        self._cam_preview = _CameraPreview(self.centralWidget())

        # Clipboard panel
        self._clipboard_panel = ClipboardPanel(self.centralWidget())
        self._clipboard_panel.action_requested.connect(self._on_clipboard_action)
        QApplication.clipboard().dataChanged.connect(self._on_clipboard_changed)

        from gui.lock_screen import LockScreen
        self._lock_screen = LockScreen(self.centralWidget())

        # WhatsApp Bridge: panel + tray icon. The process manager lives in
        # core/bridge_manager.py (worker threads); its callbacks only emit
        # these signals, so every widget change happens on the Qt thread.
        self._bridge_panel = None
        self._bridge_qr_window = None
        self._bridge_qr_notified = False   # one tray notice per QR episode
        self._skill_map_overlay = None
        self._skill_map_active = False
        self._skill_map_prev_panels = None
        self._hub_active = False
        self._hub_prev_panels = None
        self._skill_map_sig.connect(self._handle_skill_map_mode)
        self._ui_menu_sig.connect(self._handle_ui_menu)
        self._bridge_status_sig.connect(self._on_bridge_status)
        self._bridge_log_sig.connect(self._on_bridge_log)
        self._bridge_open_sig.connect(self._open_bridge_panel)
        self._bridge_qr_show_sig.connect(self._show_bridge_qr)
        self._bridge_qr_hide_sig.connect(self._hide_bridge_qr)
        self._restore_sig.connect(self._restore_from_external)
        self._minimize_sig.connect(self._minimize_from_external)
        self._quit_requested = False
        self._tray_hint_shown = False
        # Open the unified HOLO Home Deck as the default landing screen
        QTimer.singleShot(350, lambda: self._open_skill_map(reveal=False))
        self._build_tray()
        self._subscribe_bridge()

        self._overlay: SetupOverlay | None = None
        self._ready = self._check_config()
        if not self._ready:
            self._open_first_run_providers()

        sc_mute = QShortcut(QKeySequence("F4"), self)
        sc_mute.activated.connect(self._toggle_mute)
        sc_full = QShortcut(QKeySequence("F11"), self)
        sc_full.activated.connect(self._toggle_fullscreen)
        sc_intr = QShortcut(QKeySequence("Escape"), self)
        sc_intr.activated.connect(self._do_interrupt)

        self._appearance_overlay = None
        LOOK.on_change(lambda _k: self._on_look_changed(_k))
        QTimer.singleShot(0, self._update_connectors)
        QTimer.singleShot(250, self._start_boot)

    def _show_camera_frame(self, img_bytes: bytes):
        self._cam_preview.show_frame(img_bytes)
        cw = self.centralWidget()
        pw = _CameraPreview._W
        ph = self._cam_preview.height()
        self._cam_preview.setGeometry(
            cw.width() - self._right_panel.width() - pw - 22,
            cw.height() - ph - 28,
            pw, ph,
        )

    def _suspend_skill_map_for_media(self) -> None:
        ov = getattr(self, "_skill_map_overlay", None)
        if ov is not None and ov.isVisible():
            self._skill_map_was_visible_for_media = True
            ov.hide()
            if hasattr(self, "_cmd_panel"):
                self._cmd_panel.show()

    def _restore_skill_map_after_media(self) -> None:
        if not getattr(self, "_skill_map_was_visible_for_media", False):
            return
        if getattr(self, "_video_on", False) or self._hud_cam_stack.currentIndex() != 0:
            return
        self._skill_map_was_visible_for_media = False
        ov = getattr(self, "_skill_map_overlay", None)
        if ov is not None and getattr(self, "_skill_map_active", False):
            if hasattr(self, "_cmd_panel"):
                self._cmd_panel.hide()
            ov.show()
            self._fit_skill_map()

    # --- Live camera stream in HUD area ------------------------------------
    def _on_cam_stream(self, start: bool) -> None:
        if start:
            self._suspend_skill_map_for_media()
            self._hud_cam_stack.setCurrentIndex(1)
            if hasattr(self, "_right_panel") and self._right_panel.isVisible():
                if hasattr(self, "_chat_close_btn"):
                    self._chat_close_btn.show()
                if hasattr(self, "_comm_panel"):
                    self._comm_panel._place_header()
                    self._comm_panel.update()
        else:
            self._hud_cam_stack.setCurrentIndex(0)
            self._cam_live_lbl.clear()
            self._restore_skill_map_after_media()

    def _on_cam_frame(self, data: bytes) -> None:
        px = QPixmap()
        px.loadFromData(data)
        if not px.isNull():
            w, h = self._cam_live_lbl.width(), self._cam_live_lbl.height()
            if w > 1 and h > 1:
                self._cam_live_lbl.setPixmap(
                    px.scaled(w, h,
                              Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
                )

    def start_camera_stream(self) -> None:
        self._cam_stop.clear()
        self._cam_stream_sig.emit(True)
        t = threading.Thread(target=self._cam_loop, daemon=True, name="cam-stream")
        t.start()

    def _cam_loop(self) -> None:
        try:
            import cv2
            cam_idx = 0
            try:
                import json as _j
                cfg = _j.loads((CONFIG_DIR / "api_keys.json").read_text())
                cam_idx = int(cfg.get("camera_index", 0))
            except Exception:
                pass
            try:
                backend = cv2.CAP_DSHOW if _OS == "Windows" else cv2.CAP_ANY
            except AttributeError:
                backend = 0
            cap = cv2.VideoCapture(cam_idx, backend)
            if not cap.isOpened():
                cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                return
            for _ in range(5):
                cap.read()
            while not self._cam_stop.wait(0.033) and cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 65])
                    self._cam_frame_sig.emit(buf.tobytes())
            cap.release()
        except Exception as e:
            print(f"[Camera] Stream error: {e}")
        finally:
            self._cam_stream_sig.emit(False)

    def stop_camera_stream(self) -> None:
        self._cam_stop.set()

    # --- Video in the HUD area ---------------------------------------------
    def _on_video_open(self, source: str, title: str, muted: bool,
                       audio_source: str = "") -> None:
        if not HAVE_VIDEO or not self._video_player:
            self._log.append_log("SYS: Pemutaran video tidak tersedia di instalasi Qt ini.")
            return
        source = str(source or "")
        is_url = "://" in source
        # A local path that is not there would fall through to QUrl() and play
        # nothing at all — say so instead of showing an empty black area.
        if source and not is_url and not Path(source).exists():
            self._log.append_log(f"SYS: File video tidak ditemukan: {source}")
            return
        self._cam_stop.set()

        self._video_title.setText(f"▶  {(title[:44] if title else 'VIDEO')}")
        self._video_split = bool(audio_source)
        if not self._video_split:
            # The split sound track of a previous item is a second player and
            # is not stopped by setting a new source on the video one.
            if self._video_sync:
                self._video_sync.stop()
            if self._video_sound:
                self._video_sound.stop()
                self._video_sound.setSource(QUrl())
        self._video_kind = "video"
        self._video_pos_ms = self._video_dur_ms = 0
        self._video_paused = False
        self._image_item.setVisible(False)
        self._image_item.setPixmap(QPixmap())
        if self._video_item is not None:
            self._video_item.setVisible(True)
        self._video_mute_btn.setVisible(True)
        self._set_video_muted(bool(muted))

        url = (QUrl(source) if is_url
               else QUrl.fromLocalFile(str(Path(source).resolve())))
        self._video_player.setSource(url)
        if self._video_split:
            self._video_sound.setSource(QUrl(audio_source))
        self._suspend_skill_map_for_media()
        self._hud_cam_stack.setCurrentIndex(2)
        self._video_on = True
        self._sync_mic_for_video()
        self._video_last_sync_seek = 0.0
        self._video_player.play()
        if self._video_split:
            self._video_sound.play()
            self._video_sync.start()

    def _on_image_open(self, path: str, title: str) -> None:
        pixmap = QPixmap(path)
        if pixmap.isNull():
            self._log.append_log(
                f"SYS: '{Path(path).name}' tidak dapat ditampilkan — format gambar tidak didukung."
            )
            return

        self._cam_stop.set()
        if self._video_sync:
            self._video_sync.stop()
        for p in (self._video_player, self._video_sound):
            if p:
                p.stop()
                p.setSource(QUrl())
        self._video_split = False
        self._video_kind = "image"
        self._set_video_muted(True)
        self._video_mute_btn.setVisible(False)

        if self._video_item is not None:
            self._video_item.setVisible(False)
        self._image_item.setPixmap(pixmap)
        self._image_item.setVisible(True)
        self._video_title.setText(f"◧  {(title[:44] if title else 'GAMBAR')}")
        self._suspend_skill_map_for_media()
        self._hud_cam_stack.setCurrentIndex(2)
        self._video_on = True
        self._sync_mic_for_video()
        self._fit_video()

    def _fit_video(self, *_a) -> None:
        if not self._video_widget:
            return
        try:
            showing_image = self._image_item.isVisible()
            item = self._image_item if showing_image else self._video_item
            if item is None:
                return
            native = (QSizeF(self._image_item.pixmap().size()) if showing_image
                      else self._video_item.nativeSize())
            if native.isEmpty():
                return
            view = self._video_widget.viewport().size()
            scale = min(view.width() / native.width(),
                        view.height() / native.height())
            if showing_image:
                item.setScale(min(scale, 2.0))
            else:
                item.setSize(QSizeF(native.width() * scale,
                                    native.height() * scale))
            self._video_scene.setSceneRect(item.sceneBoundingRect())
            self._video_widget.centerOn(item)
        except Exception:
            pass

    def _on_video_close(self) -> None:
        if self._video_sync:
            self._video_sync.stop()
        for p in (self._video_player, self._video_sound):
            if p:
                p.stop()
                p.setSource(QUrl())
        self._video_split = False
        self._video_on = False
        self._video_kind = ""
        self._image_item.setVisible(False)
        self._image_item.setPixmap(QPixmap())
        if self._video_item is not None:
            self._video_item.setVisible(True)
        self._video_mute_btn.setVisible(True)
        self._hud_cam_stack.setCurrentIndex(0)
        self._sync_mic_for_video()
        self._restore_skill_map_after_media()

    def _apply_video_audio_device(self) -> None:
        if not HAVE_VIDEO or not (self._video_audio or self._video_sound_out):
            return
        try:
            from PyQt6.QtMultimedia import QMediaDevices
            from memory.config_manager import get_output_device
            want = (get_output_device() or "").strip().lower()
            chosen = QMediaDevices.defaultAudioOutput()
            if want:
                for dev in QMediaDevices.audioOutputs():
                    desc = (dev.description() or "").strip().lower()
                    if desc == want or want in desc or desc in want:
                        chosen = dev
                        break
            if chosen is not None and not chosen.isNull():
                changed = False
                if self._video_audio and self._video_audio.device().id() != chosen.id():
                    self._video_audio.setDevice(chosen)
                    changed = True
                if self._video_sound_out and self._video_sound_out.device().id() != chosen.id():
                    self._video_sound_out.setDevice(chosen)
                    changed = True
                if changed:
                    print(f"[Video] audio device: {chosen.description()}")
        except Exception as e:
            print(f"[Video] audio device bind failed: {e}")

    def _set_video_muted(self, muted: bool) -> None:
        muted = bool(muted)
        if not muted:
            self._apply_video_audio_device()
        if self._video_audio:
            if not muted:
                self._video_audio.setVolume(1.0)
            self._video_audio.setMuted(muted)
        if self._video_sound_out:
            if not muted:
                self._video_sound_out.setVolume(1.0)
            self._video_sound_out.setMuted(muted)
        if (not muted and self._video_split and self._video_sound
                and self._video_player
                and self._video_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
                and self._video_sound.playbackState() != QMediaPlayer.PlaybackState.PlayingState):
            try:
                self._video_sound.play()
            except Exception:
                pass
        try:
            active_p = self._video_sound if self._video_split else self._video_player
            st = active_p.playbackState().name if active_p else "none"
            mst = active_p.mediaStatus().name if active_p else "none"
            ms = active_p.position() if active_p else -1
            ms_v = self._video_player.position() if self._video_player else -1
            print(f"[Video] sound={'OFF' if muted else 'ON'} split={self._video_split} state={st} status={mst} audio_ms={ms} video_ms={ms_v}")
        except Exception:
            pass
        self._sync_video_mute_btn()
        self._sync_mic_for_video()

    def _on_video_mute(self, muted: bool) -> None:
        self._set_video_muted(muted)

    def _sync_mic_for_video(self) -> None:
        sound_on = bool(self._video_on and self._video_sound_out
                        and not self._video_sound_out.isMuted())
        if sound_on and not self._muted:
            self._video_auto_muted = True
            self._set_muted(True, "Suara video menyala — matikan suara video, tutup, "
                                  "atau tekan F4 untuk berbicara. Ketik tetap aktif.")
        elif not sound_on and self._video_auto_muted:
            self._video_auto_muted = False
            self._set_muted(False, "Video sudah senyap kembali.")

    def _sync_video_sound(self) -> None:
        if not (self._video_split and self._video_sound and self._video_player):
            return
        try:
            if self._video_player.playbackState() != QMediaPlayer.PlaybackState.PlayingState:
                return
            busy = (
                QMediaPlayer.MediaStatus.NoMedia,
                QMediaPlayer.MediaStatus.LoadingMedia,
                QMediaPlayer.MediaStatus.BufferingMedia,
                QMediaPlayer.MediaStatus.StalledMedia,
            )
            a_st = self._video_sound.mediaStatus()
            v_st = self._video_player.mediaStatus()
            if a_st in busy or v_st in busy:
                return
            if self._video_sound.playbackState() != QMediaPlayer.PlaybackState.PlayingState:
                self._video_sound.play()
                return
            if not self._video_sound.isSeekable():
                return
            a_pos = self._video_sound.position()
            v_pos = self._video_player.position()
            if a_pos <= 0 and v_pos < 3000:
                return
            drift = a_pos - v_pos
            if abs(drift) <= 2500:
                return
            import time as _t
            now = _t.monotonic()
            if now - getattr(self, "_video_last_sync_seek", 0.0) < 5.0:
                return
            self._video_last_sync_seek = now
            self._video_sound.setPosition(v_pos)
            print(f"[Video] resync audio {a_pos}ms -> {v_pos}ms (drift={drift}ms)")
        except Exception:
            pass

    def _sync_video_mute_btn(self) -> None:
        out = self._video_sound_out if self._video_split else self._video_audio
        muted = bool(out and out.isMuted())
        if hasattr(self._video_mute_btn, "set_look"):
            if muted:
                self._video_mute_btn.set_look("sound_off", "SUARA MATI", C.AMB)
            else:
                self._video_mute_btn.set_look("sound_on", "SUARA NYALA", C.GREEN)
        else:
            self._video_mute_btn.setText("SUARA MATI" if muted else "SUARA NYALA")

    def _toggle_video_mute(self) -> None:
        out = self._video_sound_out if self._video_split else self._video_audio
        if out:
            self._set_video_muted(not out.isMuted())

    def _on_video_sound_error(self, *_a) -> None:
        err = ""
        try:
            err = self._video_sound.errorString() if self._video_sound else ""
        except Exception:
            pass
        msg = f"Audio video gagal diputar{(' — ' + err) if err else ''}."
        print(f"[Video] sound error: {msg}")
        try:
            self._log.append_log(f"SYS: {msg}")
        except Exception:
            pass

    def _on_video_error(self, *_a) -> None:
        err = ""
        try:
            err = self._video_player.errorString()
        except Exception:
            pass
        self._log.append_log(f"SYS: Video tidak dapat diputar{(' — ' + err) if err else ''}.")
        self._on_video_close()

    def stop_video(self) -> None:
        self._video_close_sig.emit()

    def video_is_playing(self) -> bool:
        return bool(self._video_on)

    def _on_video_position(self, ms: int) -> None:
        self._video_pos_ms = int(ms)

    def _on_video_duration(self, ms: int) -> None:
        self._video_dur_ms = int(ms)

    def _on_video_playback(self, state) -> None:
        self._video_paused = state == QMediaPlayer.PlaybackState.PausedState

    def _on_video_seek(self, seconds: float, relative: bool) -> None:
        p = self._video_player
        if not (HAVE_VIDEO and p and self._video_on and getattr(self, "_video_kind", "") == "video"):
            return
        target = p.position() + seconds * 1000 if relative else seconds * 1000
        duration = p.duration()
        if duration > 0:
            target = min(target, max(0, duration - 500))
        target = int(max(0, target))
        p.setPosition(target)
        if self._video_split and self._video_sound:
            self._video_sound.setPosition(target)
        self._video_pos_ms = target

    def _on_video_pause(self, paused: bool) -> None:
        if not (HAVE_VIDEO and self._video_player and self._video_on
                and getattr(self, "_video_kind", "") == "video"):
            return
        players = [self._video_player] + ([self._video_sound] if self._video_split and self._video_sound else [])
        for player in players:
            player.pause() if paused else player.play()
        if self._video_split and self._video_sync:
            if paused:
                self._video_sync.stop()
            else:
                self._video_sync.start()

    def video_state(self) -> dict:
        kind = getattr(self, "_video_kind", "") if self._video_on else ""
        return {"kind": kind,
                "position": getattr(self, "_video_pos_ms", 0) / 1000.0,
                "duration": getattr(self, "_video_dur_ms", 0) / 1000.0,
                "paused": bool(getattr(self, "_video_paused", False))}

    # ------------------------------------------------------------------
    # Icon generation — arc-reactor style, rendered with Pillow
    # ------------------------------------------------------------------
    @staticmethod
    def _build_latoel_icon(out_path: Path) -> bool:
        try:
            import math
            import PIL.Image
            import PIL.ImageDraw
            import PIL.ImageFilter
        except ImportError:
            return False

        CYAN   = (0, 212, 255)
        DIM    = (0, 100, 140)
        DARK   = (0, 6, 10)
        GLOW   = (0, 160, 200)
        WHITE  = (220, 240, 255)

        def _render(sz: int) -> PIL.Image.Image:
            S  = sz * 4
            img = PIL.Image.new("RGBA", (S, S), (0, 0, 0, 0))
            d   = PIL.ImageDraw.Draw(img)
            cx = cy = S // 2

            R = S // 2 - 2
            d.ellipse([cx-R, cy-R, cx+R, cy+R], fill=(*DARK, 255))

            lw = max(2, S // 40)
            d.ellipse([cx-R, cy-R, cx+R, cy+R],
                      outline=(*CYAN, 220), width=lw)

            R2 = int(R * 0.72)
            d.ellipse([cx-R2, cy-R2, cx+R2, cy+R2],
                      outline=(*DIM, 180), width=max(1, lw // 2))

            R_inner = int(R * 0.30)
            R_outer = int(R * 0.62)
            spoke_w = max(1, S // 80)
            for i in range(6):
                angle = math.radians(i * 60 - 30)
                x1 = cx + int(R_inner * math.cos(angle))
                y1 = cy + int(R_inner * math.sin(angle))
                x2 = cx + int(R_outer * math.cos(angle))
                y2 = cy + int(R_outer * math.sin(angle))
                d.line([x1, y1, x2, y2], fill=(*GLOW, 200), width=spoke_w)

            for i in range(6):
                angle = math.radians(i * 60)
                for dr in range(lw * 2):
                    rx = (R - lw - dr)
                    d.point(
                        [cx + int(rx * math.cos(angle)),
                         cy + int(rx * math.sin(angle))],
                        fill=(*WHITE, 220),
                    )

            Ri = int(R * 0.26)
            d.ellipse([cx-Ri, cy-Ri, cx+Ri, cy+Ri],
                      outline=(*CYAN, 255), width=max(2, lw))

            glow_layer = PIL.Image.new("RGBA", (S, S), (0, 0, 0, 0))
            gd = PIL.ImageDraw.Draw(glow_layer)
            Rc = int(R * 0.13)
            gd.ellipse([cx-Rc*2, cy-Rc*2, cx+Rc*2, cy+Rc*2],
                       fill=(*CYAN, 110))
            glow_layer = glow_layer.filter(PIL.ImageFilter.GaussianBlur(S // 14))
            img = PIL.Image.alpha_composite(img, glow_layer)
            d   = PIL.ImageDraw.Draw(img)

            d.ellipse([cx-Rc, cy-Rc, cx+Rc, cy+Rc], fill=(*WHITE, 255))

            return img.resize((sz, sz), PIL.Image.LANCZOS)

        try:
            sizes  = [256, 128, 64, 48, 32, 16]
            frames = [_render(s) for s in sizes]
            frames[0].save(
                out_path,
                format="ICO",
                append_images=frames[1:],
                sizes=[(s, s) for s in sizes],
            )
            return True
        except Exception as e:
            print(f"[Shortcut] ⚠️  Icon generation failed: {e}")
            return False

    @staticmethod
    def _create_lnk_windows(lnk: str, target: str, args: str,
                             work_dir: str, icon_loc: str) -> None:
        """Write a Windows .lnk via COM (pywin32), falling back to a cscript
        VBS script when pywin32 is missing or unregistered. Raises on failure
        and verifies the file exists — the caller must never report success
        for a shortcut that is not actually on disk."""
        try:
            from win32com.client import Dispatch   # type: ignore
            sh = Dispatch("WScript.Shell")
            sc = sh.CreateShortCut(lnk)
            sc.TargetPath       = target
            sc.Arguments        = f'"{args}"' if args else ""
            sc.WorkingDirectory = work_dir
            sc.Description      = "Latoel Nexus - Command Center"
            sc.IconLocation     = icon_loc
            sc.save()
        except Exception:
            # pywin32 absent or broken (see setup.py's postinstall warning) —
            # build the .lnk with WScript.Shell through cscript, whose exit
            # code and stderr we can check (wscript swallows every error).
            def _q(s: str) -> str:   # escape quotes inside VBS string literals
                return s.replace('"', '""')

            lines = [
                'Set ws = CreateObject("WScript.Shell")',
                f'Set sc = ws.CreateShortcut("{_q(lnk)}")',
                f'sc.TargetPath = "{_q(target)}"',
            ]
            if args:
                lines.append(f'sc.Arguments = Chr(34) & "{_q(args)}" & Chr(34)')
            lines += [
                f'sc.WorkingDirectory = "{_q(work_dir)}"',
                'sc.Description = "Latoel Nexus - Command Center"',
                f'sc.IconLocation = "{_q(icon_loc)}"',
                'sc.Save',
            ]
            import tempfile
            fd, tmp = tempfile.mkstemp(suffix=".vbs")
            try:
                # UTF-16 (with BOM) so cscript reads non-ASCII paths correctly.
                with os.fdopen(fd, "w", encoding="utf-16") as f:
                    f.write("\n".join(lines))
                proc = subprocess.run(
                    ["cscript.exe", "//nologo", tmp],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=15,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            finally:
                try:
                    os.unlink(tmp)
                except Exception:
                    pass
            if proc.returncode != 0:
                why = (proc.stderr or proc.stdout or "").strip()
                raise RuntimeError(
                    f"cscript gagal ({proc.returncode}): {why or 'tanpa output'}")

        if not os.path.isfile(lnk):
            raise RuntimeError(f"file pintasan tidak muncul di {lnk}")

    @staticmethod
    def _get_desktop_dir() -> Path:
        home = Path.home()
        _os = platform.system()

        if _os == "Windows":
            try:
                import ctypes
                from ctypes import wintypes

                class _GUID(ctypes.Structure):
                    _fields_ = [("Data1", wintypes.DWORD),
                                ("Data2", wintypes.WORD),
                                ("Data3", wintypes.WORD),
                                ("Data4", ctypes.c_ubyte * 8)]

                fid = _GUID(0xB4BFCC3A, 0xDB2C, 0x424C,
                            (ctypes.c_ubyte * 8)(0xB0, 0x29, 0x7F, 0xE9,
                                                 0x9A, 0x87, 0xC6, 0x41))
                buf = ctypes.c_wchar_p()
                if ctypes.windll.shell32.SHGetKnownFolderPath(
                        ctypes.byref(fid), 0, None, ctypes.byref(buf)) == 0:
                    p = Path(buf.value)
                    ctypes.windll.ole32.CoTaskMemFree(buf)
                    if p.is_dir():
                        return p
            except Exception:
                pass

            try:
                import winreg
                with winreg.OpenKey(
                        winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion"
                        r"\Explorer\User Shell Folders") as key:
                    val, _t = winreg.QueryValueEx(key, "Desktop")
                p = Path(os.path.expandvars(val))
                if p.is_dir():
                    return p
            except Exception:
                pass

        elif _os == "Linux":
            try:
                out = subprocess.run(["xdg-user-dir", "DESKTOP"],
                                     capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
                p = Path(out.stdout.strip())
                if out.stdout.strip() and p != home and p.is_dir():
                    return p
            except Exception:
                pass
            try:
                cfg = home / ".config" / "user-dirs.dirs"
                for line in cfg.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line.startswith("XDG_DESKTOP_DIR"):
                        val = line.split("=", 1)[1].strip().strip('"')
                        p = Path(val.replace("$HOME", str(home)))
                        if p != home and p.is_dir():
                            return p
            except Exception:
                pass

        return home / "Desktop"

    def _shortcut_icon_path(self) -> Path:
        """The .ico for the desktop shortcut, matching the app's own icon:
        assets/window_icon.ico, else assets/window_icon.png or
        assets/custom_logo.png converted to a multi-size .ico (cached in
        config/shortcut.ico, rebuilt when the source picture is newer), else
        the painted config/latoel.ico emblem. A Windows .lnk cannot point at
        a .png directly, hence the conversion."""
        ico = ASSETS_DIR / "window_icon.ico"
        if ico.is_file():
            return ico

        src = next((p for p in (ASSETS_DIR / "window_icon.png",
                                ASSETS_DIR / "custom_logo.png")
                    if p.is_file()), None)
        if src is not None:
            cache = CONFIG_DIR / "shortcut.ico"
            try:
                if (not cache.is_file()
                        or cache.stat().st_mtime < src.stat().st_mtime):
                    import PIL.Image
                    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
                    im = PIL.Image.open(src).convert("RGBA")
                    sizes  = [256, 128, 64, 48, 32, 16]
                    frames = [im.resize((s, s), PIL.Image.LANCZOS) for s in sizes]
                    frames[0].save(cache, format="ICO",
                                   append_images=frames[1:],
                                   sizes=[(s, s) for s in sizes])
                if cache.is_file():
                    return cache
            except Exception as e:
                print(f"[Shortcut] ⚠️  Icon conversion failed: {e}")

        latoel = CONFIG_DIR / "latoel.ico"
        if not latoel.is_file():
            self._build_latoel_icon(latoel)
        return latoel

    def _cleanup_legacy_shortcut(self, old: Path) -> None:
        """Remove a launcher left over from the old J.A.R.V.I.S name so the
        desktop does not carry two shortcuts for the same app. Only ever
        touches the legacy path — the new shortcut's target and icon are
        untouched. Failures are logged, never raised."""
        try:
            if old.is_file():
                old.unlink()
            elif (old.is_dir()
                    and (old / "Contents" / "MacOS" / "JARVIS").is_file()):
                # A macOS .app bundle we built earlier — verify it is ours
                # before removing the whole directory tree.
                import shutil
                shutil.rmtree(old)
            else:
                return
            self._log.append_log(f"SYS: Pintasan lama dihapus — {old.name}")
        except Exception as e:
            self._log.append_log(f"SYS: Pintasan lama gagal dihapus — {e}")

    def _create_desktop_shortcut(self):
        import stat as _stat
        script  = BASE_DIR / "main.py"
        python  = Path(sys.executable)

        try:
            _os     = platform.system()
            desktop = self._get_desktop_dir()
            # The ~/Desktop fallback may not exist yet (e.g. after a desktop
            # redirection was removed) — make sure the folder is there.
            desktop.mkdir(parents=True, exist_ok=True)
            ico_path = self._shortcut_icon_path()

            if _os == "Windows":
                if getattr(sys, "frozen", False):
                    # Packaged build: the executable is the app itself.
                    target, args, work_dir = str(python), "", str(BASE_DIR)
                else:
                    if not script.is_file():
                        raise FileNotFoundError(
                            f"main.py tidak ditemukan di {script}")
                    pythonw = python.parent / "pythonw.exe"
                    target  = str(pythonw if pythonw.exists() else python)
                    args, work_dir = str(script), str(script.parent)
                lnk      = str(desktop / "L.A.T.O.E.L.lnk")
                icon_loc = str(ico_path) if ico_path.is_file() else f"{target},0"
                self._create_lnk_windows(lnk, target, args, work_dir, icon_loc)
                made = lnk
                self._cleanup_legacy_shortcut(desktop / "J.A.R.V.I.S.lnk")

            elif _os == "Darwin":
                app     = desktop / "L.A.T.O.E.L.app"
                mac_dir = app / "Contents" / "MacOS"
                res_dir = app / "Contents" / "Resources"
                mac_dir.mkdir(parents=True, exist_ok=True)
                res_dir.mkdir(exist_ok=True)

                launcher = mac_dir / "LATOEL"
                launcher.write_text(
                    "#!/usr/bin/env bash\n"
                    f'cd "{script.parent}"\n'
                    f'exec "{python}" "{script}"\n'
                )
                launcher.chmod(launcher.stat().st_mode
                               | _stat.S_IEXEC | _stat.S_IXGRP | _stat.S_IXOTH)

                (app / "Contents" / "Info.plist").write_text(
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                    '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                    '<plist version="1.0"><dict>\n'
                    '  <key>CFBundleExecutable</key><string>LATOEL</string>\n'
                    '  <key>CFBundleIdentifier</key>'
                    '<string>com.latoel.assistant</string>\n'
                    '  <key>CFBundleName</key><string>L.A.T.O.E.L</string>\n'
                    '  <key>CFBundlePackageType</key><string>APPL</string>\n'
                    '  <key>CFBundleVersion</key><string>1.0</string>\n'
                    '</dict></plist>\n'
                )

                try:
                    import PIL.Image
                    icns = res_dir / "AppIcon.icns"
                    PIL.Image.open(ico_path).save(icns, format="ICNS")
                    plist = app / "Contents" / "Info.plist"
                    txt = plist.read_text()
                    plist.write_text(
                        txt.replace(
                            '</dict></plist>',
                            '  <key>CFBundleIconFile</key>'
                            '<string>AppIcon</string>\n</dict></plist>\n',
                        )
                    )
                except Exception:
                    pass
                made = str(app)
                self._cleanup_legacy_shortcut(desktop / "J.A.R.V.I.S.app")

            else:
                png_path = ico_path.with_suffix(".png")
                if not png_path.exists() and ico_path.exists():
                    try:
                        import PIL.Image
                        PIL.Image.open(ico_path).resize(
                            (256, 256), PIL.Image.LANCZOS
                        ).save(png_path, format="PNG")
                    except Exception:
                        png_path = ico_path

                icon_line = f"Icon={png_path}\n" if png_path.exists() else ""
                desk = desktop / "L.A.T.O.E.L.desktop"
                desk.write_text(
                    "[Desktop Entry]\n"
                    "Name=L.A.T.O.E.L\n"
                    f"Exec={python} {script}\n"
                    f"Path={script.parent}\n"
                    "Type=Application\n"
                    "Terminal=false\n"
                    "Categories=Utility;\n"
                    + icon_line
                )
                desk.chmod(desk.stat().st_mode | 0o755)
                made = str(desk)
                self._cleanup_legacy_shortcut(desktop / "J.A.R.V.I.S.desktop")

            self._log.append_log(f"SYS: Pintasan desktop dibuat — {made}")
        except Exception as e:
            self._log.append_log(f"ERR: Gagal membuat pintasan — {e}")

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_side_columns()
        cw = self.centralWidget()
        for ov in self._popups():
            if ov.isVisible():
                self._fit_popup(ov)
        pw = _CameraPreview._W
        ph = self._cam_preview.height() or _CameraPreview._H
        self._cam_preview.setGeometry(
            cw.width() - self._right_panel.width() - pw - 22,
            cw.height() - ph - 28,
            pw, ph,
        )
        if hasattr(self, '_clipboard_panel') and self._clipboard_panel.isVisible():
            self._position_clipboard_panel()
        if hasattr(self, '_quick_drawer') and self._quick_drawer.isVisible():
            self._position_quick_drawer()
        if hasattr(self, '_ctrl_drawer') and self._ctrl_drawer.isVisible():
            self._position_ctrl_drawer()
        if hasattr(self, '_file_drawer') and self._file_drawer.isVisible():
            self._position_file_drawer()
        sm = getattr(self, '_skill_map_overlay', None)
        if getattr(self, '_skill_map_active', False) or (sm is not None and sm.isVisible()):
            self._fit_skill_map()
        ch = getattr(self, '_control_hub_overlay', None)
        if getattr(self, '_hub_active', False) or (ch is not None and ch.isVisible()):
            self._fit_control_hub()
        self._fit_video()
        self._fit_edge_tabs()
        QTimer.singleShot(0, self._update_connectors)

    def _update_metrics(self):
        snap = _metrics.snapshot()

        cpu, mem = snap["cpu"], snap["mem"]
        self._g_cpu.set_value(cpu, f"{cpu:.0f}%")
        self._g_mem.set_value(mem, f"{mem:.0f}%")

        gpu = snap["gpu"]
        if gpu >= 0:
            self._g_gpu.set_value(gpu, f"{gpu:.0f}%")
        else:
            self._g_gpu.set_value(0, "N/A")

        tmp = snap["tmp"]
        self._row_temp.set_value(f"{tmp:.0f} °C" if tmp >= 0 else "N/A")

        if hasattr(self, "_g_disk"):
            try:
                root = os.environ.get("SystemDrive", "C:") + "\\" if _OS == "Windows" else "/"
                du = psutil.disk_usage(root)
                self._g_disk.set_value(du.percent, f"{du.percent:.0f}%")
            except Exception:
                self._g_disk.set_value(0, "N/A")

        net = snap["net"]
        self._net_spark.push(net)
        rate = f"{net * 1024:.0f} KB/s" if net < 1.0 else f"{net:.1f} MB/s"
        self._net_panel.set_code(rate)
        self._row_net.set_value(rate)
        try:
            self.hud.set_readouts(cpu, mem, rate)
        except Exception:
            pass
        try:
            self._subsys.set_metrics(cpu, mem, net)
        except Exception:
            pass

        try:
            elapsed = time.time() - psutil.boot_time()
            h = int(elapsed // 3600)
            m = int((elapsed % 3600) // 60)
            self._row_uptime.set_value(f"{h:02d}:{m:02d}", "GREEN")
        except Exception:
            self._row_uptime.set_value("--:--", "GREEN")

        try:
            self._row_proc.set_value(str(len(psutil.pids())))
        except Exception:
            self._row_proc.set_value("--")
        self._update_connectors()

    def _build_header(self) -> QWidget:
        w = HeaderBar()
        w.setFixedHeight(58)
        self._header = w
        lay = QHBoxLayout(w)
        lay.setContentsMargins(14, 6, 14, 8)
        lay.setSpacing(10)

        # Left container (logo + name) and right container (clock + date)
        # share stretch 1 on either side of the fixed-width chip (stretch 0),
        # so `[ • MENDENGARKAN ]` lands exactly on the window's horizontal
        # centre — the same vertical axis as the "LATOEL - ASISTEN AI"
        # identity line painted under the HUD core by HudCanvas.
        left_box = QHBoxLayout()
        left_box.setSpacing(10)
        self._arc_logo = ArcLogo()
        left_box.addWidget(self._arc_logo)

        name_col = QVBoxLayout()
        name_col.setSpacing(0)
        display = self._assistant_name.upper()
        self._title_lbl = QLabel(display)
        self._title_lbl.setFont(px_font(19, QFont.Weight.Light, spacing=3.5))
        self._title_lbl.setStyleSheet(f"color: {C.WHITE}; background: transparent;")
        self._title_lbl.setToolTip(self._subtitle(display))
        name_col.addWidget(self._title_lbl)
        # "LATOEL" lives on the identity line under the radar now, so the
        # header subtitle keeps only the tagline — no repeated branding.
        self._sub_lbl = QLabel("SISTEM AI PRIBADI")
        self._sub_lbl.setFont(px_font(9, QFont.Weight.DemiBold, spacing=2.2))
        self._sub_lbl.setStyleSheet(f"color: {C.PRI_DIM}; background: transparent;")
        name_col.addWidget(self._sub_lbl)
        left_box.addLayout(name_col)
        left_box.addStretch()
        lay.addLayout(left_box, stretch=1)

        self._state_chip = StateChip()
        self._state_chip.setFixedSize(372, 36)
        self._state_chip.bind_level_source(lambda: float(getattr(self.hud, "_amp_disp", 0.0)))
        lay.addWidget(self._state_chip, stretch=0)

        clock_col = QVBoxLayout()
        clock_col.setSpacing(0)
        self._clock_lbl = QLabel("00:00:00")
        self._clock_lbl.setFont(px_font(22, QFont.Weight.Light, mono=True, spacing=1))
        self._clock_lbl.setStyleSheet(f"color: {C.WHITE}; background: transparent;")
        self._clock_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        clock_col.addWidget(self._clock_lbl)
        self._date_lbl = QLabel("")
        self._date_lbl.setFont(px_font(9, QFont.Weight.DemiBold, spacing=1.6))
        self._date_lbl.setStyleSheet(f"color: {C.PRI_DIM}; background: transparent;")
        self._date_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        clock_col.addWidget(self._date_lbl)
        right_box = QHBoxLayout()
        right_box.setSpacing(10)
        right_box.addStretch()
        right_box.addLayout(clock_col)
        lay.addLayout(right_box, stretch=1)
        return w

    def _tick_clock(self):
        self._clock_lbl.setText(time.strftime("%H:%M:%S"))
        self._date_lbl.setText(time.strftime("%a %d %b %Y"))

    @staticmethod
    def _subtitle(display: str) -> str:
        return ("Just A Rather Very Intelligent System"
                if display.replace(".", "") == "JARVIS" else "Asisten AI Pribadi")

    def _fit_side_columns(self) -> None:
        # 27% / 46% / 27% of the usable width (the body's margins and gaps
        # are taken out first). Both side columns get the SAME width and
        # minimum so the centre column sits exactly on the midline.
        W = self.width()
        usable = max(600, W - 32)
        side = max(230, min(400, int(usable * 0.27)))
        if hasattr(self, "_left_panel"):
            self._left_panel.setFixedWidth(side)
        if hasattr(self, "_right_panel"):
            self._right_panel.setFixedWidth(side)
        # Retired old 3-column dashboard: never auto-show _left_panel cards.
        # _left_panel is strictly used as the closable TUGAS drawer.
        QTimer.singleShot(0, self._update_connectors)

    def _refresh_identity_rows(self) -> None:
        try:
            from memory.config_manager import get_provider_mode, get_voice
            mode = str(get_provider_mode() or "gemini")
            engine = "GEMINI LIVE" if mode == "gemini" else f"LOKAL {mode.upper()}"
            voice = str(get_voice() or "--").upper()
        except Exception:
            engine, voice = "GEMINI LIVE", "--"
        self._engine_label = engine
        if hasattr(self, "_row_engine"):
            self._row_engine.set_value(engine, "PRI")
            self._row_voice.set_value(voice)
        self._refresh_status_strip()

    def _refresh_status_strip(self) -> None:
        if not hasattr(self, "_status_strip"):
            return
        mic = ("MIK · BISU", "MUTED_C") if self._muted else ("MIK · AKTIF", "GREEN")
        self._status_strip.set_items([
            (f"MESIN · {getattr(self, '_engine_label', 'GEMINI LIVE')}", "GREEN"),
            mic,
            (f"PROTOKOL · {APP_PROTOCOL}", "PRI"),
        ])

    def _build_left_panel(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        w.setFixedWidth(_LEFT_W)
        w.setMinimumWidth(230)   # same floor as the right column
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        sysp = HoloPanel("SISTEM", "AKTIF")
        self._sys_panel = sysp
        sysp.set_side("left", 1)
        grid_w = QWidget()
        grid_w.setStyleSheet("background: transparent;")
        grid = QGridLayout(grid_w)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(2)
        self._g_cpu = RingGauge("CPU")
        self._g_mem = RingGauge("MEMORI")
        self._g_gpu = RingGauge("GPU")
        self._g_disk = RingGauge("DISK")
        for i, g in enumerate((self._g_cpu, self._g_mem, self._g_gpu, self._g_disk)):
            grid.addWidget(g, i // 2, i % 2)
        sysp.body.addWidget(grid_w)
        lay.addWidget(sysp)

        self._apps_panel = HoloPanel("JENDELA AKTIF", "")
        self._apps_panel.set_side("left", 2)
        self._app_tiles = AppTiles()
        self._app_tiles.picked.connect(self._focus_app)
        self._apps_panel.body.addWidget(self._app_tiles)
        self._apps_panel.setVisible(_OS == "Windows")
        self._apps_panel.setMaximumHeight(112)
        lay.addWidget(self._apps_panel)

        self._net_panel = HoloPanel("JARINGAN", "--")
        self._net_panel.set_side("left", 3)
        self._net_spark = Sparkline(samples=60, floor=0.25)
        self._net_panel.body.addWidget(self._net_spark)
        lay.addWidget(self._net_panel)

        stp = HoloPanel("STATUS", "")
        self._status_panel = stp
        stp.set_side("left", 4)
        os_name = {"Windows": "WINDOWS", "Darwin": "MACOS", "Linux": "LINUX"}.get(_OS, _OS.upper())
        self._row_uptime = DataRow("WAKTU AKTIF", "--:--", "GREEN")
        self._row_temp = DataRow("SUHU CPU", "--")
        self._row_proc = DataRow("PROSES", "--")
        self._row_net = DataRow("JARINGAN", "--")
        self._row_os = DataRow("PLATFORM", os_name)
        self._row_engine = DataRow("MESIN", "--", "PRI")
        self._row_voice = DataRow("SUARA", "--")
        for row in (self._row_uptime, self._row_temp, self._row_proc, self._row_net, self._row_os,
                    self._row_engine, self._row_voice):
            stp.body.addWidget(row)
        lay.addWidget(stp)

        self._tasks_panel = HoloPanel("TUGAS", "")
        self._tasks_panel.set_side("left", 5)
        rows_box = QWidget()
        rows_box.setStyleSheet("background: transparent;")
        rows_lay = QVBoxLayout(rows_box)
        rows_lay.setContentsMargins(0, 0, 4, 0)
        rows_lay.setSpacing(6)
        self._task_rows = []
        for _ in range(6):
            row = TaskRow()
            row.clicked.connect(self._open_task)
            row.delete_requested.connect(self._delete_task)
            row.open_requested.connect(self._open_task_file)
            row.hide()
            rows_lay.addWidget(row)
            self._task_rows.append(row)
        self._tasks_empty = QLabel("Belum ada tugas latar belakang.")
        self._tasks_empty.setFont(px_font(10))
        self._tasks_empty.setWordWrap(True)
        self._tasks_empty.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        rows_lay.addWidget(self._tasks_empty)
        rows_lay.addStretch()

        scroll = QScrollArea()
        scroll.setWidget(rows_box)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }" + scroll_css())
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setMinimumHeight(24)

        r_box = QWidget()
        r_box.setStyleSheet("background: transparent;")
        r_lay = QVBoxLayout(r_box)
        r_lay.setContentsMargins(0, 0, 4, 0)
        r_lay.setSpacing(6)
        self._routine_rows = []
        for _ in range(12):
            row = RoutineRow()
            row.clicked.connect(self._open_routine)
            row.toggled.connect(self._toggle_routine)
            row.delete_requested.connect(self._delete_routine)
            row.hide()
            r_lay.addWidget(row)
            self._routine_rows.append(row)
        self._routines_empty = QLabel("Belum ada rutinitas. Minta lewat suara — "
                                      "\"setiap hari kerja jam 08:30, kabari cuaca\".")
        self._routines_empty.setFont(px_font(10))
        self._routines_empty.setWordWrap(True)
        self._routines_empty.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        r_lay.addWidget(self._routines_empty)
        r_lay.addStretch()
        r_scroll = QScrollArea()
        r_scroll.setWidget(r_box)
        r_scroll.setWidgetResizable(True)
        r_scroll.setFrameShape(QFrame.Shape.NoFrame)
        r_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        r_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }" + scroll_css())
        r_scroll.viewport().setStyleSheet("background: transparent;")
        r_scroll.setMinimumHeight(24)

        self._tasks_stack = QStackedWidget()
        self._tasks_stack.setStyleSheet("background: transparent;")
        self._tasks_stack.addWidget(scroll)
        self._tasks_stack.addWidget(r_scroll)
        self._tasks_panel.body.addWidget(self._tasks_stack)

        # BERSIHKAN drops every finished task (SELESAI / BERHENTI) in one go.
        # Added before the view switch so the switch keeps the far-right spot;
        # HoloPanel elides the title, so nothing overlaps.
        self._tasks_clear = QPushButton("BERSIH")
        self._tasks_clear.setFixedSize(62, 20)
        self._tasks_clear.setFont(px_font(9, QFont.Weight.DemiBold))
        self._tasks_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self._tasks_clear.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._tasks_clear.setStyleSheet(btn_css("dim", align="center"))
        self._tasks_clear.setToolTip("Hapus semua tugas berstatus SELESAI atau BERHENTI")
        self._tasks_clear.clicked.connect(self._clear_finished_tasks)
        self._tasks_panel.add_header_widget(self._tasks_clear)

        self._panel_switch = QPushButton("RUTIN")
        self._panel_switch.setFixedSize(58, 20)
        self._panel_switch.setFont(px_font(9, QFont.Weight.DemiBold))
        self._panel_switch.setCursor(Qt.CursorShape.PointingHandCursor)
        self._panel_switch.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._panel_switch.setStyleSheet(btn_css("dim", align="center"))
        self._panel_switch.clicked.connect(self._flip_tasks_panel)
        self._tasks_panel.add_header_widget(self._panel_switch)

        self._tasks_close_btn = QPushButton("×")
        self._tasks_close_btn.setFixedSize(20, 20)
        self._tasks_close_btn.setFont(px_font(12, QFont.Weight.Bold))
        self._tasks_close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._tasks_close_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._tasks_close_btn.setStyleSheet(btn_css("dim", align="center"))
        self._tasks_close_btn.setToolTip("Tutup panel Tugas")
        self._tasks_close_btn.clicked.connect(self._hide_tasks_drawer)
        self._tasks_close_btn.hide()
        self._tasks_panel.add_header_widget(self._tasks_close_btn)
        lay.addWidget(self._tasks_panel, stretch=1)
        self._tasks_tmr = QTimer(self)
        self._tasks_tmr.timeout.connect(self._refresh_tasks)
        self._tasks_tmr.start(2000)
        self._refresh_identity_rows()
        return w

    def _flip_tasks_panel(self) -> None:
        to_routines = self._tasks_stack.currentIndex() == 0
        self._tasks_stack.setCurrentIndex(1 if to_routines else 0)
        # The card keeps its "TUGAS & RUTINITAS" title; the switch button
        # names the view it flips to, exactly as before.
        self._panel_switch.setText("TUGAS" if to_routines else "RUTINITAS")
        # BERSIHKAN only applies to tasks; routines have no SELESAI/BERHENTI.
        self._tasks_clear.setVisible(not to_routines)
        self._tasks_panel._place_header()
        self._refresh_tasks()

    def _refresh_routines(self) -> None:
        import time as _time
        try:
            from core.routines import desktop
            eng = desktop.engine()
            items = eng.list() if eng else []
        except Exception:
            eng, items = None, []

        def when(r: dict) -> str:
            try:
                text = eng.describe(r)
            except Exception:
                text = ""
            if r["trigger"]["type"] == "time" and r.get("next_ts") and r.get("enabled"):
                text = f"berikutnya {_time.strftime('%a %H:%M', _time.localtime(r['next_ts']))} · {text}"
            return text

        def order(r: dict):
            timed = r["trigger"]["type"] == "time"
            return (not r.get("enabled"), timed, float(r.get("next_ts") or 0) if timed else 0.0)

        items.sort(key=order)
        for i, row in enumerate(self._routine_rows):
            r = dict(items[i], _when=when(items[i])) if i < len(items) else None
            row.set_routine(r)
            row.setVisible(r is not None)
        self._routines_empty.setVisible(not items)
        on = sum(1 for r in items if r.get("enabled"))
        self._tasks_panel.set_code(f"{on} AKTIF" if items else "")

    def _toggle_routine(self, rid: str, enabled: bool) -> None:
        try:
            from core.routines import desktop
            eng = desktop.engine()
            if eng is None:
                return
            r = eng.update(rid, enabled=bool(enabled))
            if r.get("builtin") == "briefing":
                desktop.mirror_brief_switch(r["enabled"])
                self._update_brief_btn(r["enabled"])
        except Exception as e:
            self._log.append_log(f"SYS: Rutinitas tidak berubah — {e}")
        self._refresh_routines()

    def _open_routine(self, rid: str) -> None:
        import time as _time
        try:
            from core.routines import desktop
            eng = desktop.engine()
            r = eng.get(rid) if eng else None
        except Exception:
            eng, r = None, None
        if not r:
            return
        stamp = lambda ts: _time.strftime("%Y-%m-%d %H:%M", _time.localtime(ts))  # noqa: E731
        lines = [r["name"], "", f"Jadwal: {eng.describe(r)}"]
        if r["trigger"]["type"] == "time" and r.get("next_ts") and r.get("enabled"):
            lines.append(f"Berikutnya: {stamp(r['next_ts'])}")
        what = {"say": "Mengucapkan", "prompt": "Menjalankan", "task": "Tugas latar"}.get(r["kind"])
        if what and r.get("text"):
            lines.append(f"{what}: {r['text']}")
        for key, value in (r.get("options") or {}).items():
            if isinstance(value, list):
                lines.append(f"{key}:")
                lines += [f"  · {v}" for v in value]
            elif value not in ("", None):
                lines.append(f"{key}: {value}")
        state = "aktif" if r.get("enabled") else "nonaktif"
        lines.append(f"Status: {state}{' · ditahan saat jam tenang' if r.get('quiet') else ''}"
                     f" · dijalankan {int(r.get('runs') or 0)} kali")
        if r.get("last_run"):
            lines.append(f"Terakhir: {stamp(r['last_run'])} — {r.get('last_result') or ''}")
        lines += ["", "Ubah lewat suara — \"pindahkan ringkasan pagi ke jam 08:30\", "
                      "\"matikan pengingat harian\", \"ingatkan setiap Jumat jam 17:00\"."]
        self._show_content("RUTINITAS", "\n".join(lines)[:4000])

    def _refresh_tasks(self) -> None:
        """Repaint the 05 TUGAS rows. This runs on a 2-second timer, so nothing
        here may assume a record is well-formed: a task left by an older build,
        or a plugin job carrying fields agent tasks never have, must show or
        hide — never raise out of the timer. An empty list is the ordinary
        case, not an error."""
        if getattr(self, "_tasks_stack", None) is not None and self._tasks_stack.currentIndex() == 1:
            self._refresh_routines()
            return
        try:
            from core.tasks import desktop
            eng = desktop.engine()
            tasks = eng.list(12) if eng else []
        except Exception:
            tasks = []
        tasks = [t for t in tasks if isinstance(t, dict)]
        active = [t for t in tasks if t.get("status") in self._TASK_ACTIVE]
        # Active first, then the rest — told apart by status rather than by
        # `t not in active`, which compares whole dicts and would drop a
        # lookalike record twice over.
        shown = (active + [t for t in tasks
                           if t.get("status") not in self._TASK_ACTIVE])[:len(self._task_rows)]
        for i, row in enumerate(self._task_rows):
            task = shown[i] if i < len(shown) else None
            row.set_task(task)
            row.setVisible(task is not None)
        self._tasks_empty.setVisible(not shown)
        self._tasks_panel.set_code(f"{len(active)} AKTIF" if active else "")
        # BERSIHKAN is live only while something finished is on the list, so it
        # is never left clickable over an empty one.
        self._tasks_clear.setEnabled(any(t.get("status") in ("done", "cancelled") for t in tasks))

    def _open_task(self, tid: str) -> None:
        try:
            from core.tasks import desktop
            eng = desktop.engine()
            t = eng.get(tid) if eng else None
        except Exception:
            t = None
        if not t or not isinstance(t, dict):
            return
        status = str(t.get("status") or "")
        report_path = str(t.get("report") or "").strip()
        is_research = (t.get("kind") == "deep_research" or t.get("agent") == "research")
        if is_research:
            self._show_content("RISET MENDALAM", self._task_body_plugin(t)[:4000],
                               open_path=report_path if status == "done" else "")
            return
        if t.get("external"):
            self._show_content("TUGAS RENDER VIDEO", self._task_body_plugin(t)[:4000],
                               open_path=report_path if status == "done" else "")
            return
        if status == "done":
            body = f"{t.get('title') or ''}\n\n{(t.get('result') or '').strip()}"
            if report_path:
                body += f"\n\n— Laporan lengkap: {report_path}"
        else:
            _st = str(t.get("status_label") or "") or self._TASK_STATUS.get(status, status)
            used = t.get("used") or {}
            budget = t.get("budget") or {}
            head = (f"{t.get('title') or ''}\n\n{_st} · "
                    f"{float(used.get('seconds') or 0.0) / 60:.1f}/"
                    f"{budget.get('minutes') or 0} mnt · {used.get('rounds') or 0} putaran")
            if t.get("error"):
                head += f"\n{t['error']}"
            lines = [f"· {e.get('text') or ''}" for e in (t.get("events") or [])[-14:]
                     if e.get("kind") in ("progress", "tool", "note", "state", "finding")]
            body = head + "\n\n" + "\n".join(lines)
        self._show_content("TUGAS LATAR BELAKANG", body[:4000],
                           open_path=report_path if status == "done" else "")

    def _open_task_file(self, path_str: str) -> None:
        """Buka file hasil tugas (mis. laporan Word/Markdown Deep Research)."""
        p = Path(str(path_str or "").strip())
        if not str(path_str or "").strip() or not p.exists():
            self._log.append_log(f"ERR: File laporan tidak ditemukan — {path_str}")
            return
        try:
            import os
            if hasattr(os, "startfile"):
                os.startfile(str(p))
            else:
                import subprocess
                subprocess.Popen(["xdg-open", str(p)])
            self._log.append_log(f"SYS: Membuka laporan — {p.name}")
        except Exception as e:
            self._log.append_log(f"ERR: Gagal membuka laporan — {e}")

    def _task_body_plugin(self, t: dict) -> str:
        """Detail satu job plugin (render Remotion atau Deep Research) di panel TUGAS."""
        status = str(t.get("status") or "")
        is_research = (t.get("kind") == "deep_research" or t.get("agent") == "research")
        _st = str(t.get("status_label") or "").strip() or self._TASK_STATUS.get(status, status)
        detik = float((t.get("used") or {}).get("seconds") or 0.0)
        menit = (t.get("budget") or {}).get("minutes") or 0
        lines = [t.get("title") or ("Riset Mendalam" if is_research else "Job plugin"), "",
                 f"{_st} · {detik / 60:.1f} mnt · {menit} mnt perkiraan"]
        if t.get("folder_liputan"):
            lines.append(f"Folder: {t['folder_liputan']}")
        if t.get("rasio"):
            lines.append(f"Rasio: {t['rasio']}")
        if t.get("report"):
            lines.append(f"File: {t['report']}")
        if t.get("error"):
            lines.append(f"Penyebab: {t['error']}")
        if t.get("result"):
            lines.append(f"Hasil: {t['result']}")
        lines += [""] + [f"· {e.get('text') or ''}" for e in (t.get("events") or [])[-14:]
                         if e.get("kind") in ("progress", "tool", "note", "state", "finding")]
        if is_research:
            if status in self._TASK_ACTIVE:
                lines += ["", "Tekan × pada baris ini untuk membatalkan riset."]
            elif t.get("report"):
                lines += ["", "Klik BUKA LAPORAN di bawah (atau tombol BUKA pada baris TUGAS) untuk membuka file."]
            else:
                lines += ["", "File laporan belum tersimpan. Periksa log kesalahan atau pastikan folder Documents\\LatoelNexus dapat ditulis."]
        elif status in self._TASK_ACTIVE:
            lines += ["", "Hentikan: tekan × pada baris ini, atau ucapkan 'hentikan "
                          "render video'. Subproses Remotion ikut ditumbalkan dan MP4 "
                          "parsial dibuang, jadi render ulang langsung bisa dimulai "
                          "setelah file ditambah."]
        else:
            lines += ["", "Tekan × untuk menghapus baris ini; BERSIHKAN menghapus semua "
                          "yang sudah SELESAI/DIBATALKAN sekaligus."]
        return "\n".join(lines)

    def _delete_task(self, tid: str) -> None:
        """The × on a task row: remove it from the list and from disk, so it
        does not come back after a restart. An active task is cancelled first.

        For a plugin job — a Remotion render — that cancel is what carries the
        signal to the thread: its stop event fires, so the render's child
        processes are killed and the partial MP4 removed. Deleting the row
        stops the work instead of merely hiding it."""
        try:
            from core.tasks import desktop
            eng = desktop.engine()
            t = eng.get(tid) if eng else None
        except Exception as e:
            eng, t = None, None
            self._log.append_log(f"SYS: Tugas tidak terhapus — {e}")
        try:
            if eng is not None and eng.delete(tid):
                if (t or {}).get("external"):
                    self._log.append_log(
                        "SYS: Render dihentikan — barisnya dihapus dari panel TUGAS; "
                        "subproses Remotion dilepas di latar.")
                else:
                    self._log.append_log("SYS: Tugas dihapus dari daftar.")
            else:
                self._log.append_log("SYS: Tugas tidak terhapus — tidak ada di daftar.")
        except Exception as e:
            self._log.append_log(f"SYS: Tugas tidak terhapus — {e}")
        self._refresh_tasks()

    def _clear_finished_tasks(self) -> None:
        """BERSIHKAN: drop every SELESAI (done) / DIBATALKAN-BERHENTI (cancelled)
        task at once, then repaint the list. Reports on disk are kept.

        Safe over an empty list — the button is disabled there, but a task can
        still finish between the paint and the click — and one record that
        refuses to delete does not stop the others. Nothing here touches a
        running job: an active render stays exactly where it is."""
        removed, gagal = 0, 0
        try:
            from core.tasks import desktop
            eng = desktop.engine()
        except Exception as e:
            eng = None
            self._log.append_log(f"SYS: Gagal membersihkan tugas — {e}")
        if eng is not None:
            try:
                daftar = eng.list(1000)
            except Exception as e:
                daftar = []
                self._log.append_log(f"SYS: Daftar tugas tidak terbaca — {e}")
            for t in daftar:
                if not isinstance(t, dict) or t.get("status") not in ("done", "cancelled"):
                    continue
                try:
                    if eng.delete(t.get("id")):
                        removed += 1
                    else:
                        gagal += 1
                except Exception:
                    gagal += 1
        if removed:
            self._log.append_log(f"SYS: {removed} tugas SELESAI/BERHENTI dihapus.")
        elif gagal:
            self._log.append_log(f"SYS: {gagal} tugas tidak terhapus — coba lagi.")
        else:
            self._log.append_log("SYS: Tidak ada tugas SELESAI/BERHENTI yang perlu dibersihkan.")
        self._refresh_tasks()

    def _delete_routine(self, rid: str) -> None:
        """The × on a routine row. Built-in routines refuse deletion; the
        engine's error is shown in the log instead of crashing."""
        try:
            from core.routines import desktop
            eng = desktop.engine()
            if eng is not None and eng.remove(rid):
                self._log.append_log("SYS: Rutinitas dihapus.")
        except Exception as e:
            self._log.append_log(f"SYS: Rutinitas tidak terhapus — {e}")
        self._refresh_routines()

    def _build_right_panel(self) -> QWidget:
        """27% column — mirror of the left one: the conversational chat
        stream on top, the taller message box with its microphone at the
        bottom. The file drop zone moved to the dock's + FILE drawer;
        everything else keeps its old wiring."""
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        w.setFixedWidth(_RIGHT_W)
        w.setMinimumWidth(230)   # same floor as the left column
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        comm = HoloPanel("PERCAKAPAN", "ALIRAN")
        self._comm_panel = comm
        self._chat_close_btn = IconButton("close", 22)
        self._chat_close_btn.setToolTip("Tutup riwayat percakapan")
        self._chat_close_btn.clicked.connect(self._hide_chat_drawer)
        self._chat_close_btn.hide()
        comm.add_header_widget(self._chat_close_btn)
        self._log = LogWidget()
        comm.body.addWidget(self._log)
        lay.addWidget(comm, stretch=1)
        return w

    def _build_file_drawer(self) -> QWidget:
        """Dummy placeholder: drop zone kini dipasang langsung di bawah input perintah."""
        w = QWidget(self.centralWidget())
        w.hide()
        return w

    def _build_quick_drawer(self) -> QWidget:
        """Modern centered Nexus Icon Grid Hub for settings & tools."""
        self._BTN_PRI, self._BTN_DIM = btn_css("primary"), btn_css("dim")

        class _NexusHubTile(QPushButton):
            def __init__(self, icon_kind: str, title: str, slot, parent=None,
                         accent: str = ""):
                super().__init__(parent)
                self._kind = icon_kind
                self._title = title
                self._badge = ""
                self._active = False
                self._accent = accent
                self.setFixedSize(112, 90)
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                self.clicked.connect(slot)

            def setText(self, text: str) -> None:
                t = (text or "").upper()
                if "MULAI OTOMATIS:" in t:
                    self._active = t.endswith("ON")
                    self._badge = "AKTIF" if self._active else "NONAKTIF"
                elif "SEMBUNYIKAN" in t:
                    self._active = True
                    self._badge = "TERBUKA"
                elif "TAMPILKAN" in t:
                    self._active = False
                    self._badge = "TERSEMBUNYI"
                elif "RINGKASAN PAGI:" in t:
                    self._active = t.endswith("ON")
                    self._badge = "AKTIF" if self._active else "NONAKTIF"
                elif "MENGUNDUH" in t:
                    self._active = False
                    self._badge = "MENGUNDUH…"
                elif "UNDUH" in t:
                    self._active = False
                    self._badge = "UNDUH"
                elif "KATA PANGGILAN:" in t:
                    self._active = t.endswith("ON")
                    self._badge = "AKTIF" if self._active else "NONAKTIF"
                elif "TEKAN-BICARA:" in t:
                    self._active = not t.endswith("OFF")
                    self._badge = t.split(":", 1)[-1].strip() if self._active else "NONAKTIF"
                elif "HUD:" in t:
                    self._active = False
                    self._badge = "LOGO"
                self.update()

            def setStyleSheet(self, _css: str) -> None:
                # Keep Nexus tile vector styling intact when legacy callers update css.
                self.update()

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
                w, h = self.width(), self.height()
                hot = self.underMouse()
                pri = QColor(self._accent if self._accent else C.PRI)
                grn = QColor(C.GREEN)
                col = grn if self._active else pri

                # Glass tile background
                rect = QRectF(1.0, 1.0, w - 2.0, h - 2.0)
                bg = QColor(8, 30, 48, 232) if hot else QColor(5, 19, 32, 205)
                p.setBrush(bg)
                border_col = QColor(col.red(), col.green(), col.blue(),
                                    230 if hot else (150 if self._active else 72))
                p.setPen(QPen(border_col, 1.4 if hot else 1.0))
                p.drawRoundedRect(rect, CORNER_R, CORNER_R)

                # Soft top radial glow on hover / active
                if hot or self._active:
                    g = QRadialGradient(w / 2.0, 30.0, 46.0)
                    g.setColorAt(0.0, QColor(col.red(), col.green(), col.blue(), 46 if hot else 28))
                    g.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(g)
                    p.drawRoundedRect(rect, CORNER_R, CORNER_R)

                # Circular badge ring matching bottom dock icons
                cx, cy = w / 2.0, 32.0
                ring_r = 18.0
                p.setBrush(QColor(col.red(), col.green(), col.blue(), 22 if (hot or self._active) else 10))
                p.setPen(QPen(QColor(col.red(), col.green(), col.blue(),
                                   220 if hot else (175 if self._active else 95)), 1.25))
                p.drawEllipse(QPointF(cx, cy), ring_r, ring_r)

                # Monoline Nexus icon inside circle
                p.setBrush(Qt.BrushStyle.NoBrush)
                pen_ic = QPen(QColor(col.red(), col.green(), col.blue(), 255 if hot else 220),
                              1.6, Qt.PenStyle.SolidLine,
                              Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
                p.setPen(pen_ic)
                k = self._kind
                if k == "remote":
                    p.drawEllipse(QPointF(cx, cy), 3.0, 3.0)
                    p.drawArc(QRectF(cx - 8, cy - 8, 16, 16), 35 * 16, 110 * 16)
                    p.drawArc(QRectF(cx - 8, cy - 8, 16, 16), 215 * 16, 110 * 16)
                    p.drawArc(QRectF(cx - 12, cy - 12, 24, 24), 40 * 16, 100 * 16)
                    p.drawArc(QRectF(cx - 12, cy - 12, 24, 24), 220 * 16, 100 * 16)
                elif k == "shortcut":
                    p.drawRoundedRect(QRectF(cx - 11, cy - 9, 22, 14), 2, 2)
                    p.drawLine(QPointF(cx - 5, cy + 9), QPointF(cx + 5, cy + 9))
                    p.drawLine(QPointF(cx, cy + 5), QPointF(cx, cy + 9))
                    p.drawLine(QPointF(cx - 3, cy - 1), QPointF(cx + 3, cy - 5))
                    p.drawLine(QPointF(cx, cy - 5), QPointF(cx + 3, cy - 5))
                    p.drawLine(QPointF(cx + 3, cy - 5), QPointF(cx + 3, cy - 2))
                elif k == "power":
                    p.drawArc(QRectF(cx - 10, cy - 10, 20, 20), 120 * 16, 300 * 16)
                    p.drawLine(QPointF(cx, cy - 11), QPointF(cx, cy - 1))
                elif k == "customize":
                    p.drawLine(QPointF(cx - 11, cy - 6), QPointF(cx + 11, cy - 6))
                    p.drawLine(QPointF(cx - 11, cy + 1), QPointF(cx + 11, cy + 1))
                    p.drawLine(QPointF(cx - 11, cy + 8), QPointF(cx + 11, cy + 8))
                    p.setBrush(bg)
                    p.drawEllipse(QPointF(cx - 4, cy - 6), 3.0, 3.0)
                    p.drawEllipse(QPointF(cx + 5, cy + 1), 3.0, 3.0)
                    p.drawEllipse(QPointF(cx - 2, cy + 8), 3.0, 3.0)
                elif k == "audio":
                    p.drawArc(QRectF(cx - 10, cy - 9, 20, 20), 0, 180 * 16)
                    p.drawRoundedRect(QRectF(cx - 12, cy - 1, 5, 9), 2, 2)
                    p.drawRoundedRect(QRectF(cx + 7, cy - 1, 5, 9), 2, 2)
                elif k == "memory":
                    p.drawRoundedRect(QRectF(cx - 7, cy - 7, 14, 14), 2, 2)
                    p.drawRect(QRectF(cx - 3, cy - 3, 6, 6))
                    for d in (-4, 0, 4):
                        p.drawLine(QPointF(cx + d, cy - 7), QPointF(cx + d, cy - 11))
                        p.drawLine(QPointF(cx + d, cy + 7), QPointF(cx + d, cy + 11))
                        p.drawLine(QPointF(cx - 7, cy + d), QPointF(cx - 11, cy + d))
                        p.drawLine(QPointF(cx + 7, cy + d), QPointF(cx + 11, cy + d))
                elif k == "plugin":
                    p.drawRoundedRect(QRectF(cx - 7, cy - 4, 14, 9), 3, 3)
                    p.drawLine(QPointF(cx - 4, cy - 4), QPointF(cx - 4, cy - 10))
                    p.drawLine(QPointF(cx + 4, cy - 4), QPointF(cx + 4, cy - 10))
                    p.drawLine(QPointF(cx, cy + 5), QPointF(cx, cy + 11))
                elif k == "plugin_cfg":
                    hex_pts = [QPointF(cx + 10 * math.cos(math.radians(a)),
                                       cy + 10 * math.sin(math.radians(a)))
                               for a in range(0, 360, 60)]
                    path = QPainterPath()
                    path.moveTo(hex_pts[0])
                    for pt in hex_pts[1:]:
                        path.lineTo(pt)
                    path.closeSubpath()
                    p.drawPath(path)
                    p.drawEllipse(QPointF(cx, cy), 4.0, 4.0)
                elif k == "skillmap":
                    p.drawEllipse(QPointF(cx, cy), 3.6, 3.6)
                    for a in (0, 60, 120, 180, 240, 300):
                        rad = math.radians(a)
                        ox = cx + 9.5 * math.cos(rad)
                        oy = cy + 9.5 * math.sin(rad)
                        p.drawLine(QPointF(cx + 3.6 * math.cos(rad), cy + 3.6 * math.sin(rad)),
                                   QPointF(ox, oy))
                        p.drawEllipse(QPointF(ox, oy), 2.0, 2.0)
                elif k == "whatsapp":
                    p.drawEllipse(QPointF(cx, cy - 1), 10.0, 9.0)
                    p.drawLine(QPointF(cx - 7, cy + 6), QPointF(cx - 10, cy + 11))
                    p.drawLine(QPointF(cx - 10, cy + 11), QPointF(cx - 2, cy + 8))
                    p.drawLine(QPointF(cx - 4, cy - 1), QPointF(cx + 4, cy - 1))
                elif k == "qr":
                    for ox, oy in ((-10, -10), (2, -10), (-10, 2)):
                        p.drawRect(QRectF(cx + ox, cy + oy, 8, 8))
                    p.drawRect(QRectF(cx + 3, cy + 3, 3, 3))
                    p.drawPoint(QPointF(cx + 9, cy + 4))
                    p.drawPoint(QPointF(cx + 9, cy + 9))
                    p.drawPoint(QPointF(cx + 4, cy + 9))
                elif k == "pin":
                    p.drawRoundedRect(QRectF(cx - 8, cy - 1, 16, 12), 2, 2)
                    p.drawArc(QRectF(cx - 5, cy - 10, 10, 14), 0, 180 * 16)
                    p.drawEllipse(QPointF(cx, cy + 4), 1.5, 1.5)
                elif k == "providers":
                    dpath = QPainterPath()
                    dpath.moveTo(cx, cy - 11)
                    dpath.lineTo(cx + 11, cy)
                    dpath.lineTo(cx, cy + 11)
                    dpath.lineTo(cx - 11, cy)
                    dpath.closeSubpath()
                    p.drawPath(dpath)
                    p.drawEllipse(QPointF(cx, cy), 3.0, 3.0)
                elif k == "fullscreen":
                    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                        p.drawLine(QPointF(cx + sx * 10, cy + sy * 10),
                                   QPointF(cx + sx * 4, cy + sy * 10))
                        p.drawLine(QPointF(cx + sx * 10, cy + sy * 10),
                                   QPointF(cx + sx * 10, cy + sy * 4))
                elif k == "sun":
                    p.drawEllipse(QPointF(cx, cy), 5.0, 5.0)
                    for a in range(0, 360, 45):
                        rad = math.radians(a)
                        p.drawLine(QPointF(cx + 8 * math.cos(rad), cy + 8 * math.sin(rad)),
                                   QPointF(cx + 11 * math.cos(rad), cy + 11 * math.sin(rad)))
                elif k == "mic":
                    p.drawRoundedRect(QRectF(cx - 4, cy - 10, 8, 12), 4, 4)
                    p.drawArc(QRectF(cx - 8, cy - 6, 16, 12), 180 * 16, 180 * 16)
                    p.drawLine(QPointF(cx, cy + 6), QPointF(cx, cy + 11))
                    p.drawLine(QPointF(cx - 4, cy + 11), QPointF(cx + 4, cy + 11))
                elif k == "ptt":
                    p.drawRoundedRect(QRectF(cx - 11, cy - 7, 22, 14), 3, 3)
                    for dx in (-6, -2, 2, 6):
                        p.drawLine(QPointF(cx + dx, cy - 2), QPointF(cx + dx, cy + 2))
                elif k == "logo":
                    hex_pts = [QPointF(cx + 10 * math.cos(math.radians(a - 90)),
                                       cy + 10 * math.sin(math.radians(a - 90)))
                               for a in range(0, 360, 60)]
                    path = QPainterPath()
                    path.moveTo(hex_pts[0])
                    for pt in hex_pts[1:]:
                        path.lineTo(pt)
                    path.closeSubpath()
                    p.drawPath(path)
                    p.drawEllipse(QPointF(cx, cy), 3.0, 3.0)

                # Title text (crisp, never clipped)
                p.setFont(px_font(9, QFont.Weight.DemiBold, spacing=0.9))
                p.setPen(QColor(C.TEXT if hot or self._active else C.TEXT_MED))
                ty = 57 if self._badge else 60
                p.drawText(QRectF(6, ty, w - 12, 28),
                           Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
                           self._title)

                # Optional dynamic state badge
                if self._badge:
                    p.setFont(px_font(8, QFont.Weight.Bold, spacing=1.0))
                    p.setPen(col)
                    p.drawText(QRectF(6, h - 18, w - 12, 14),
                               Qt.AlignmentFlag.AlignCenter, self._badge)

        class _HubCanvas(QWidget):
            def __init__(self, close_cb, parent=None):
                super().__init__(parent)
                self._close_cb = close_cb
                self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
                self.setStyleSheet("background: transparent;")
                self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

            def keyPressEvent(self, event):
                if event.key() == Qt.Key.Key_Escape:
                    self._close_cb()
                    return
                super().keyPressEvent(event)

            def paintEvent(self, _e):
                p = QPainter(self)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                rw, rh = float(self.width()), float(self.height())
                # Subtle dark vignette only at edges so central HOLO avatar stays vivid
                grad = QRadialGradient(rw / 2.0, rh / 2.0, max(rw, rh) * 0.65)
                grad.setColorAt(0.0, QColor(0, 0, 0, 0))
                grad.setColorAt(0.38, QColor(0, 0, 0, 0))
                grad.setColorAt(0.82, QColor(1, 14, 22, 110))
                grad.setColorAt(1.0, QColor(1, 8, 14, 185))
                p.fillRect(self.rect(), grad)
                p.end()

        w = _HubCanvas(self._close_setup, parent=self._centre_stage)
        w.setObjectName("NexusControlHub")
        w.hide()

        root_v = QVBoxLayout(w)
        root_v.setContentsMargins(18, 14, 18, 18)
        root_v.setSpacing(12)

        # Unified top bar matching SkillMapOverlay
        top_row = QHBoxLayout()
        top_row.setSpacing(10)
        hdr_pill = QFrame()
        hdr_pill.setStyleSheet(
            "QFrame { background: rgba(2, 16, 24, 210); "
            "border: 1px solid rgba(16, 232, 184, 125); border-radius: 15px; }"
        )
        hp_lay = QHBoxLayout(hdr_pill)
        hp_lay.setContentsMargins(14, 5, 14, 5)
        hp_lay.setSpacing(8)
        title_lbl = QLabel("▸ NEXUS CONTROL HUB")
        title_lbl.setFont(hud_font(8, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #10E8B8; background: transparent; border: none;")
        hp_lay.addWidget(title_lbl)
        sep_lbl = QLabel("•")
        sep_lbl.setStyleSheet("color: #4F6B75; background: transparent; border: none;")
        hp_lay.addWidget(sep_lbl)
        sub = QLabel("Pilih modul atau pengaturan sistem")
        sub.setFont(hud_font(8))
        sub.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
        hp_lay.addWidget(sub)
        top_row.addWidget(hdr_pill, 0)
        top_row.addStretch(1)

        close_btn = QPushButton("× KEMBALI")
        close_btn.setFixedHeight(32)
        close_btn.setFont(hud_font(7, QFont.Weight.Bold))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setToolTip("Kembali ke Dashboard Utama (Esc)")
        close_btn.setStyleSheet(
            f"QPushButton {{ background: rgba(2, 16, 24, 218); color: {C.TEXT}; "
            f"border: 1px solid rgba(255, 83, 112, 145); border-radius: 16px; "
            f"padding: 0 14px; }}"
            f"QPushButton:hover {{ color: #FF5370; border-color: #FF5370; "
            f"background: rgba(255, 83, 112, 38); }}"
        )
        close_btn.clicked.connect(self._close_setup)
        top_row.addWidget(close_btn, 0)
        root_v.addLayout(top_row)

        def _wrap(slot):
            def _run():
                self._close_setup()
                slot()
            return _run

        def _make_group(header_txt: str, items: list[tuple]) -> QFrame:
            card = QFrame()
            card.setStyleSheet(
                "QFrame { background: rgba(2, 16, 26, 182); "
                "border: 1px solid rgba(16, 232, 184, 115); border-radius: 12px; }"
            )
            cv = QVBoxLayout(card)
            cv.setContentsMargins(14, 12, 14, 14)
            cv.setSpacing(10)
            hl = QLabel(header_txt)
            hl.setFont(hud_font(8, QFont.Weight.Bold))
            hl.setStyleSheet(
                "color: #00E5FF; background: transparent; border: none; letter-spacing: 1px;"
            )
            cv.addWidget(hl)
            row = QHBoxLayout()
            row.setSpacing(8)
            for kind, title, fn, acc, badge_txt in items:
                tile = _NexusHubTile(kind, title, fn, accent=acc)
                if badge_txt:
                    tile._badge = badge_txt
                if kind == "power":
                    self._autostart_btn = tile
                elif kind == "qr":
                    self._bridge_qr_btn = tile
                row.addWidget(tile)
            cv.addLayout(row)
            return card

        # Split Bento: 2 groups on the LEFT + open center gap for REAL HOLO avatar + 2 groups on the RIGHT
        left_wing = QVBoxLayout()
        left_wing.setSpacing(14)
        left_wing.addStretch(1)
        left_wing.addWidget(_make_group("01  SISTEM & AKSES", [
            ("remote",  "KENDALI\nJARAK JAUH", _wrap(self._open_remote),     "", ""),
            ("pin",     "PIN KUNCI\nLAYAR",    _wrap(self._set_unlock_pin),  "", ""),
            ("power",   "MULAI\nOTOMATIS",     self._toggle_autostart,       "", ""),
        ]))
        left_wing.addWidget(_make_group("02  TAMPILAN & PERANGKAT", [
            ("customize", "SESUAIKAN\nASISTEN",  _wrap(self._open_customize),        "", ""),
            ("audio",     "PERANGKAT\nAUDIO",    _wrap(self._open_audio_devices),    "", ""),
            ("shortcut",  "PINTASAN\nDESKTOP",   _wrap(self._create_desktop_shortcut), "", ""),
        ]))
        left_wing.addStretch(1)

        right_wing = QVBoxLayout()
        right_wing.setSpacing(14)
        right_wing.addStretch(1)
        right_wing.addWidget(_make_group("03  AI & KEAHLIAN", [
            ("providers", "MESIN & AI",       _wrap(self._open_providers),      "", "INTI"),
            ("skillmap",  "PETA\nKEAHLIAN",   _wrap(self._open_skill_map),      "", ""),
            ("plugin",    "ATUR\nPLUGIN",     _wrap(self._open_plugin_manager), "", ""),
        ]))
        right_wing.addWidget(_make_group("04  KONEKSI & MEMORI", [
            ("whatsapp", "WHATSAPP\nBRIDGE", _wrap(self._open_bridge_panel), "", ""),
            ("qr",       "QR\nWHATSAPP",      self._toggle_bridge_qr,           "", ""),
            ("memory",   "MEMORI",            _wrap(self._open_memory_panel), "", ""),
        ]))
        right_wing.addStretch(1)

        split = QHBoxLayout()
        split.setContentsMargins(0, 0, 0, 0)
        split.setSpacing(16)
        split.addLayout(left_wing, 0)
        split.addStretch(1)   # Open center window so REAL HOLO avatar stays unobstructed!
        split.addLayout(right_wing, 0)
        root_v.addLayout(split, 1)

        self._nexus_tile_cls = _NexusHubTile
        return w

    def _build_controls_drawer(self) -> QWidget:
        """Modern centered Nexus Quick Controls icon grid."""
        w = HoloPanel("NEXUS QUICK CONTROLS", "", parent=self.centralWidget())
        w.setObjectName("NexusQuickControls")
        w.hide()

        top_row = QHBoxLayout()
        sub = QLabel("Sakelar cepat harian")
        sub.setFont(px_font(9, QFont.Weight.Normal, spacing=0.6))
        sub.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        top_row.addWidget(sub, 1)
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(26, 22)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {C.TEXT_MED}; "
            f"border: 1px solid {C.BORDER}; border-radius: 4px; }}"
            f"QPushButton:hover {{ color: {C.PRI}; border-color: {C.PRI}; }}"
        )
        close_btn.clicked.connect(self._close_controls)
        top_row.addWidget(close_btn, 0)
        w.body.addLayout(top_row)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        Tile = self._nexus_tile_cls

        def _wrap(slot):
            def _run():
                self._close_controls()
                slot()
            return _run

        fs_btn = Tile("fullscreen", "LAYAR PENUH\n[F11]", _wrap(self._toggle_fullscreen))
        self._brief_btn = Tile("sun", "RINGKASAN\nPAGI", self._toggle_brief)
        self._wake_btn = QPushButton()
        self._wake_btn.hide()
        self._wake_sleep_btn = QPushButton()
        self._wake_sleep_btn.hide()
        self._ptt_btn = Tile("ptt", "TEKAN-\nBICARA", self._toggle_ptt)
        self._refresh_talk_btns()
        self._hud_btn = Tile("logo", "UBAH\nLOGO", _wrap(self._toggle_hud_style))
        self._refresh_hud_btn()

        for idx, tile in enumerate((fs_btn, self._brief_btn,
                                    self._ptt_btn, self._hud_btn)):
            grid.addWidget(tile, idx // 2, idx % 2)

        w.body.addLayout(grid)
        w.adjustSize()
        return w

    def _warm_wake_state(self) -> None:
        def work():
            try:
                self._wake_state()
            except Exception:
                pass
            self._wake_btns_sig.emit()
        threading.Thread(target=work, daemon=True, name="wake-state-warm").start()

    # ── Mark 58 Deck: open apps and weather ──────────────────────────────────
    def _poll_apps(self) -> None:
        if self._apps_busy or not self.isVisible():
            return
        self._apps_busy = True

        def work():
            apps = []
            try:
                from core import appidentity, screenview
                from actions.window_control import _label
                own = appidentity.own_pids()
                seen = set()
                for row in screenview.taskbar_windows():
                    if row.get("pid") in own:
                        continue
                    name = _label(row)
                    if name.lower() in seen:
                        continue
                    seen.add(name.lower())
                    apps.append((name, bool(row.get("minimized"))))
            except Exception as e:
                print(f"[Deck] open apps not read: {type(e).__name__}: {e}")
            finally:
                self._apps_busy = False
            try:
                self._apps_sig.emit(apps)
            except RuntimeError:
                pass
        threading.Thread(target=work, name="deck-apps", daemon=True).start()

    def _show_apps(self, apps: list) -> None:
        self._app_tiles.set_apps(apps)
        self._apps_panel.set_code(f"{len(apps)} BUKA" if apps else "")

    def _focus_app(self, name: str) -> None:
        def work():
            try:
                from actions.window_control import window_control
                print(f"[Deck] {window_control({'action': 'focus', 'app': name})[:120]}")
            except Exception as e:
                print(f"[Deck] could not bring {name} forward: {e}")
        threading.Thread(target=work, name="deck-focus", daemon=True).start()

    def _control_hub_states(self) -> dict[str, bool]:
        out = {"autostart": False, "brief": False, "ptt": False}
        try:
            out["autostart"] = bool(self._check_autostart())
        except Exception:
            pass
        try:
            from memory.config_manager import get_brief_enabled, get_push_to_talk_enabled
            out["brief"] = bool(get_brief_enabled())
            out["ptt"] = bool(get_push_to_talk_enabled())
        except Exception:
            pass
        return out

    def _on_control_hub_action(self, key: str) -> None:
        if key == "autostart":
            self._toggle_autostart()
            return
        if key == "brief":
            self._toggle_brief()
            return
        if key == "ptt":
            self._toggle_ptt()
            return
        dispatch = {
            "remote": self._open_remote,
            "pin": self._set_unlock_pin,
            "shortcut": self._create_desktop_shortcut,
            "providers": self._open_providers,
            "customize": self._open_customize,
            "plugin_settings": self._open_plugin_settings,
            "audio": self._open_audio_devices,
            "whatsapp": self._open_bridge_panel,
        }
        fn = dispatch.get(key)
        if fn is None:
            return
        # Close hub immediately without flicker before opening target popup
        ov = getattr(self, "_control_hub_overlay", None)
        if ov is not None and ov.isVisible():
            ov.hide()
        self._hub_active = False
        if hasattr(self, "_drawer_btn"):
            self._drawer_btn.setChecked(False)
        fn()

    def _fit_control_hub(self) -> None:
        ov = getattr(self, "_control_hub_overlay", None)
        if ov is not None and hasattr(self, "_centre_stage"):
            ov.setGeometry(self._centre_stage.rect())
            ov.raise_()

    def _on_control_hub_closed(self) -> None:
        self._hub_active = False
        if hasattr(self, "_drawer_btn"):
            self._drawer_btn.setChecked(False)
        self._open_skill_map(reveal=False)

    def _toggle_drawer(self, checked: bool):
        if checked:
            self._close_popups()
            self._close_controls()
            self._close_file_drawer()
            # Temporarily hide Home Deck so radial Control Hub takes center stage
            sm = getattr(self, "_skill_map_overlay", None)
            if sm is not None and sm.isVisible():
                sm.hide()
            self._skill_map_active = False
            self._hub_active = True
            for name in ("_left_panel", "_right_panel", "_subsys", "_cmd_panel",
                         "_content_panel", "_quiz_panel"):
                if hasattr(self, name):
                    getattr(self, name).hide()
            from gui.control_hub import ControlHubOverlay
            ov = getattr(self, "_control_hub_overlay", None)
            if ov is None:
                ov = ControlHubOverlay(
                    state_cb=self._control_hub_states,
                    parent=self._centre_stage,
                )
                ov.action_triggered.connect(self._on_control_hub_action)
                ov.wa_panel_requested.connect(self._open_bridge_panel)
                ov.attach_requested.connect(lambda: self._drop_zone._browse())
                ov.mic_requested.connect(self._toggle_mute)
                ov.stop_requested.connect(self._do_interrupt)
                ov.chat_submitted.connect(self._on_skill_map_chat)
                ov.closed.connect(self._on_control_hub_closed)
                self._control_hub_overlay = ov
            self._fit_control_hub()
            ov.start_open()
            QTimer.singleShot(0, self._fit_control_hub)
        else:
            ov = getattr(self, "_control_hub_overlay", None)
            if ov is not None and ov.isVisible() and not ov.is_closing():
                ov.start_close()
            else:
                self._close_setup()

    def _toggle_controls(self, checked: bool):
        if checked:
            self._close_popups()
            self._close_setup()
            self._close_file_drawer()
            self._refresh_wake_btns()
            self._position_ctrl_drawer()
            self._ctrl_drawer.show()
            self._ctrl_drawer.raise_()
        else:
            self._ctrl_drawer.hide()

    def _toggle_file_drawer(self, checked: bool):
        if hasattr(self, "_file_btn"):
            self._file_btn.setChecked(False)
        if hasattr(self, "_drop_zone"):
            self._drop_zone._browse()

    def _close_file_drawer(self):
        if hasattr(self, "_file_drawer"):
            self._file_drawer.hide()
        if hasattr(self, "_file_btn"):
            self._file_btn.setChecked(False)

    def _position_file_drawer(self):
        if hasattr(self, "_file_drawer"):
            left = 12
            try:
                left = self._file_btn.mapTo(self.centralWidget(), QPoint(0, 0)).x() - 8
            except Exception:
                pass
            self._place_drawer(self._file_drawer, left)

    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e: QDropEvent):
        urls = e.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path and (Path(path).is_file() or Path(path).is_dir()):
                self._drop_zone._set_file(path)

    def _close_setup(self):
        if hasattr(self, "_quick_drawer"):
            self._quick_drawer.hide()
        ov = getattr(self, "_control_hub_overlay", None)
        if ov is not None and ov.isVisible():
            ov.hide()
        if hasattr(self, "_drawer_btn"):
            self._drawer_btn.setChecked(False)
        if getattr(self, "_hub_active", False):
            self._hub_active = False
            self._hub_prev_panels = None
            self._open_skill_map(reveal=False)

    def _close_controls(self):
        if hasattr(self, "_ctrl_drawer"):
            self._ctrl_drawer.hide()
        if hasattr(self, "_ctrl_btn"):
            self._ctrl_btn.setChecked(False)

    def _place_drawer(self, drawer, left: int):
        _W = 250
        drawer.setFixedWidth(_W)
        drawer.adjustSize()
        cw = self.centralWidget()
        h = drawer.sizeHint().height()
        top_min = self._header.height() + 2 if hasattr(self, "_header") else 60
        if hasattr(self, "_dock"):
            bottom = self._dock.mapTo(cw, QPoint(0, 0)).y() + 6
            top = max(top_min, bottom - h)
        else:
            top = top_min
        left = max(12, min(left, cw.width() - _W - 12))
        drawer.setGeometry(left, top, _W, h)

    def _position_quick_drawer(self):
        if hasattr(self, "_quick_drawer") and hasattr(self, "_centre_stage"):
            self._quick_drawer.setGeometry(self._centre_stage.rect())
            self._quick_drawer.raise_()

    def _position_ctrl_drawer(self):
        if hasattr(self, "_ctrl_drawer"):
            cw = self.centralWidget()
            _W = 324
            self._ctrl_drawer.setFixedWidth(_W)
            self._ctrl_drawer.adjustSize()
            h = self._ctrl_drawer.sizeHint().height()
            top_min = self._header.height() + 8 if hasattr(self, "_header") else 64
            left = max(12, (cw.width() - _W) // 2)
            top = max(top_min, (cw.height() - h) // 2 - 12)
            self._ctrl_drawer.setGeometry(left, top, _W, h)

    def _build_input_row(self) -> QWidget:
        pill = QFrame()
        pill.setFixedHeight(44)
        pill.setStyleSheet(
            "QFrame { background: rgba(3, 18, 28, 228); "
            "border: 1px solid rgba(16, 232, 184, 165); border-radius: 22px; }"
        )
        row = QHBoxLayout(pill)
        row.setContentsMargins(8, 4, 7, 4)
        row.setSpacing(6)

        attach_btn = QPushButton("+")
        attach_btn.setFixedSize(30, 30)
        attach_btn.setFont(hud_font(13, QFont.Weight.Bold))
        attach_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        attach_btn.setToolTip("Lampirkan file atau folder (bisa juga tarik & lepas)")
        attach_btn.setStyleSheet(
            "QPushButton { background: rgba(0, 229, 255, 22); color: #00E5FF; "
            "border: 1px solid rgba(0, 229, 255, 110); border-radius: 15px; }"
            "QPushButton:hover { background: rgba(0, 229, 255, 55); border-color: #00E5FF; }"
        )
        attach_btn.clicked.connect(lambda: self._drop_zone._browse())
        row.addWidget(attach_btn)

        self._input = CommandInput()
        self._input.setPlaceholderText("Ketik perintah, pertanyaan, atau tanya keahlian…")
        self._input.setToolTip("Enter kirim · Shift+Enter baris baru")
        self._input.setFont(hud_font(9))
        self._input.setFixedHeight(28)
        self._input.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background: transparent; color: {C.WHITE};
                border: none; padding: 3px 4px;
                selection-background-color: {C.PRI_GHO};
            }}
        """)
        self._input.submitted.connect(self._send)
        row.addWidget(self._input, stretch=1)

        row.addWidget(self._mute_btn)
        row.addWidget(self._interrupt_btn)

        send_btn = QPushButton("KIRIM")
        send_btn.setFixedHeight(32)
        send_btn.setFont(hud_font(8, QFont.Weight.Bold))
        send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        send_btn.setToolTip("Kirim  [Enter]")
        send_btn.setStyleSheet(
            "QPushButton { background: rgba(16, 232, 184, 52); color: #10E8B8; "
            "border: 1px solid #10E8B8; border-radius: 16px; padding: 0 16px; }"
            "QPushButton:hover { background: #10E8B8; color: #021218; }"
        )
        send_btn.clicked.connect(self._send)
        row.addWidget(send_btn)
        return pill

    def _build_content_panel(self) -> QWidget:
        w = HoloPanel("RINGKASAN", "")
        w.setObjectName("ContentPanel")
        w.hide()
        self._content_title_lbl = PanelText(w, "title")
        self._content_ts_lbl = PanelText(w, "code")

        dismiss = IconButton("close", 22)
        dismiss.setToolTip("Tutup")
        dismiss.clicked.connect(lambda: (w.hide(), QTimer.singleShot(0, self._fit_skill_map), QTimer.singleShot(0, self._fit_control_hub)))
        w.add_header_widget(dismiss)

        self._content_display = QTextEdit()
        self._content_display.setReadOnly(True)
        self._content_display.setFont(px_font(13))
        self._content_display.setMinimumHeight(60)
        self._content_display.setFrameShape(QFrame.Shape.NoFrame)
        self._content_display.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._content_display.setStyleSheet(f"""
            QTextEdit {{
                background: transparent;
                color: {C.TEXT};
                border: none;
                selection-background-color: {C.PRI_GHO};
            }}
        """ + scroll_css())
        w.body.addWidget(self._content_display)
        return w

    def _reveal_below_hud(self, panel: QWidget, want: int) -> None:
        sm = getattr(self, "_skill_map_overlay", None)
        if sm is not None and sm.isVisible() and getattr(sm, "_revealed", False):
            sm.hide_nodes()
        panel.show()
        split = self._center_split
        idx = split.indexOf(panel)
        sizes = split.sizes()
        if idx >= 0 and sizes[idx] < 60:
            total = sum(sizes) or split.height()
            new = [0] * len(sizes)
            new[0] = max(total - want, 120)
            new[idx] = want
            split.setSizes(new)
        QTimer.singleShot(0, self._fit_skill_map)
        QTimer.singleShot(0, self._fit_control_hub)

    def _show_content(self, title: str, text: str, open_path: str = ""):
        import time as _time
        from PyQt6.QtWidgets import (
            QFrame, QHBoxLayout, QLabel, QPushButton, QTextEdit, QVBoxLayout,
        )
        self.hud.glance(0.0, -0.85, hold=1.3)
        label, dash, rest = str(title or "").partition(" — ")
        header_txt = (label.upper() + dash + rest)[:64]
        ts_txt = _time.strftime("%H:%M:%S")

        # Keep legacy widgets updated silently in case anything reads them
        if hasattr(self, "_content_title_lbl"):
            self._content_title_lbl.setText(header_txt[:48])
        if hasattr(self, "_content_ts_lbl"):
            self._content_ts_lbl.setText(ts_txt)
        if hasattr(self, "_content_display"):
            self._content_display.setPlainText(text)
            self._content_display.moveCursor(
                self._content_display.textCursor().MoveOperation.Start
            )

        # Hide previous centered content overlay if still open
        prev = getattr(self, "_content_overlay", None)
        if prev is not None:
            try:
                prev.hide()
                prev.deleteLater()
            except RuntimeError:
                pass

        ov = QFrame(parent=self.centralWidget())
        ov.setObjectName("ContentOverlay")
        ov.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        ov.setStyleSheet(f"""
            QFrame#ContentOverlay {{
                background: rgba(2, 12, 22, 244);
                border: 1.5px solid {C.BORDER_B};
                border-radius: 14px;
            }}
        """)
        lay = QVBoxLayout(ov)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Header bar
        hdr = QFrame()
        hdr.setStyleSheet(
            "QFrame { background: rgba(4, 24, 34, 140); border: none; "
            "border-top-left-radius: 13px; border-top-right-radius: 13px; "
            "border-bottom: 1px solid rgba(0, 212, 255, 65); }"
        )
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(20, 12, 14, 12)
        hdr_lay.setSpacing(10)

        t_lbl = QLabel(f"▸  {header_txt}")
        t_lbl.setFont(hud_font(10, QFont.Weight.Bold))
        t_lbl.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
        hdr_lay.addWidget(t_lbl, 1)

        ts_lbl = QLabel(ts_txt)
        ts_lbl.setFont(hud_font(8))
        ts_lbl.setStyleSheet("color: #FFB74D; background: transparent; border: none;")
        hdr_lay.addWidget(ts_lbl)

        close_x = QPushButton("×")
        close_x.setFixedSize(26, 26)
        close_x.setFont(hud_font(12, QFont.Weight.Bold))
        close_x.setCursor(Qt.CursorShape.PointingHandCursor)
        close_x.setStyleSheet(
            f"QPushButton {{ background: rgba(255,255,255,10); color: {C.TEXT_MED}; "
            "border: 1px solid rgba(79,107,117,110); border-radius: 13px; }"
            "QPushButton:hover { color: #FF5370; border-color: #FF5370; }"
        )
        close_x.clicked.connect(ov.hide)
        hdr_lay.addWidget(close_x)
        lay.addWidget(hdr)

        # Scrollable content viewer
        viewer = QTextEdit()
        viewer.setReadOnly(True)
        viewer.setPlainText(text)
        viewer.setFont(hud_font(9))
        viewer.setStyleSheet(f"""
            QTextEdit {{
                background: transparent;
                color: {C.TEXT};
                border: none;
                padding: 14px 20px;
                selection-background-color: {C.PRI_GHO};
            }}
            QScrollBar:vertical {{ background: rgba(0,20,30,110); width: 8px;
                margin: 6px 4px 6px 0; border-radius: 4px; }}
            QScrollBar::handle:vertical {{ background: rgba(0,229,255,155);
                border-radius: 4px; min-height: 28px; }}
            QScrollBar::handle:vertical:hover {{ background: #10E8B8; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
            QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
        """)
        lay.addWidget(viewer, 1)

        # Footer bar
        foot = QFrame()
        foot.setStyleSheet(
            "QFrame { background: rgba(2, 12, 22, 220); border: none; "
            "border-bottom-left-radius: 13px; border-bottom-right-radius: 13px; "
            "border-top: 1px solid rgba(0, 212, 255, 45); }"
        )
        f_lay = QHBoxLayout(foot)
        f_lay.setContentsMargins(20, 10, 20, 11)
        f_lay.setSpacing(10)
        f_lay.addStretch(1)

        if str(open_path or "").strip():
            open_btn = QPushButton("BUKA LAPORAN")
            open_btn.setFixedSize(140, 32)
            open_btn.setFont(hud_font(8, QFont.Weight.Bold))
            open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            open_btn.setStyleSheet(f"""
                QPushButton {{
                    background: rgba(16, 232, 184, 38); color: #10E8B8;
                    border: 1px solid #10E8B8; border-radius: 16px;
                }}
                QPushButton:hover {{ background: #10E8B8; color: #021218; }}
            """)
            open_btn.clicked.connect(lambda _c=False, p=open_path: self._open_task_file(p))
            f_lay.addWidget(open_btn)

        close_btn = QPushButton("TUTUP")
        close_btn.setFixedSize(110, 32)
        close_btn.setFont(hud_font(8, QFont.Weight.Bold))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(0, 212, 255, 35); color: #FFFFFF;
                border: 1px solid {C.PRI}; border-radius: 16px;
            }}
            QPushButton:hover {{ background: {C.PRI}; color: #021218; }}
        """)
        close_btn.clicked.connect(ov.hide)
        f_lay.addWidget(close_btn)
        lay.addWidget(foot)

        self._show_popup(ov, 680, 380)
        self._content_overlay = ov

    # ── the coding agent, live ───────────────────────────────────────────────
    _JOB_STATES = {
        "waiting": ("TEXT_DIM", "○"), "writing": ("PRI", "✎"),
        "done": ("GREEN", "✓"), "fixing": ("ACC2", "↻"),
        "skipped": ("TEXT_DIM", "–"), "failed": ("RED", "✕"),
        "broken": ("RED", "!"),
    }
    _JOB_PHASES = ("reading", "planning", "writing", "checking", "testing")
    # Label tampilan saja — kunci status internal (backend) tetap bahasa Inggris.
    _PHASE_LABELS = {"reading": "BACA", "planning": "RENCANA", "writing": "TULIS",
                     "checking": "PERIKSA", "testing": "UJI"}
    _STATUS_LABELS = {"waiting": "MENUNGGU", "writing": "MENULIS", "done": "SELESAI",
                      "fixing": "MEMPERBAIKI", "skipped": "DILEWATI", "failed": "GAGAL",
                      "broken": "RUSAK"}
    _TASK_STATUS = {"running": "berjalan", "queued": "antri", "scheduled": "terjadwal",
                    "waiting_quota": "tunggu kuota", "done": "selesai",
                    "failed": "gagal", "cancelled": "berhenti"}
    # The statuses the panel counts as "still working". One place, so the row
    # list, the detail view and a plugin job's own record cannot drift apart.
    _TASK_ACTIVE = ("running", "waiting_quota", "queued", "scheduled")

    def _show_code_job(self, job: dict):
        import time as _time
        if not job:
            return
        e = self._esc
        col = lambda name: getattr(C, name, C.TEXT)
        status = job.get("status", "")
        finished = job.get("finished")
        took = (finished or _time.time()) - job.get("started", _time.time())

        strip = []
        phases = list(job.get("phases") or self._JOB_PHASES)
        here = phases.index(status) if status in phases else (
            len(phases) if finished else -1)
        for i, ph in enumerate(phases):
            c = C.GREEN if i < here else (C.PRI if i == here else C.TEXT_DIM)
            mark = "●" if i <= here else "○"
            strip.append(f'<span style="color:{c};">{mark} {self._PHASE_LABELS.get(ph, ph.upper())}</span>')
        if finished:
            fin = C.GREEN if status == "done" else (C.RED if status == "failed" else C.ACC2)
            strip.append(f'<span style="color:{fin};"><b>● '
                         f'{e(self._STATUS_LABELS.get(status, status.upper()))}</b></span>')

        parts = [f'<div style="color:{C.TEXT}; font-family:Courier New;">',
                 f'<div style="color:{C.TEXT_DIM};">{"  ".join(strip)}'
                 f'&nbsp;&nbsp;·&nbsp;&nbsp;{took:.0f}d</div>',
                 f'<div style="margin-top:6px;"><span style="color:{C.TEXT_DIM};">'
                 f'PERMINTAAN&nbsp;</span>{e(job.get("request", ""))}</div>']
        if job.get("summary"):
            parts.append(
                f'<div style="color:{C.WHITE}; border-left:2px solid {C.PRI};'
                f' padding-left:8px; margin:8px 0;">{e(job["summary"])}</div>')
        files = job.get("files") or {}
        if files:
            parts.append(f'<div style="color:{C.TEXT_DIM}; margin-top:4px;">FILE</div>')
            for path, f in files.items():
                cname, mark = self._JOB_STATES.get(f.get("state", ""), ("TEXT_DIM", "·"))
                verb = "baru " if f.get("action") == "create" else ""
                parts.append(
                    f'<div><span style="color:{col(cname)};">{mark}</span>&nbsp;'
                    f'<span style="color:{C.WHITE};">{e(path)}</span>&nbsp;'
                    f'<span style="color:{C.TEXT_DIM};">{verb}{e(f.get("what", ""))[:110]}'
                    f'</span></div>')
        steps = job.get("steps") or []
        if steps:
            parts.append(f'<div style="color:{C.TEXT_DIM}; margin-top:8px;">'
                         f'LANGKAH — terbaru di atas</div>')
            for t, msg in reversed(steps[-14:]):
                parts.append(f'<div><span style="color:{C.TEXT_DIM};">{float(t):6.1f}d'
                             f'</span>&nbsp;{e(msg)}</div>')
        parts.append("</div>")

        title = (f"AGEN KODE — {job.get('folder', '')} · {job.get('model', '')}")[:48]
        first = self._content_title_lbl.text() != title
        self._content_title_lbl.setText(title)
        self._content_ts_lbl.setText(_time.strftime("%H:%M:%S"))
        bar = self._content_display.verticalScrollBar()
        keep = 0 if first else bar.value()
        self._content_display.setHtml("".join(parts))
        bar.setValue(keep)
        if first:
            self.hud.glance(0.0, -0.85, hold=1.3)
        self._reveal_below_hud(self._content_panel, 260)

    # ── document review ──────────────────────────────────────────────────────
    _REVIEW_MARKS = {"serious": ("RED", "▲"), "caution": ("ACC2", "●"), "note": ("PRI_DIM", "·")}

    @staticmethod
    def _esc(s) -> str:
        return (str(s or "").replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace("\n", "<br>"))

    def _show_review(self, title: str, summary: str, findings, unclear):
        e = self._esc
        parts = [f'<div style="color:{C.TEXT}; font-family:{DISPLAY_CSS}; font-size:13px;">']

        if summary:
            parts.append(
                f'<div style="color:{C.WHITE}; border-left:2px solid {C.PRI};'
                f' padding-left:8px; margin-bottom:10px;">{e(summary)}</div>')

        for f in (findings or []):
            key, mark = self._REVIEW_MARKS.get(f.get("severity"), ("PRI_DIM", "·"))
            colour = getattr(C, key)
            parts.append(f'<div style="margin-bottom:11px;">')
            parts.append(
                f'<span style="color:{colour}; font-weight:bold;">{mark}</span> '
                f'<span style="color:{C.WHITE}; font-weight:bold;">'
                f'{e(f.get("heading"))}</span>')
            if f.get("detail"):
                parts.append(f'<div style="margin-left:12px;">{e(f["detail"])}</div>')
            if f.get("quote"):
                parts.append(
                    f'<div style="margin-left:12px; color:{C.TEXT_DIM};'
                    f' border-left:1px solid {C.BORDER}; padding-left:7px;">'
                    f'&ldquo;{e(f["quote"])}&rdquo;</div>')
            if f.get("suggestion"):
                parts.append(
                    f'<div style="margin-left:12px; color:{C.PRI};">'
                    f'&rarr; {e(f["suggestion"])}</div>')
            parts.append('</div>')

        if unclear:
            parts.append(
                f'<div style="margin-top:6px; border-top:1px solid {C.BORDER};'
                f' padding-top:7px; color:{C.TEXT_MED};">'
                'Dokumen belum menjelaskan secara pasti:</div>')
            for u in unclear:
                parts.append(
                    f'<div style="margin-left:12px; color:{C.TEXT_MED};">'
                    f'&middot; {e(u)}</div>')
        parts.append('</div>')

        import time as _time
        self.hud.glance(0.0, -0.85, hold=1.3)
        self._content_title_lbl.setText((title or "Dokumen")[:48])
        self._content_ts_lbl.setText(_time.strftime("%H:%M:%S"))
        self._content_display.setHtml("".join(parts))
        self._content_display.moveCursor(
            self._content_display.textCursor().MoveOperation.Start)
        self._reveal_below_hud(self._content_panel, 260)

    # ── quiz panel ───────────────────────────────────────────────────────────
    def _quiz_btn(self, text: str, primary: bool = False) -> QPushButton:
        b = QPushButton(text)
        b.setFont(px_font(12, QFont.Weight.DemiBold if primary else QFont.Weight.Normal,
                          spacing=1.0 if primary else 0.0))
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setMinimumHeight(30)
        b.setStyleSheet(btn_css("primary" if primary else "dim"))
        return b

    def _build_quiz_panel(self) -> QWidget:
        w = HoloPanel("KUIS", "")
        w.setObjectName("QuizPanel")
        w.hide()
        self._quiz_title_lbl = PanelText(w, "title")
        self._quiz_count_lbl = PanelText(w, "code")

        quit_btn = IconButton("close", 22)
        quit_btn.setToolTip("Tutup")
        quit_btn.clicked.connect(self._hide_quiz)
        w.add_header_widget(quit_btn)

        lay = w.body
        lay.setSpacing(8)

        self._quiz_q_lbl = QLabel("")
        self._quiz_q_lbl.setWordWrap(True)
        self._quiz_q_lbl.setFont(px_font(15))
        self._quiz_q_lbl.setStyleSheet(f"color: {C.WHITE}; background: transparent;")
        lay.addWidget(self._quiz_q_lbl)

        self._quiz_answers = QWidget()
        self._quiz_answers.setStyleSheet("background: transparent;")
        self._quiz_answers_lay = QVBoxLayout(self._quiz_answers)
        self._quiz_answers_lay.setContentsMargins(0, 2, 0, 0)
        self._quiz_answers_lay.setSpacing(5)
        lay.addWidget(self._quiz_answers)

        self._quiz_note_lbl = QLabel("")
        self._quiz_note_lbl.setWordWrap(True)
        self._quiz_note_lbl.setFont(px_font(12))
        self._quiz_note_lbl.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent;")
        self._quiz_note_lbl.hide()
        lay.addWidget(self._quiz_note_lbl)

        foot = QHBoxLayout()
        foot.addStretch()
        self._quiz_next_btn = self._quiz_btn("LANJUT  →", primary=True)
        self._quiz_next_btn.setFixedWidth(120)
        self._quiz_next_btn.clicked.connect(self._quiz_next)
        self._quiz_next_btn.hide()
        foot.addWidget(self._quiz_next_btn)
        lay.addLayout(foot)

        self._quiz = None
        return w

    def _show_quiz(self, topic: str, questions, grader=None):
        if not questions:
            return
        self._quiz = {
            "topic": topic or "",
            "questions": list(questions),
            "grader": grader,
            "i": 0,
            "results": [],
            "answered": False,
        }
        self._quiz_title_lbl.setText((topic or "kuis").upper()[:48])
        self.hud.glance(0.0, -0.85, hold=1.3)
        self._reveal_below_hud(self._quiz_panel, 250)
        self._quiz_render()

    def _hide_quiz(self):
        self._quiz = None
        self._quiz_panel.hide()

    def _quiz_clear_answers(self):
        while self._quiz_answers_lay.count():
            item = self._quiz_answers_lay.takeAt(0)
            child = item.widget()
            if child is not None:
                child.setParent(None)
                child.deleteLater()

    def _quiz_render(self):
        q = self._quiz["questions"][self._quiz["i"]]
        n, total = self._quiz["i"] + 1, len(self._quiz["questions"])
        self._quiz_count_lbl.setText(f"{n} / {total}")
        self._quiz_q_lbl.setText(q.get("question", ""))
        self._quiz_note_lbl.hide()
        self._quiz_next_btn.hide()
        self._quiz["answered"] = False
        self._quiz_clear_answers()

        opts = q.get("options") or []
        if opts:
            for text in opts:
                b = self._quiz_btn("   " + text)
                b.clicked.connect(lambda _=False, t=text: self._quiz_submit(t))
                self._quiz_answers_lay.addWidget(b)
        else:
            row = QWidget(); row.setStyleSheet("background: transparent;")
            h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(6)
            field = QLineEdit()
            field.setFont(hud_font(9))
            field.setPlaceholderText("jawaban Anda")
            field.setStyleSheet(f"""
                QLineEdit {{
                    background: {C.PANEL2}; color: {C.WHITE};
                    border: 1px solid {C.BORDER}; border-radius: 2px; padding: 4px 7px;
                }}
                QLineEdit:focus {{ border-color: {C.PRI_DIM}; }}
            """)
            send = self._quiz_btn("JAWAB", primary=True)
            send.setFixedWidth(90)
            field.returnPressed.connect(lambda: self._quiz_submit(field.text()))
            send.clicked.connect(lambda: self._quiz_submit(field.text()))
            h.addWidget(field, stretch=1)
            h.addWidget(send)
            self._quiz_answers_lay.addWidget(row)
            field.setFocus()

    def _quiz_submit(self, given: str):
        if self._quiz is None or self._quiz["answered"]:
            return
        self._quiz["answered"] = True
        q = self._quiz["questions"][self._quiz["i"]]
        grader = self._quiz.get("grader")
        verdict = None
        if callable(grader):
            try:
                verdict = grader(q, given)
            except Exception:
                verdict = None
        self._quiz["results"].append({
            "question": q.get("question", ""),
            "type": q.get("type", ""),
            "given": str(given or "").strip(),
            "answer": q.get("answer", ""),
            "correct": verdict,
        })

        for i in range(self._quiz_answers_lay.count()):
            wdg = self._quiz_answers_lay.itemAt(i).widget()
            if wdg is not None:
                wdg.setEnabled(False)

        if verdict is True:
            mark, colour = "✓  benar", C.GREEN
        elif verdict is False:
            mark, colour = "✕  " + str(q.get("answer", "")), C.RED
        else:
            mark, colour = "…  dicatat — akan saya bahas bersama Anda", C.ACC2
        note = q.get("note") or ""
        self._quiz_note_lbl.setText(mark + (("\n" + note) if note else ""))
        self._quiz_note_lbl.setStyleSheet(f"color: {colour}; background: transparent;")
        self._quiz_note_lbl.show()

        last = self._quiz["i"] >= len(self._quiz["questions"]) - 1
        self._quiz_next_btn.setText("SELESAI  →" if last else "LANJUT  →")
        self._quiz_next_btn.show()
        self._quiz_next_btn.setFocus()

    def _quiz_next(self):
        if self._quiz is None:
            return
        if self._quiz["i"] >= len(self._quiz["questions"]) - 1:
            self._quiz_finish()
        else:
            self._quiz["i"] += 1
            self._quiz_render()

    def _quiz_finish(self):
        if self._quiz is None:
            return
        topic = self._quiz["topic"]
        results = self._quiz["results"]
        right = sum(1 for r in results if r["correct"] is True)
        unsure = sum(1 for r in results if r["correct"] is None)
        total = len(results)
        self._quiz_panel.hide()
        self._quiz = None

        self._log.append_log(f"QUIZ: {topic or 'kuis'} — {right}/{total} benar")

        lines = [f"[QUIZ_DONE] topic={topic or 'general'} | "
                 f"auto-marked {right}/{total} correct"
                 + (f", {unsure} still need your marking" if unsure else "")]
        for i, r in enumerate(results, 1):
            state = ("correct" if r["correct"] is True
                     else "wrong" if r["correct"] is False else "NEEDS MARKING")
            lines.append(
                f"{i}. [{r['type']}] {r['question']} | they answered: "
                f"{r['given'] or '(blank)'} | expected: {r['answer']} | {state}")
        lines.append(
            "Mark every question flagged NEEDS MARKING yourself — accept an answer "
            "that means the same thing. Then tell them how they did in their own "
            "language: the score, what they got wrong and why, in a couple of "
            "sentences. Offer another round only if it fits. "
            "Remember something only if it would still matter next week — that they "
            "are working through a subject, or keep missing the same thing. A score "
            "from one session is not worth a memory, and a memory per quiz would "
            "bury the things that are.")
        msg = "\n".join(lines)
        if self.on_text_command:
            threading.Thread(target=self.on_text_command, args=(msg,), daemon=True).start()

    def _build_footer(self) -> QWidget:
        dock = Dock()
        self._dock = dock
        self._drawer_btn = dock.add_button(DockButton("gear", "ATUR"))
        self._drawer_btn.setCheckable(True)
        self._drawer_btn.setToolTip("Pusat pengaturan & kontrol cepat sistem")
        self._drawer_btn.clicked.connect(self._toggle_drawer)
        b = dock.add_button(DockButton("look", "TAMPILAN"))
        b.setToolTip("Tampilan — warna, inti HUD, panel, animasi")
        b.clicked.connect(self._open_appearance)
        self._skill_dock_btn = dock.add_button(DockButton("skill", "KEAHLIAN"))
        self._skill_dock_btn.setToolTip("Tampilkan / segarkan Peta Keahlian di sekitar avatar HOLO")
        self._skill_dock_btn.clicked.connect(self._on_skill_dock_clicked)
        b = dock.add_button(DockButton("plug", "PLUGIN"))
        b.setToolTip("Kelola plugin aktif")
        b.clicked.connect(self._open_plugin_manager)
        b = dock.add_button(DockButton("chip", "MEMORI"))
        b.setToolTip("Memori yang diingat asisten")
        b.clicked.connect(self._open_memory_panel)
        self._fs_btn = dock.add_button(DockButton("expand", "LAYAR"))
        self._fs_btn.setToolTip("Layar Penuh  [F11]")
        self._fs_btn.clicked.connect(self._toggle_fullscreen)
        b = dock.add_button(DockButton("info", "TENTANG"))
        b.setToolTip("Tentang Latoel Nexus — versi, lisensi, dan atribusi")
        b.clicked.connect(self._open_about)
        b = dock.add_button(DockButton("help", "PETUNJUK"))
        b.setToolTip("Petunjuk penggunaan interaktif yang dibacakan oleh Latoel")
        b.clicked.connect(self._open_help)
        dock.finish()
        self._status_strip = dock
        dock.set_right("F4 BISU · F11 · ESC")
        self._refresh_status_strip()
        return dock

    def _build_edge_tabs(self) -> None:
        """Tab vertikal tipis bergaya Cyber Glass di sisi kiri (TUGAS) dan kanan (CHAT)."""
        if not hasattr(self, "_centre_stage"):
            return

        class _EdgeTab(QPushButton):
            def __init__(self, label: str, side: str, parent=None):
                super().__init__(parent)
                self._label = label.upper()
                self._side = side
                self._active = False
                self._hover = False
                self.setFixedSize(24, max(78, 16 * len(self._label) + 18))
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

            def set_active(self, on: bool) -> None:
                on = bool(on)
                if self._active != on:
                    self._active = on
                    self.update()

            def enterEvent(self, e):
                self._hover = True
                self.update()
                super().enterEvent(e)

            def leaveEvent(self, e):
                self._hover = False
                self.update()
                super().leaveEvent(e)

            def paintEvent(self, _e):
                p = QPainter(self)
                if not p.isActive():
                    return
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                w, h = float(self.width()), float(self.height())
                cut = 7.0
                if self._side == "left":
                    pts = [
                        QPointF(0.5, 0.5),
                        QPointF(w - cut, 0.5),
                        QPointF(w - 0.5, cut),
                        QPointF(w - 0.5, h - cut),
                        QPointF(w - cut, h - 0.5),
                        QPointF(0.5, h - 0.5),
                    ]
                else:
                    pts = [
                        QPointF(w - 0.5, 0.5),
                        QPointF(cut, 0.5),
                        QPointF(0.5, cut),
                        QPointF(0.5, h - cut),
                        QPointF(cut, h - 0.5),
                        QPointF(w - 0.5, h - 0.5),
                    ]
                poly = QPolygonF(pts)
                bg_alpha = 205 if (self._active or self._hover) else 135
                border_col = qcol(C.PRI) if (self._active or self._hover) else with_alpha(C.PRI, 0.52)
                p.setBrush(QBrush(QColor(6, 18, 28, bg_alpha)))
                p.setPen(QPen(border_col, 1.4 if (self._active or self._hover) else 1.0))
                p.drawPolygon(poly)

                # Thin glowing inner bar on outer edge when active/hovered
                if self._active or self._hover:
                    p.setPen(QPen(qcol(C.PRI), 2.4))
                    ex = 2.0 if self._side == "left" else w - 2.0
                    p.drawLine(QLineF(ex, cut + 4.0, ex, h - cut - 4.0))

                # Vertical stacked characters
                font = px_font(9, QFont.Weight.DemiBold, spacing=0.0)
                p.setFont(font)
                p.setPen(QPen(qcol(C.TEXT if (self._active or self._hover) else C.PRI)))
                n = len(self._label)
                top_pad = 10.0
                step = (h - top_pad * 2.0) / max(1, n)
                for i, ch in enumerate(self._label):
                    ry = top_pad + i * step
                    p.drawText(QRectF(0.0, ry, w, step), Qt.AlignmentFlag.AlignCenter, ch)
                p.end()

        self._tasks_edge_tab = _EdgeTab("TUGAS", "left", parent=self._centre_stage)
        self._tasks_edge_tab.setToolTip("Tampilkan / sembunyikan daftar Tugas & Rutinitas")
        self._tasks_edge_tab.clicked.connect(self._toggle_tasks_drawer)
        self._tasks_edge_tab.show()

        self._chat_edge_tab = _EdgeTab("CHAT", "right", parent=self._centre_stage)
        self._chat_edge_tab.setToolTip("Tampilkan / sembunyikan panel Percakapan")
        self._chat_edge_tab.clicked.connect(self._toggle_chat_drawer)
        self._chat_edge_tab.show()

    def _fit_edge_tabs(self) -> None:
        if not hasattr(self, "_centre_stage"):
            return
        w, h = self._centre_stage.width(), self._centre_stage.height()
        if w <= 0 or h <= 0:
            return
        lt = getattr(self, "_tasks_edge_tab", None)
        if lt is not None:
            lt.move(0, max(0, (h - lt.height()) // 2))
            lt.set_active(hasattr(self, "_left_panel") and self._left_panel.isVisible())
            lt.show()
            lt.raise_()
        rt = getattr(self, "_chat_edge_tab", None)
        if rt is not None:
            rt.move(max(0, w - rt.width()), max(0, (h - rt.height()) // 2))
            rt.set_active(hasattr(self, "_right_panel") and self._right_panel.isVisible())
            rt.show()
            rt.raise_()

    # ── Mark 58: modules, lines to the core, start-up, appearance ────────────
    def _modules(self):
        out = []
        for key, name in (("systems", "_sys_panel"), ("windows", "_apps_panel"),
                          ("network", "_net_panel"), ("status", "_status_panel"),
                          ("tasks", "_tasks_panel")):
            if hasattr(self, name):
                out.append((key, getattr(self, name), "left"))
        for name in ("_comm_panel",):
            if hasattr(self, name):
                out.append(("", getattr(self, name), "right"))
        return out

    def _update_connectors(self) -> None:
        try:
            root = self.centralWidget()
            if not isinstance(root, HudRoot):
                return
            hud = self.hud
            showing = (LOOK.hud and hud.isVisible()
                       and self._hud_cam_stack.currentWidget() is hud)
            if not showing:
                root.set_geometry_hints([], None)
                hud.set_connectors([])
                return
            gx, gy, r = hud.core_geometry()
            off = hud.mapTo(root, QPoint(0, 0))
            cx, cy = gx + off.x(), gy + off.y()
            R = r * (1.18 if hud.hud_style == "deck" else 1.05)
            lines = []
            for _key, panel, side in self._modules():
                if not panel.isVisible() or panel.height() < 40 or not hasattr(panel, "node_point"):
                    continue
                n = panel.node_point()
                q = panel.mapTo(root, QPoint(int(n.x()), int(n.y())))
                lines.append(connector(QPointF(q), -1 if side == "left" else 1, cx, cy, R))
            root.set_geometry_hints(lines, (cx, cy, r))
            hud.set_connectors([[QPointF(pt.x() - off.x(), pt.y() - off.y()) for pt in l]
                                for l in lines])
        except Exception as e:
            print(f"[HUD] lines to the core not drawn: {e}")

    def _start_boot(self) -> None:
        try:
            self.hud.start_boot()
            i = 0
            for _key, panel, _side in self._modules():
                if panel.isVisible():
                    panel.start_reveal(180 + i * 120)
                    i += 1
        except Exception as e:
            print(f"[HUD] start-up build skipped: {e}")

    def _on_look_changed(self, key: str) -> None:
        self._fit_side_columns()
        root = self.centralWidget()
        root.update()
        for w in root.findChildren(QWidget):
            w.update()
        QTimer.singleShot(0, self._update_connectors)

    def _close_appearance(self) -> None:
        ov = self._appearance_overlay
        if ov is None:
            return
        self._appearance_overlay = None
        try:
            ov.hide()
            ov.deleteLater()
        except RuntimeError:
            pass

    def _open_appearance(self) -> None:
        if self._appearance_overlay is not None and self._appearance_overlay.isVisible():
            self._close_appearance()
            return
        self._close_appearance()
        self._close_popups()
        self._close_setup()
        self._close_controls()
        self._close_file_drawer()
        cfg = _read_full_config()
        ov = AppearanceOverlay(self.hud.hud_style, cfg.get("ui_color", "") or DEFAULT_UI_COLOR,
                               parent=self.centralWidget())
        ov.centre_picked.connect(self._set_hud_style)
        ov.accent_picked.connect(self._set_accent)
        ov.custom_colour.connect(self._open_customize)
        ov.logo_toggle.connect(self._toggle_hud_style)
        ov.closed.connect(lambda o=ov: self._appearance_closed(o))
        self._appearance_overlay = ov
        self._centre_overlay(ov)

    def _appearance_closed(self, ov) -> None:
        if self._appearance_overlay is ov:
            self._appearance_overlay = None
        try:
            again = bool(ov.property("reopen"))
        except RuntimeError:
            again = False
        if again:
            QTimer.singleShot(0, self._open_appearance)

    def _set_hud_style(self, style: str) -> None:
        from memory.config_manager import save_hud_style
        save_hud_style(style)
        self.hud.hud_style = style
        self.hud.update()
        self._refresh_hud_btn()
        QTimer.singleShot(0, self._update_connectors)

        # Auto-select matching voice when switching between PRIA (male) & WANITA (female)
        if style == "logo":
            try:
                from memory.config_manager import get_voice, save_voice
                male_voices = ("Charon", "Puck", "Fenrir")
                if get_voice() not in male_voices:
                    save_voice("Puck")
                    self._log.append_log("SYS: Suara laki-laki dipilih otomatis — Puck")
                    if getattr(self, "on_voice_change", None):
                        self.on_voice_change()
            except Exception as e:
                self._log.append_log(f"ERR: Gagal mengganti suara otomatis — {e}")
        elif style == "face":
            try:
                from memory.config_manager import get_voice, save_voice
                if get_voice() != "Leda":
                    save_voice("Leda")
                    self._log.append_log("SYS: Suara wanita dipilih otomatis — Leda")
                    if getattr(self, "on_voice_change", None):
                        self.on_voice_change()
            except Exception as e:
                self._log.append_log(f"ERR: Gagal mengganti suara otomatis — {e}")

    def _on_logo_changed(self, path: str) -> None:
        self._log.append_log(f"SYS: Logo kustom dimuat — {Path(path).name}")
        self._refresh_window_icon(path)

    def _on_logo_failed(self, why: str) -> None:
        self._log.append_log(f"ERR: Logo tidak dapat dimuat — {why}")

    def _apply_logo_scale(self, percent: int) -> None:
        """ATUR modal slider: persist the scale and resize the centre logo
        immediately — no restart, no APPLY needed."""
        try:
            from memory.config_manager import save_logo_scale
            save_logo_scale(percent)
        except Exception as e:
            self._log.append_log(f"ERR: Skala logo tidak tersimpan — {e}")
        self.hud._logo.set_scale(percent)

    def _reset_logo(self) -> None:
        """ATUR modal reset: back to the painted AL emblem and default icon."""
        self.hud._logo.reset_logo()
        self._refresh_window_icon("")
        self._log.append_log("SYS: Logo dikembalikan ke emblem bawaan (AL).")

    def _refresh_window_icon(self, logo_path: str = "") -> None:
        """Sync assets/window_icon.png with the chosen logo and update the
        title-bar and taskbar icon of the window and the application."""
        icon = update_window_icon(logo_path)
        self.setWindowIcon(icon)
        app = QApplication.instance()
        if app is not None:
            app.setWindowIcon(icon)
        # The small mark beside the assistant name in the left header follows
        # the same active logo — repaint it at once (ATUR change and reset).
        if hasattr(self, "_arc_logo"):
            self._arc_logo.refresh_logo()

    def _set_accent(self, hx: str) -> None:
        self._preview_ui_color(hx)
        try:
            from memory.config_manager import update_config
            update_config(ui_color=hx.strip().lower())
        except Exception as e:
            self._log.append_log(f"ERR: Warna tidak tersimpan — {e}")
        self._on_look_changed("accent")

    def _on_file_selected(self, path: str):
        self._current_file = path
        p    = Path(path)
        cat  = _file_category(p)
        icon, _ = _FILE_ICONS.get(cat, _FILE_ICONS["unknown"])
        if cat == "folder":
            n = self._drop_zone._folder_files
            self._file_hint.setText(
                f"{icon}  {p.name}  ·  {n} file  ·  Beri tahu {self._assistant_name} "
                f"apa yang ingin diubah")
            self._log.append_log(f"FILE: Folder {p.name} ({n} file) dimuat")
            if self.on_text_command:
                msg = (
                    f"[FOLDER_UPLOADED] path={path} | name={p.name} | files={n} | "
                    f"Briefly tell the user the project folder '{p.name}' is loaded "
                    f"and that you can improve, fix or extend it with the coding "
                    f"model — ask what they want changed. When they say, call "
                    f"dev_agent with mode='improve' and their request as the "
                    f"description."
                )
                threading.Thread(target=self.on_text_command, args=(msg,),
                                 daemon=True).start()
            return
        size = _fmt_size(p.stat().st_size)
        self._file_hint.setText(f"{icon}  {p.name}  ·  {size}  ·  Beri tahu {self._assistant_name} tindakan yang diinginkan")
        self._log.append_log(f"FILE: {p.name} ({size}) dimuat")
        if self.on_text_command:
            msg = (
                f"[FILE_UPLOADED] path={path} | name={p.name} | "
                f"type={p.suffix.lstrip('.')} | size={size} | "
                f"Briefly tell the user you can see the file '{p.name}' "
                f"({size}) has been uploaded and ask what they'd like to do with it."
            )
            threading.Thread(target=self.on_text_command, args=(msg,), daemon=True).start()

    def notify_phone_connected(self) -> None:
        if self._remote_overlay and self._remote_overlay.isVisible():
            self._remote_overlay.mark_connected()

    def _open_remote(self):
        if not self.on_remote_clicked:
            self._log.append_log("SYS: Dasbor tidak berjalan — kendali jarak jauh tidak tersedia.")
            return
        result = self.on_remote_clicked()
        if not result:
            self._log.append_log("SYS: Gagal membuat kunci kendali jarak jauh.")
            return
        url    = result[0]
        key    = result[1]
        auto   = result[2] if len(result) >= 3 else ""
        manual = result[3] if len(result) >= 4 else url
        berr   = result[4] if len(result) >= 5 else ""
        if self._remote_overlay:
            try:
                self._remote_overlay._do_close()
            except RuntimeError:
                pass
        cw  = self.centralWidget()
        ow, oh = RemoteKeyOverlay._OW, RemoteKeyOverlay._OH
        ov  = RemoteKeyOverlay(url, key, auto_login_url=auto, manual_url=manual,
                               expiry_secs=600, parent=cw,
                               bind_error=berr)
        ov.set_new_key_callback(self.on_remote_clicked)
        ov.closed.connect(lambda: setattr(self, '_remote_overlay', None))
        self._show_popup(ov, ow, oh)
        self._remote_overlay = ov
        self._log.append_log(f"SYS: Kunci remote dibuat — manual: {manual or url}")

    # ── Auto-start ──────────────────────────────────────────────────────────────

    def _check_autostart(self) -> bool:
        try:
            if _OS == "Windows":
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
                try:
                    winreg.QueryValueEx(key, "JARVIS_AI")
                    return True
                except FileNotFoundError:
                    return False
                finally:
                    winreg.CloseKey(key)
            elif _OS == "Darwin":
                return (Path.home() / "Library" / "LaunchAgents"
                        / "com.jarvis.assistant.plist").exists()
            else:
                return (Path.home() / ".config" / "autostart" / "jarvis.desktop").exists()
        except Exception:
            return False

    def _toggle_autostart(self):
        currently_on = self._check_autostart()
        try:
            script = str(Path(__file__).resolve().parent.parent / "main.py")
            if _OS == "Windows":
                import winreg
                reg = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_ALL_ACCESS)
                if currently_on:
                    winreg.DeleteValue(reg, "JARVIS_AI")
                else:
                    pythonw = Path(sys.executable).parent / "pythonw.exe"
                    exe = str(pythonw if pythonw.exists() else sys.executable)
                    winreg.SetValueEx(reg, "JARVIS_AI", 0, winreg.REG_SZ,
                                      f'"{exe}" "{script}"')
                winreg.CloseKey(reg)
            elif _OS == "Darwin":
                plist_dir = Path.home() / "Library" / "LaunchAgents"
                plist_dir.mkdir(parents=True, exist_ok=True)
                plist = plist_dir / "com.jarvis.assistant.plist"
                if currently_on:
                    plist.unlink(missing_ok=True)
                else:
                    plist.write_text(
                        '<?xml version="1.0" encoding="UTF-8"?>\n'
                        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                        '<plist version="1.0"><dict>\n'
                        '  <key>Label</key><string>com.jarvis.assistant</string>\n'
                        '  <key>ProgramArguments</key><array>\n'
                        f'    <string>{sys.executable}</string>\n'
                        f'    <string>{script}</string>\n'
                        '  </array>\n'
                        '  <key>RunAtLoad</key><true/>\n'
                        '</dict></plist>\n'
                    )
            else:
                desk_dir = Path.home() / ".config" / "autostart"
                desk_dir.mkdir(parents=True, exist_ok=True)
                desk = desk_dir / "jarvis.desktop"
                if currently_on:
                    desk.unlink(missing_ok=True)
                else:
                    desk.write_text(
                        "[Desktop Entry]\n"
                        f"Name={self._assistant_name}\n"
                        f"Exec={sys.executable} {script}\n"
                        "Type=Application\nTerminal=false\n"
                        "X-GNOME-Autostart-enabled=true\n"
                    )
            enabled = not currently_on
            self._update_autostart_btn(enabled)
            self._log.append_log(
                f"SYS: Mulai otomatis {'diaktifkan' if enabled else 'dinonaktifkan'}.")
        except Exception as e:
            self._log.append_log(f"ERR: Mulai otomatis gagal — {e}")

    def _update_autostart_btn(self, enabled: bool):
        if not hasattr(self, '_autostart_btn'):
            return
        self._autostart_btn.setText("◉  MULAI OTOMATIS: ON" if enabled else "◉  MULAI OTOMATIS: OFF")
        self._autostart_btn.setStyleSheet(btn_css("on" if enabled else "off"))

    def _set_unlock_pin(self):
        from PyQt6.QtWidgets import (
            QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
            QVBoxLayout, QWidget,
        )
        from core import inputlock

        has_existing = inputlock.has_pin()

        class _PadlockIcon(QWidget):
            def __init__(self, size: int = 44, parent=None):
                super().__init__(parent)
                self.setFixedSize(size, size)
                self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

            def paintEvent(self, _ev):
                p = QPainter(self)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                w, h = float(self.width()), float(self.height())
                col = QColor(C.PRI)
                # Shackle
                pen = QPen(col, max(2.2, w * 0.11))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                sh_w = w * 0.44
                sh_h = h * 0.36
                sh_x = (w - sh_w) / 2.0
                sh_y = h * 0.12
                p.drawArc(QRectF(sh_x, sh_y, sh_w, sh_h * 1.4), 0, 180 * 16)
                p.drawLine(QPointF(sh_x, sh_y + sh_h * 0.7), QPointF(sh_x, h * 0.47))
                p.drawLine(QPointF(sh_x + sh_w, sh_y + sh_h * 0.7), QPointF(sh_x + sh_w, h * 0.47))
                # Body
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(col)
                bx, by, bw, bh = w * 0.18, h * 0.44, w * 0.64, h * 0.46
                p.drawRoundedRect(QRectF(bx, by, bw, bh), w * 0.12, w * 0.12)
                # Keyhole
                p.setBrush(QColor("#021218"))
                cx = w / 2.0
                p.drawEllipse(QPointF(cx, by + bh * 0.38), w * 0.085, w * 0.085)
                p.drawRoundedRect(QRectF(cx - w * 0.042, by + bh * 0.42, w * 0.084, bh * 0.30), 2, 2)

        class _UnlockPinDialog(QDialog):
            def __init__(self, parent=None):
                super().__init__(parent)
                self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
                self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                self.setModal(True)
                self.setFixedWidth(560)
                self._drag_pos = None

                root = QVBoxLayout(self)
                root.setContentsMargins(0, 0, 0, 0)

                shell = QFrame()
                shell.setObjectName("PinShell")
                shell.setStyleSheet(f"""
                    QFrame#PinShell {{
                        background: rgba(2, 12, 22, 244);
                        border: 1.5px solid {C.BORDER_B};
                        border-radius: 14px;
                    }}
                """)
                shell_lay = QVBoxLayout(shell)
                shell_lay.setContentsMargins(0, 0, 0, 0)
                shell_lay.setSpacing(0)

                # Header bar
                hdr = QFrame()
                hdr.setStyleSheet(
                    "QFrame { background: rgba(4, 24, 34, 130); border: none; "
                    "border-top-left-radius: 13px; border-top-right-radius: 13px; "
                    "border-bottom: 1px solid rgba(0, 212, 255, 65); }"
                )
                hdr_lay = QHBoxLayout(hdr)
                hdr_lay.setContentsMargins(18, 11, 14, 11)
                hdr_lay.setSpacing(10)
                hdr_lay.addWidget(_PadlockIcon(20))
                t_lbl = QLabel("PIN KUNCI LAYAR")
                t_lbl.setFont(hud_font(11, QFont.Weight.Bold))
                t_lbl.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
                hdr_lay.addWidget(t_lbl, 1)
                close_x = QPushButton("×")
                close_x.setFixedSize(26, 26)
                close_x.setFont(hud_font(12, QFont.Weight.Bold))
                close_x.setCursor(Qt.CursorShape.PointingHandCursor)
                close_x.setStyleSheet(
                    f"QPushButton {{ background: transparent; color: {C.TEXT_MED}; "
                    "border: none; border-radius: 13px; }}"
                    "QPushButton:hover { color: #FF5370; background: rgba(255,83,112,28); }"
                )
                close_x.clicked.connect(self.reject)
                hdr_lay.addWidget(close_x)
                shell_lay.addWidget(hdr)

                # 2-Column Body
                body = QHBoxLayout()
                body.setContentsMargins(20, 18, 22, 18)
                body.setSpacing(18)

                # Left info badge card
                badge = QFrame()
                badge.setFixedWidth(182)
                badge.setStyleSheet(f"""
                    QFrame {{
                        background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                            stop:0 rgba(8, 52, 68, 190),
                            stop:1 rgba(3, 24, 34, 210));
                        border: 1.5px solid {C.PRI};
                        border-radius: 12px;
                    }}
                """)
                bl = QVBoxLayout(badge)
                bl.setContentsMargins(14, 18, 14, 18)
                bl.setSpacing(8)
                bl.addStretch(1)
                icon_row = QHBoxLayout()
                icon_row.addStretch()
                icon_row.addWidget(_PadlockIcon(48))
                icon_row.addStretch()
                bl.addLayout(icon_row)

                b_title = QLabel("PENGAMAN CADANGAN")
                b_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
                b_title.setWordWrap(True)
                b_title.setFont(hud_font(8, QFont.Weight.Bold))
                b_title.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
                bl.addWidget(b_title)

                b_desc = QLabel(
                    "PIN minimal 4 karakter untuk akses layar saat pengenalan wajah nonaktif."
                )
                b_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
                b_desc.setWordWrap(True)
                b_desc.setFont(hud_font(7))
                b_desc.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
                bl.addWidget(b_desc)
                bl.addStretch(1)
                body.addWidget(badge, 0)

                # Vertical hairline divider
                vline = QFrame()
                vline.setFixedWidth(1)
                vline.setStyleSheet("background: rgba(0, 212, 255, 50); border: none;")
                body.addWidget(vline)

                # Right form inputs
                form = QVBoxLayout()
                form.setSpacing(8)
                form.addStretch(1)

                def _make_pin_row(label_text: str, placeholder: str) -> QLineEdit:
                    lb = QLabel(label_text)
                    lb.setFont(hud_font(8))
                    lb.setStyleSheet(f"color: {C.TEXT}; background: transparent; border: none;")
                    form.addWidget(lb)

                    row = QHBoxLayout()
                    row.setSpacing(6)
                    ed = QLineEdit()
                    ed.setEchoMode(QLineEdit.EchoMode.Password)
                    ed.setFixedHeight(32)
                    ed.setFont(hud_font(9))
                    ed.setPlaceholderText(placeholder)
                    ed.setStyleSheet(f"""
                        QLineEdit {{
                            background: rgba(4, 24, 34, 220); color: {C.TEXT};
                            border: 1px solid rgba(79, 130, 145, 130);
                            border-radius: 6px; padding: 0 10px;
                            selection-background-color: {C.PRI_GHO};
                        }}
                        QLineEdit:focus {{ border: 1.5px solid {C.PRI}; }}
                    """)
                    row.addWidget(ed, 1)

                    eye = QPushButton("◉")
                    eye.setFixedSize(32, 32)
                    eye.setCheckable(True)
                    eye.setCursor(Qt.CursorShape.PointingHandCursor)
                    eye.setToolTip("Tampilkan / sembunyikan PIN")
                    eye.setStyleSheet(f"""
                        QPushButton {{
                            background: rgba(4, 24, 34, 220); color: {C.TEXT_MED};
                            border: 1px solid rgba(79, 130, 145, 115); border-radius: 6px;
                        }}
                        QPushButton:hover {{ color: {C.PRI}; border-color: {C.PRI}; }}
                        QPushButton:checked {{ color: #10E8B8; border-color: #10E8B8; }}
                    """)
                    eye.toggled.connect(
                        lambda c, e=ed: e.setEchoMode(
                            QLineEdit.EchoMode.Normal if c else QLineEdit.EchoMode.Password
                        )
                    )
                    row.addWidget(eye)
                    form.addLayout(row)
                    return ed

                self._cur_edit = (
                    _make_pin_row("PIN saat ini:", "Masukkan PIN lama")
                    if has_existing else None
                )
                self._new_edit = _make_pin_row("PIN baru (minimal 4 karakter):", "Minimal 4 karakter")
                self._rep_edit = _make_pin_row("Ulangi PIN baru:", "Ketik ulang PIN baru")

                self._status = QLabel("●  MIN. 4 KARAKTER")
                self._status.setWordWrap(True)
                self._status.setFont(hud_font(7, QFont.Weight.Bold))
                self._status.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
                form.addWidget(self._status)
                form.addStretch(1)
                body.addLayout(form, 1)
                shell_lay.addLayout(body)

                # Footer bar
                foot = QFrame()
                foot.setStyleSheet(
                    "QFrame { background: rgba(2, 12, 22, 220); border: none; "
                    "border-bottom-left-radius: 13px; border-bottom-right-radius: 13px; "
                    "border-top: 1px solid rgba(0, 212, 255, 50); }"
                )
                f_lay = QHBoxLayout(foot)
                f_lay.setContentsMargins(20, 11, 20, 12)
                f_lay.setSpacing(10)
                f_lay.addStretch(1)

                ok_btn = QPushButton("OK")
                ok_btn.setFixedSize(94, 32)
                ok_btn.setFont(hud_font(8, QFont.Weight.Bold))
                ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                ok_btn.setDefault(True)
                ok_btn.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(0, 212, 255, 45); color: #FFFFFF;
                        border: 1.5px solid {C.PRI}; border-radius: 6px;
                    }}
                    QPushButton:hover {{ background: {C.PRI}; color: #021218; }}
                """)
                ok_btn.clicked.connect(self._on_submit)
                f_lay.addWidget(ok_btn)

                cancel_btn = QPushButton("CANCEL")
                cancel_btn.setFixedSize(94, 32)
                cancel_btn.setFont(hud_font(8, QFont.Weight.Bold))
                cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                cancel_btn.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(255, 255, 255, 6); color: {C.TEXT_MED};
                        border: 1px solid rgba(79, 130, 145, 115); border-radius: 6px;
                    }}
                    QPushButton:hover {{ color: #FFFFFF; border-color: {C.PRI}; }}
                """)
                cancel_btn.clicked.connect(self.reject)
                f_lay.addWidget(cancel_btn)
                shell_lay.addWidget(foot)

                root.addWidget(shell)
                self._new_edit.textChanged.connect(self._live_check)
                self._rep_edit.textChanged.connect(self._live_check)
                (self._cur_edit or self._new_edit).setFocus()

            def _live_check(self):
                pin = self._new_edit.text()
                rep = self._rep_edit.text()
                if not pin:
                    self._status.setText("●  MIN. 4 KARAKTER")
                    self._status.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
                elif inputlock.pin_problem(pin):
                    self._status.setText(f"●  {inputlock.pin_problem(pin).upper()}")
                    self._status.setStyleSheet("color: #FFB74D; background: transparent; border: none;")
                elif rep and rep.strip() != pin.strip():
                    self._status.setText("✕  ULANGAN PIN BELUM COCOK")
                    self._status.setStyleSheet("color: #FF5370; background: transparent; border: none;")
                elif rep and rep.strip() == pin.strip():
                    self._status.setText("✓  PIN SIAP DISIMPAN")
                    self._status.setStyleSheet("color: #10E8B8; background: transparent; border: none;")
                else:
                    self._status.setText("●  KETIK ULANG PIN BARU UNTUK KONFIRMASI")
                    self._status.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")

            def _on_submit(self):
                current = self._cur_edit.text() if self._cur_edit is not None else ""
                pin = self._new_edit.text()
                again = self._rep_edit.text()
                problem = inputlock.pin_problem(pin)
                if problem:
                    self._status.setText(f"✕  PIN tidak dapat digunakan: {problem}.")
                    self._status.setStyleSheet("color: #FF5370; background: transparent; border: none;")
                    self._new_edit.setFocus()
                    return
                if again.strip() != pin.strip():
                    self._status.setText("✕  Kedua PIN tidak cocok. Tidak ada perubahan.")
                    self._status.setStyleSheet("color: #FF5370; background: transparent; border: none;")
                    self._rep_edit.setFocus()
                    return
                if inputlock.set_pin(pin, current):
                    self.accept()
                else:
                    self._status.setText("✕  PIN saat ini salah. Tidak ada perubahan.")
                    self._status.setStyleSheet("color: #FF5370; background: transparent; border: none;")
                    if self._cur_edit is not None:
                        self._cur_edit.setFocus()

            def mousePressEvent(self, ev):
                if ev.button() == Qt.MouseButton.LeftButton and ev.position().y() <= 46:
                    self._drag_pos = ev.globalPosition().toPoint() - self.frameGeometry().topLeft()
                super().mousePressEvent(ev)

            def mouseMoveEvent(self, ev):
                if self._drag_pos is not None:
                    self.move(ev.globalPosition().toPoint() - self._drag_pos)
                super().mouseMoveEvent(ev)

            def mouseReleaseEvent(self, ev):
                self._drag_pos = None
                super().mouseReleaseEvent(ev)

        dlg = _UnlockPinDialog(self)
        dlg.adjustSize()
        c = self.geometry().center()
        dlg.move(c.x() - dlg.width() // 2, c.y() - dlg.height() // 2)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._log.append_log("SYS: PIN kunci layar berhasil disimpan.")

    def _toggle_brief(self):
        from memory.config_manager import get_brief_enabled, save_brief_enabled
        new_val = not get_brief_enabled()
        save_brief_enabled(new_val)
        self._update_brief_btn(new_val)
        try:
            from core.routines import desktop as _routines
            _routines.set_builtin_enabled("briefing", new_val)
        except Exception as e:
            print(f"[Routines] briefing switch not mirrored: {e}")

    # ── Wake word settings ───────────────────────────────────────────────────

    def _wake_state(self) -> dict:
        if self.wake_get_state:
            try:
                s = self.wake_get_state()
                return {"ready": bool(s.get("ready")),
                        "enabled": bool(s.get("enabled")),
                        "awake": bool(s.get("awake"))}
            except Exception:
                pass
        ready, enabled = False, False
        try:
            from core.wake_word import is_ready
            from memory.config_manager import get_wake_word_enabled
            ready, enabled = is_ready(), get_wake_word_enabled()
        except Exception:
            pass
        return {"ready": ready, "enabled": enabled, "awake": True}

    def _refresh_wake_btns(self):
        if not hasattr(self, '_wake_btn'):
            return
        st = self._wake_state()
        _on, _off = btn_css("on"), btn_css("off")
        self._wake_btn.setEnabled(True)
        if not st["ready"]:
            self._wake_btn.setText("◈  KATA PANGGILAN: UNDUH")
            self._wake_btn.setStyleSheet(_off)
            self._wake_sleep_btn.hide()
        elif st["enabled"]:
            self._wake_btn.setText("◈  KATA PANGGILAN: ON")
            self._wake_btn.setStyleSheet(_on)
            self._wake_sleep_btn.show()
            self._wake_sleep_btn.setText("◈  TIDUR SEKARANG" if st["awake"] else "◈  BANGUNKAN")
            self._wake_sleep_btn.setStyleSheet(_off)
        else:
            self._wake_btn.setText("◈  KATA PANGGILAN: OFF")
            self._wake_btn.setStyleSheet(_off)
            self._wake_sleep_btn.hide()

    def _refresh_talk_btns(self):
        if not hasattr(self, "_ptt_btn"):
            return
        from core.hotkey import chord_label
        from memory.config_manager import get_push_to_talk_enabled

        ptt = get_push_to_talk_enabled()
        self._ptt_btn.setText(f"◈  TEKAN-BICARA: {chord_label()}" if ptt
                              else "◈  TEKAN-BICARA: OFF")
        self._ptt_btn.setStyleSheet(btn_css("on" if ptt else "off"))
        self._ptt_btn.setToolTip(
            "Mikrofon tertutup sampai Anda menahan tombol pintasan." if ptt
            else "Tahan tombol untuk berbicara alih-alih mikrofon aktif terus-menerus.")

    def _refresh_hud_btn(self):
        self._hud_btn.setText("◈  HUD: LOGO HOLOGRAM")
        self._hud_btn.setStyleSheet(btn_css("choice"))
        self._hud_btn.setToolTip("Buka jendela kustomisasi & ukuran logo pusat.")

    def _toggle_hud_style(self):
        self._open_logo_overlay()

    def _open_logo_overlay(self):
        ov = getattr(self, "_logo_overlay", None)
        if ov is not None and ov.isVisible():
            ov.hide()
            return
        cw = self.centralWidget()
        ov = LogoOverlay(parent=cw)
        ov.logo_picked.connect(self.hud._logo.import_logo)
        ov.logo_scale_changed.connect(self._apply_logo_scale)
        ov.logo_reset.connect(self._reset_logo)
        ov.holo_picked.connect(self.hud._logo.import_holo_avatar)
        ov.holo_reset.connect(self.hud._logo.reset_holo_avatar)
        self._show_popup(ov, LogoOverlay._OW, LogoOverlay._OH)
        self._logo_overlay = ov

    def _toggle_ptt(self):
        from memory.config_manager import (get_push_to_talk_enabled,
                                           save_push_to_talk_enabled)
        want = not get_push_to_talk_enabled()
        save_push_to_talk_enabled(want)
        scope = None
        if self.on_push_to_talk:
            try:
                scope = self.on_push_to_talk(want)
            except Exception as e:
                self._log.append_log(f"ERR: Tekan-untuk-bicara gagal — {e}")
                save_push_to_talk_enabled(False)
                want = False
        self._apply_ptt_shortcut(want and scope != "global")
        self._refresh_talk_btns()

    def _apply_ptt_shortcut(self, needed: bool):
        from PyQt6.QtGui import QKeySequence, QShortcut
        from core.hotkey import qt_sequence

        if not needed:
            sc = getattr(self, "_ptt_sc", None)
            if sc is not None:
                sc.setEnabled(False)
                self._ptt_sc = None
            self._ptt_hold(False)
            return
        if getattr(self, "_ptt_sc", None) is not None:
            return

        self._ptt_release = QTimer(self)
        self._ptt_release.setSingleShot(True)
        self._ptt_release.setInterval(420)
        self._ptt_release.timeout.connect(lambda: self._ptt_hold(False))

        def _press():
            self._ptt_hold(True)
            self._ptt_release.start()

        self._ptt_sc = QShortcut(QKeySequence(qt_sequence()), self)
        self._ptt_sc.setAutoRepeat(True)
        self._ptt_sc.activated.connect(_press)

    def _ptt_hold(self, held: bool):
        cb = getattr(self, "ptt_hold", None)
        if cb:
            try:
                cb(bool(held))
            except Exception:
                pass

    def _toggle_wake_word(self):
        st = self._wake_state()
        if not st["ready"]:
            self._wake_btn.setText("⬇  MENGUNDUH… (sekali saja)")
            self._wake_btn.setEnabled(False)
            def _work():
                try:
                    from core.wake_word import install_and_download
                    ok, msg = install_and_download(
                        logger=lambda m: self._log_sig.emit(f"SYS: {m}"))
                except Exception as e:
                    ok, msg = False, str(e)
                if ok and self.on_wake_toggle:
                    try:
                        self.on_wake_toggle(True)
                    except Exception:
                        pass
                self._wake_dl_sig.emit(ok, msg)
            threading.Thread(target=_work, daemon=True).start()
            return
        if self.on_wake_toggle:
            try:
                self.on_wake_toggle(not st["enabled"])
            except Exception:
                pass
        self._refresh_wake_btns()

    def _on_wake_install_done(self, ok: bool, msg: str):
        self._log_sig.emit(f"SYS: {'Kata panggilan siap.' if ok else 'Gagal memasang kata panggilan: ' + msg}")
        self._refresh_wake_btns()

    def _tap_wake_manual(self):
        if self.on_wake_manual:
            try:
                self.on_wake_manual()
            except Exception:
                pass
        self._refresh_wake_btns()

    def _update_brief_btn(self, enabled: bool):
        if not hasattr(self, '_brief_btn'):
            return
        self._brief_btn.setText("◈  RINGKASAN PAGI: ON" if enabled else "◈  RINGKASAN PAGI: OFF")
        self._brief_btn.setStyleSheet(btn_css("on" if enabled else "off"))

    def _open_customize(self):
        cfg = _read_full_config()
        if self._customize_overlay:
            try:
                self._customize_overlay.hide()
            except RuntimeError:
                pass
        cw = self.centralWidget()
        ov = CustomizeOverlay(
            cfg.get("assistant_name", "Latoel Nexus") or "Latoel Nexus",
            cfg.get("user_name", ""),
            cfg.get("ui_color", "") or DEFAULT_UI_COLOR,
            cfg.get("voice_name", ""),
            parent=cw,
        )
        ov.on_preview = self._preview_ui_color
        ov.saved.connect(self._apply_name_update)
        self._show_popup(ov, CustomizeOverlay._OW, CustomizeOverlay._OH)
        self._customize_overlay = ov

    def _preview_ui_color(self, hex_color: str):
        old = current_palette()
        if apply_ui_accent(hex_color):
            retheme_all_widgets(old, current_palette())

    def _apply_name_update(self, name: str, user_name: str, ui_color: str = "",
                           voice: str = ""):
        self._assistant_name = name.strip() or "Latoel Nexus"
        display = self._assistant_name.upper()
        self.setWindowTitle(f"{display} — {APP_VERSION}")
        self._title_lbl.setText(display)
        self._title_lbl.setToolTip(self._subtitle(display))
        self._log._ai_name_lc = self._assistant_name.lower()
        self.hud._assistant_name = display

        color_changed = False
        if ui_color:
            old = current_palette()
            if apply_ui_accent(ui_color):
                retheme_all_widgets(old, current_palette())
                color_changed = old["PRI"] != C.PRI

        voice_changed = False
        if voice:
            from memory.config_manager import get_voice, save_voice
            if voice != get_voice():
                save_voice(voice)
                voice_changed = True

        try:
            from memory.config_manager import update_config
            fields = {"assistant_name": self._assistant_name, "user_name": user_name.strip()}
            if ui_color:
                fields["ui_color"] = ui_color.strip().lower()
            update_config(**fields)
            self._log.append_log(f"SYS: Identitas diperbarui — {display}")
            if color_changed:
                self._log.append_log(f"SYS: Warna antarmuka diterapkan — {ui_color}")
            if voice_changed:
                self._log.append_log(f"SYS: Suara diatur — {voice}")
        except Exception as e:
            self._log.append_log(f"ERR: Gagal menyimpan konfigurasi — {e}")

        self._refresh_identity_rows()

        if voice_changed and self.on_voice_change:
            self.on_voice_change()

    def _centre_overlay(self, ov) -> None:
        self._show_popup(ov)

    # ── Pop-ups: one at a time, always inside the window ─────────────────────
    _POPUP_TYPES = ("SetupOverlay", "CustomizeOverlay", "HelpOverlay", "PluginManagerOverlay",
                    "AudioDeviceOverlay", "MemoryOverlay", "PluginSettingsOverlay",
                    "RemoteKeyOverlay", "ProvidersOverlay", "AppearanceOverlay", "LogoOverlay",
                    "BridgePanel", "BridgeQrWindow", "AboutOverlay")

    def _popups(self) -> list:
        cw = self.centralWidget()
        if cw is None:
            return []
        return [w for w in cw.children()
                if isinstance(w, QWidget) and type(w).__name__ in self._POPUP_TYPES]

    def _close_popups(self, keep=None) -> None:
        for w in self._popups():
            if w is keep or not w.isVisible() or type(w).__name__ == "SetupOverlay":
                continue
            try:
                if type(w).__name__ == "AppearanceOverlay":
                    self._close_appearance()
                elif hasattr(w, "_do_close"):
                    w._do_close()
                else:
                    w.hide()
            except RuntimeError:
                pass

    def _show_popup(self, ov, w: int | None = None, h: int | None = None) -> None:
        self._close_popups(keep=ov)
        self._close_setup()
        self._close_controls()
        self._close_file_drawer()
        if w is None or h is None:
            ov.adjustSize()
            hint = ov.sizeHint()
            w = w or max(ov.width(), hint.width())
            h = h or max(ov.height(), hint.height())
        ov._want = (int(w), int(h))
        self._fit_popup(ov)
        ov.show()
        ov.raise_()

    def _fit_popup(self, ov) -> None:
        cw = self.centralWidget()
        want_w, want_h = getattr(ov, "_want", (ov.width(), ov.height()))
        top = (self._header.height() + 6) if hasattr(self, "_header") else 8
        dock_h = (self._dock.height() + 4) if hasattr(self, "_dock") else 8
        # Keep the bottom chat pill + corner telemetry cards visible under all popups
        extra_bottom = 0 if type(ov).__name__ == "SetupOverlay" else 78
        bottom = cw.height() - dock_h - extra_bottom
        if bottom - top < 240:
            top, bottom = 6, cw.height() - 6
        avail_w = max(200, cw.width() - 24)
        if ov.minimumWidth() == ov.maximumWidth() and ov.minimumWidth() > avail_w:
            ov.setFixedWidth(avail_w)
        w = min(want_w, avail_w)
        if ov.minimumWidth() == ov.maximumWidth():
            w = ov.minimumWidth()
        h = max(120, min(want_h, bottom - top))
        ov.setGeometry((cw.width() - w) // 2, top + max(0, (bottom - top - h) // 2), w, h)

    # ── Audio devices ────────────────────────────────────────────────────────

    def _open_audio_devices(self):
        ov = AudioDeviceOverlay(parent=self.centralWidget())
        ov.picked.connect(self._on_audio_devices_applied)
        self._centre_overlay(ov)
        self._audio_overlay = ov

    def _on_audio_devices_applied(self):
        self._log.append_log("SYS: Perangkat audio diperbarui.")
        if self.on_audio_device_change:
            self.on_audio_device_change()

    # ── Engine & providers ───────────────────────────────────────────────────

    def _open_providers(self):
        try:
            ov = ProvidersOverlay(parent=self.centralWidget())
        except ImportError:
            self._log.append_log(
                "SYS: Folder providers tidak terpasang — "
                "asisten berjalan menggunakan Gemini Live.")
            return
        except Exception as e:
            self._log.append_log(f"SYS: Pengaturan penyedia tidak tersedia: {e}")
            return
        ov.changed.connect(self._on_providers_applied)
        self._show_popup(ov, ProvidersOverlay._OW, 520)
        self._providers_overlay = ov

    def _on_providers_applied(self):
        first_run_pending = False
        try:
            from memory.config_manager import update_config
            d = _read_full_config()
            providers = d.get("providers") if isinstance(d.get("providers"), dict) else {}
            mode = str(providers.get("mode") or "gemini").lower()
            updates = {}
            if mode == "gemini" and d.get("gemini_api_key") and d.get("local_only"):
                updates["local_only"] = False
            has_key_or_local = bool(
                (mode == "gemini" and d.get("gemini_api_key"))
                or d.get("local_only")
                or mode == "pipeline"
            )
            if has_key_or_local and (getattr(self, "_first_run_intro_pending", False) or not d.get("onboarding_done")):
                first_run_pending = True
                self._first_run_intro_pending = False
                updates["onboarding_done"] = True
            if updates:
                update_config(**updates)
        except Exception as e:
            self._log.append_log(f"ERR: Gagal menyelaraskan pengaturan awal — {e}")
        self._refresh_identity_rows()
        if not self._ready and self._check_config():
            self._ready = True
            self._apply_state("LISTENING")
            self._assistant_name = _read_full_config().get("assistant_name", "Latoel Nexus") or "Latoel Nexus"
            self._log.append_log(f"SYS: Diinisialisasi. {self._assistant_name} aktif.")
        else:
            self._log.append_log("SYS: Pengaturan mesin disimpan — menyambungkan ulang.")
        if self.on_audio_device_change:
            self.on_audio_device_change()
        if first_run_pending:
            QTimer.singleShot(350, self._open_help_onboarding)

    # ── Memory panel ─────────────────────────────────────────────────────────

    def _open_memory_panel(self):
        ov = MemoryOverlay(parent=self.centralWidget())
        self._centre_overlay(ov)
        self._memory_overlay = ov

    # ── About ────────────────────────────────────────────────────────────────

    def _open_about(self):
        ov = AboutOverlay(parent=self.centralWidget())
        self._centre_overlay(ov)
        self._about_overlay = ov

    def _open_help(self):
        self._show_help_overlay(speak_delay_ms=0)

    def _open_help_onboarding(self):
        prov = getattr(self, "_providers_overlay", None)
        if prov is not None:
            try:
                prov.hide()
                prov.deleteLater()
            except Exception:
                pass
            self._providers_overlay = None
        self._log.append_log("SYS: Selamat datang di Latoel Nexus — membuka panduan awal.")
        self._show_help_overlay(speak_delay_ms=2500)

    def _show_help_overlay(self, speak_delay_ms: int = 0):
        ov = HelpOverlay(parent=self.centralWidget())
        ov.speak_requested.connect(self._speak_help)
        ov.stop_requested.connect(self._do_interrupt)
        self._centre_overlay(ov)
        self._help_overlay = ov
        if speak_delay_ms > 0:
            def _speak_if_open():
                if getattr(self, "_help_overlay", None) is ov and ov.isVisible():
                    self._speak_help(HelpOverlay.INTRO_SCRIPT)
            QTimer.singleShot(speak_delay_ms, _speak_if_open)
        else:
            self._speak_help(HelpOverlay.INTRO_SCRIPT)

    def _speak_help(self, script: str):
        if not script:
            return
        if self.on_text_command:
            prompt = ("Bacakan teks berikut secara persis, tenang, dan jelas dalam Bahasa Indonesia tanpa menambahkan komentar atau memanggil tool apa pun:\n\n" + script)
            threading.Thread(target=self.on_text_command, args=(prompt,), daemon=True).start()

    # ── Irreversible-action confirmation ─────────────────────────────────────

    def _show_confirm_banner(self, title: str, detail: str):
        self._hide_confirm_banner()
        ov = ConfirmBanner(title, detail, parent=self.centralWidget())
        ov.answered.connect(self._on_confirm_answered)
        self._centre_overlay(ov)
        self._confirm_overlay = ov

    def _hide_confirm_banner(self):
        ov = getattr(self, "_confirm_overlay", None)
        if ov is not None:
            ov.hide()
            ov.deleteLater()
            self._confirm_overlay = None

    def _on_confirm_answered(self, accepted: bool):
        self._hide_confirm_banner()
        try:
            from core.confirm import resolve
            resolve(bool(accepted))
        except Exception as e:
            self._log.append_log(f"ERR: Konfirmasi gagal — {e}")

    def _handle_ui_menu(self, menu: str) -> None:
        m = str(menu or "").strip().lower()
        if m == "atur":
            want = not bool(getattr(self, "_hub_active", False))
            if hasattr(self, "_drawer_btn"):
                self._drawer_btn.setChecked(want)
            self._toggle_drawer(want)
        elif m == "tampilan":
            self._open_appearance()
        elif m == "keahlian":
            self._on_skill_dock_clicked()
        elif m == "plugin":
            self._open_plugin_manager()
        elif m == "pengaturan_plugin":
            self._on_control_hub_action("plugin_settings")
        elif m == "memori":
            self._open_memory_panel()
        elif m == "layar":
            self._toggle_fullscreen()
        elif m == "tutup":
            self._close_popups()
            self._close_controls()
            self._close_skill_map()
        elif m in (
            "providers", "customize", "plugin_settings", "audio", "whatsapp",
            "ptt", "remote", "pin", "autostart", "shortcut", "brief",
        ):
            self._on_control_hub_action(m)

    def _open_plugin_manager(self):
        plugins = self.get_plugins() if self.get_plugins else []
        cw = self.centralWidget()
        ov = PluginManagerOverlay(
            plugins,
            parent=cw,
            reload_cb=getattr(self, "reload_plugins", None),
        )
        self._show_popup(ov, ov.sizeHint().width(), ov.sizeHint().height())
        self._plugin_manager_overlay = ov

    def _open_plugin_settings(self):
        sections = self.get_plugin_settings() if self.get_plugin_settings else []
        cw = self.centralWidget()
        ov = PluginSettingsOverlay(sections, parent=cw)
        self._show_popup(ov, PluginSettingsOverlay._OW, 560)
        self._plugin_settings_overlay = ov

    def _fit_skill_map(self) -> None:
        ov = getattr(self, "_skill_map_overlay", None)
        if ov is None or not hasattr(self, "_centre_stage"):
            return
        if hasattr(self, "_hud_cam_stack") and self._hud_cam_stack.currentIndex() != 0:
            return
        ov.setGeometry(self._centre_stage.rect())
        ov.raise_()
        self._fit_edge_tabs()

    def _on_skill_dock_clicked(self) -> None:
        self._close_popups()
        self._close_controls()
        self._close_file_drawer()
        ov = getattr(self, "_skill_map_overlay", None)
        if ov is not None and ov.isVisible() and getattr(ov, "_revealed", False):
            ov.hide_nodes()
        else:
            self._open_skill_map(reveal=True)

    def _update_skill_map_snapshot(self, notify: bool = False) -> dict:
        ov = getattr(self, "_skill_map_overlay", None)
        snap = ov.get_state_snapshot() if (ov is not None and hasattr(ov, "get_state_snapshot")) else {}
        self._skill_map_snapshot = snap
        if notify:
            ev = getattr(self, "_skill_map_done_event", None)
            if ev is not None:
                ev.set()
        return snap

    def _handle_skill_map_mode(self, mode: str) -> None:
        m = str(mode or "open").strip().lower()
        ov = getattr(self, "_skill_map_overlay", None)
        try:
            if m == "close":
                if ov is not None and ov.isVisible():
                    ov.hide_nodes()
            elif m == "toggle":
                self._on_skill_dock_clicked()
            elif m in ("next", "prev", "plugin", "harian", "dev", "kustom") or m.startswith("page_"):
                self._open_skill_map(reveal=True)
                ov = getattr(self, "_skill_map_overlay", None)
                if ov is None:
                    return
                if m == "next":
                    ov._change_page(1)
                elif m == "prev":
                    ov._change_page(-1)
                elif m.startswith("page_"):
                    try:
                        idx = max(0, int(m.split("_", 1)[1]) - 1)
                        ov.go_to_page(idx)
                    except ValueError:
                        pass
                elif hasattr(ov, "go_to_category"):
                    ov.go_to_category(m)
                else:
                    cat_map = {"plugin": 0, "harian": 1, "dev": 2, "kustom": 3}
                    ov.go_to_page(cat_map.get(m, 0))
            else:
                self._open_skill_map(reveal=True)
        finally:
            self._update_skill_map_snapshot(notify=True)

    def _open_skill_map(self, reveal: bool = True):
        from gui.skill_map import SkillMapOverlay
        if getattr(self, "_hub_active", False):
            self._close_setup()
        if not getattr(self, "_skill_map_active", False):
            self._skill_map_prev_panels = {
                "left": self._left_panel.isVisible() if hasattr(self, "_left_panel") else False,
                "right": self._right_panel.isVisible() if hasattr(self, "_right_panel") else False,
                "subsys": self._subsys.isVisible() if hasattr(self, "_subsys") else False,
                "content": self._content_panel.isVisible() if hasattr(self, "_content_panel") else False,
                "quiz": self._quiz_panel.isVisible() if hasattr(self, "_quiz_panel") else False,
            }
            self._skill_map_active = True
            if hasattr(self, "_left_panel"):
                self._left_panel.hide()
            if hasattr(self, "_right_panel"):
                self._right_panel.hide()
            if hasattr(self, "_subsys"):
                self._subsys.hide()
            if hasattr(self, "_cmd_panel"):
                self._cmd_panel.hide()
            if hasattr(self, "_content_panel"):
                self._content_panel.hide()
            if hasattr(self, "_quiz_panel"):
                self._quiz_panel.hide()

        ov = getattr(self, "_skill_map_overlay", None)
        if ov is None:
            ov = SkillMapOverlay(
                plugins_cb=lambda: (self.get_plugins() if callable(self.get_plugins) else []),
                reload_cb=lambda: (self.reload_plugins() if callable(getattr(self, "reload_plugins", None)) else []),
                parent=self._centre_stage,
            )
            ov.state_changed.connect(lambda: self._update_skill_map_snapshot(notify=False))
            ov.plugin_manager_requested.connect(self._open_plugin_manager)
            ov.wa_qr_requested.connect(self._open_bridge_panel)
            ov.wa_panel_requested.connect(self._open_bridge_panel)
            ov.attach_requested.connect(lambda: self._drop_zone._browse())
            ov.mic_requested.connect(self._toggle_mute)
            ov.stop_requested.connect(self._do_interrupt)
            ov.chat_submitted.connect(self._on_skill_map_chat)
            ov.closed.connect(self._on_skill_map_closed)
            self._skill_map_overlay = ov

        self._fit_skill_map()
        ov.show()
        ov.setFocus()
        if reveal:
            ov.reload_data()
            ov.start_reveal(instant=False)
        else:
            ov.hide_nodes()
        QTimer.singleShot(0, self._fit_skill_map)

    def _close_skill_map(self) -> None:
        ov = getattr(self, "_skill_map_overlay", None)
        if ov is not None and ov.isVisible():
            ov.hide_nodes()
        else:
            self._on_skill_map_closed()

    def _on_skill_map_closed(self) -> None:
        if not getattr(self, "_skill_map_active", False):
            return
        self._skill_map_active = False
        self._skill_map_prev_panels = None
        if hasattr(self, "_chat_close_btn"):
            self._chat_close_btn.hide()
        if hasattr(self, "_tasks_close_btn"):
            self._tasks_close_btn.hide()
        # Keep the retired 3-column dashboard permanently hidden.
        self._fit_side_columns()

    def _toggle_chat_drawer(self) -> None:
        self._close_popups()
        self._close_controls()
        self._close_file_drawer()
        if hasattr(self, "_right_panel") and self._right_panel.isVisible():
            self._hide_chat_drawer()
            return
        if hasattr(self, "_right_panel"):
            self._right_panel.show()
        if hasattr(self, "_chat_close_btn"):
            self._chat_close_btn.show()
        if hasattr(self, "_comm_panel"):
            self._comm_panel._place_header()
            self._comm_panel.update()
        QTimer.singleShot(0, self._fit_skill_map)

    def _hide_chat_drawer(self) -> None:
        if hasattr(self, "_right_panel"):
            self._right_panel.hide()
        if hasattr(self, "_chat_close_btn"):
            self._chat_close_btn.hide()
        QTimer.singleShot(0, self._fit_skill_map)

    def _toggle_tasks_drawer(self) -> None:
        self._close_popups()
        self._close_controls()
        self._close_file_drawer()
        if hasattr(self, "_left_panel") and self._left_panel.isVisible():
            self._hide_tasks_drawer()
            return
        for name in ("_sys_panel", "_apps_panel", "_net_panel", "_status_panel"):
            if hasattr(self, name):
                getattr(self, name).hide()
        if hasattr(self, "_tasks_panel"):
            self._tasks_panel.show()
        if hasattr(self, "_tasks_close_btn"):
            self._tasks_close_btn.show()
        if hasattr(self, "_left_panel"):
            self._left_panel.show()
        self._refresh_tasks()
        QTimer.singleShot(0, self._fit_skill_map)

    def _hide_tasks_drawer(self) -> None:
        if hasattr(self, "_left_panel"):
            self._left_panel.hide()
        if hasattr(self, "_tasks_close_btn"):
            self._tasks_close_btn.hide()
        QTimer.singleShot(0, self._fit_skill_map)

    def _on_skill_map_chat(self, text: str):
        # Keep the unified Home Deck visible and pop out the closable chat drawer
        if hasattr(self, "_right_panel"):
            self._right_panel.show()
        if hasattr(self, "_chat_close_btn"):
            self._chat_close_btn.show()
        if hasattr(self, "_comm_panel"):
            self._comm_panel._place_header()
            self._comm_panel.update()
        if hasattr(self, "_input") and self._input is not None:
            if hasattr(self._input, "setPlainText"):
                self._input.setPlainText(text)
            elif hasattr(self._input, "setText"):
                self._input.setText(text)
            self._send()
        QTimer.singleShot(0, self._fit_skill_map)

    # ── WhatsApp Bridge (hidden background process) ──────────────────────────
    def _subscribe_bridge(self) -> None:
        """Feed the manager's worker-thread callbacks into Qt signals. The
        lambdas do nothing but emit — all widget work happens in the slots."""
        try:
            from core import bridge_manager
            bridge_manager.manager().subscribe(
                on_line=lambda line, important: self._bridge_log_sig.emit(line),
                on_status=lambda status, detail: self._bridge_status_sig.emit(status, detail),
            )
        except Exception as e:
            print(f"[WA-Bridge] GUI subscribe failed: {e}")

    def _open_bridge_panel(self):
        if not self.isVisible() or self.isMinimized():
            self.showNormal()
            self.raise_()
            self.activateWindow()
        cw = self.centralWidget()
        ov = getattr(self, "_bridge_panel", None)
        if ov is None:
            ov = BridgePanel(parent=cw)
            ov.closed.connect(self._on_bridge_qr_closed)
            self._bridge_panel = ov
        else:
            try:
                ov.refresh()
            except RuntimeError:
                ov = BridgePanel(parent=cw)
                ov.closed.connect(self._on_bridge_qr_closed)
                self._bridge_panel = ov
        self._show_popup(ov, BridgePanel._OW, 520)
        self._update_bridge_qr_btn(True)

    # ── Unified WA Bridge + QR: route all QR triggers to the same panel ──────
    def _show_bridge_qr(self):
        self._open_bridge_panel()

    def _hide_bridge_qr(self):
        """Qt slot — back to the background; the bridge keeps running."""
        ov = getattr(self, "_bridge_qr_window", None)
        if ov is not None:
            try:
                ov.hide()
            except RuntimeError:
                self._bridge_qr_window = None
        self._update_bridge_qr_btn(False)

    def _toggle_bridge_qr(self):
        ov = getattr(self, "_bridge_qr_window", None)
        visible = False
        if ov is not None:
            try:
                visible = ov.isVisible()
            except RuntimeError:
                self._bridge_qr_window = None
        if visible:
            self._hide_bridge_qr()
        else:
            self._show_bridge_qr()

    def _on_bridge_qr_closed(self):
        self._update_bridge_qr_btn(False)

    def _update_bridge_qr_btn(self, visible: bool):
        btn = getattr(self, "_bridge_qr_btn", None)
        if btn is not None:
            btn.setText("◈  SEMBUNYIKAN JENDELA / QR BRIDGE" if visible
                        else "◈  TAMPILKAN JENDELA / QR BRIDGE")

    def _on_bridge_status(self, status: str, detail: str):
        ov = getattr(self, "_bridge_panel", None)
        if ov is not None:
            try:
                ov.set_status(status, detail)
            except RuntimeError:        # panel's C++ object already deleted
                self._bridge_panel = None
        qr = getattr(self, "_bridge_qr_window", None)
        if qr is not None:
            try:
                qr.set_status(status, detail)
            except RuntimeError:
                self._bridge_qr_window = None
        tray = getattr(self, "_tray", None)
        if tray is not None:
            tray.setToolTip(f"{self._assistant_name} — WA Bridge: {status}")
            act = getattr(self, "_tray_bridge_act", None)
            if act is not None:
                act.setText(f"WhatsApp Bridge: {status}")
        if status == "PERLU SCAN QR":
            if not self._bridge_qr_notified:
                self._bridge_qr_notified = True
                if tray is not None:
                    tray.showMessage(
                        "WhatsApp perlu scan QR ulang",
                        "Sesi bridge terputus / tidak tersinkron. Buka ATUR → "
                        "TAMPILKAN JENDELA / QR BRIDGE, pindai, lalu sembunyikan "
                        "kembali ke latar belakang. Auto-restart ditahan selama "
                        "menunggu scan.",
                        QSystemTrayIcon.MessageIcon.Warning, 8000)
        else:
            self._bridge_qr_notified = False

    def _on_bridge_log(self, line: str):
        ov = getattr(self, "_bridge_panel", None)
        if ov is not None:
            try:
                ov.append_log(line)
            except RuntimeError:
                self._bridge_panel = None

    # ── System tray: the app keeps working with the window out of sight ──────
    def _build_tray(self) -> None:
        self._tray = None
        self._tray_bridge_act = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        try:
            tray = QSystemTrayIcon(load_window_icon(), self)
            menu = QMenu(self)
            menu.setStyleSheet(
                f"QMenu {{ background: {C.PANEL}; color: {C.TEXT}; "
                f"border: 1px solid {C.BORDER_B}; }}"
                f"QMenu::item {{ padding: 6px 18px; }}"
                f"QMenu::item:selected {{ background: {C.PRI_GHO}; }}"
                f"QMenu::item:disabled {{ color: {C.TEXT_DIM}; }}")
            # Menu klik-kanan yang bersih: dua aksi saja. Kontrol WhatsApp
            # Bridge tetap lengkap di jendela utama (ATUR → panel Bridge);
            # statusnya masih terlihat lewat tooltip ikon tray.
            show_act = menu.addAction("Tampilkan Latoel Nexus")
            show_act.triggered.connect(self._restore_from_external)
            menu.addSeparator()
            quit_act = menu.addAction("Keluar Sepenuhnya")
            quit_act.triggered.connect(self._quit_from_tray)
            tray.setContextMenu(menu)
            tray.setToolTip(f"{self._assistant_name} — asisten aktif")
            tray.activated.connect(self._on_tray_activated)
            tray.show()
            self._tray = tray
            app = QApplication.instance()
            if app is not None:
                app.aboutToQuit.connect(tray.hide)
            try:
                from core import bridge_manager
                snap = bridge_manager.manager().snapshot()
                self._on_bridge_status(snap.get("status", "BERHENTI"),
                                       snap.get("detail", ""))
            except Exception:
                pass
        except Exception as e:
            print(f"[Tray] unavailable: {e}")

    def _on_tray_activated(self, reason) -> None:
        # Klik kiri / klik ganda selalu menampilkan jendela — tidak pernah
        # menyembunyikannya, jadi ikon tray tidak bisa "menghilangkan" AMI
        # secara tak sengaja. Menyembunyikan = tombol tutup jendela.
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self._restore_from_external()

    def request_restore(self) -> None:
        """Thread-safe: bring the window back from the tray. Emitted by the
        single-instance guard (core/single_instance.py) when a second launch
        sends SHOW — the slot below runs on the Qt thread."""
        self._restore_sig.emit()

    def _restore_from_external(self) -> None:
        """Qt slot for _restore_sig and the tray's "Tampilkan AMI" / left
        click: un-minimize / un-hide and take focus. This never hides — a
        click while the window is already visible just raises it to the
        front."""
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        if _OS == "Windows":
            try:
                import ctypes
                hwnd = int(self.winId())
                u32 = ctypes.windll.user32
                u32.ShowWindow(hwnd, 9)  # SW_RESTORE
                u32.BringWindowToTop(hwnd)
                u32.SetForegroundWindow(hwnd)
            except Exception:
                pass
        self.raise_()
        self.activateWindow()

    def request_minimize(self) -> None:
        """Thread-safe: minimize Nexus to the taskbar while voice stays active."""
        self._minimize_sig.emit()

    def _minimize_from_external(self) -> None:
        """Qt slot for _minimize_sig: minimize so the newly opened browser
        immediately takes full screen focus without Windows blocking it."""
        if not self.isVisible() or self.isMinimized():
            return
        if _OS == "Windows":
            try:
                import ctypes
                ctypes.windll.user32.ShowWindow(int(self.winId()), 6)  # SW_MINIMIZE
                return
            except Exception:
                pass
        self.showMinimized()

    def _quit_from_tray(self) -> None:
        """Aksi "Keluar Sepenuhnya" — penutupan tuntas, bukan sembunyi ke tray.

        Urutan: sembunyikan ikon tray, minta proses anak whatsapp-bridge
        berhenti di worker thread (taskkill bisa memblokir beberapa detik —
        tidak boleh di thread Qt), lalu keluar dari QApplication. Sisi lain
        dari rantai ini sudah terpasang: aboutToQuit melepas QLocalServer /
        QLockFile single-instance (core/single_instance.py), dan main()
        mengulangi stop bridge secara blocking lewat jarvis.finish() sehingga
        anak itu pasti mati sebelum proses keluar lewat _exit_process().
        """
        self._quit_requested = True
        tray = getattr(self, "_tray", None)
        if tray is not None:
            tray.hide()
        try:
            from core import bridge_manager
            threading.Thread(target=bridge_manager.manager().stop,
                             name="wa-bridge-quit", daemon=True).start()
        except Exception as e:
            print(f"[Tray] bridge stop: {e!r}")
        QApplication.quit()

    def closeEvent(self, e):
        """Closing the window (X button) quits AMI completely — hides the
        tray icon, stops whatsapp-bridge in a worker thread, and exits."""
        if not getattr(self, "_quit_requested", False):
            self._quit_requested = True
            tray = getattr(self, "_tray", None)
            if tray is not None:
                tray.hide()
            try:
                from core import bridge_manager
                threading.Thread(target=bridge_manager.manager().stop,
                                 name="wa-bridge-quit", daemon=True).start()
            except Exception as exc:
                print(f"[Tray] bridge stop: {exc!r}")
        e.accept()
        QApplication.quit()

    def _hide_to_tray(self) -> None:
        """Hide window to system tray when minimized."""
        if not self.isMinimized() or getattr(self, "_quit_requested", False):
            return
        tray = getattr(self, "_tray", None)
        if tray is None or not tray.isVisible():
            return
        self.hide()
        if not self._tray_hint_shown:
            self._tray_hint_shown = True
            tray.showMessage(
                f"{self._assistant_name} tetap berjalan",
                "Asisten dan WhatsApp Bridge tetap aktif di system tray. "
                "Klik ikon untuk membuka kembali; klik tombol Close atau "
                "klik kanan → Keluar Sepenuhnya untuk mematikan.",
                QSystemTrayIcon.MessageIcon.Information, 4000)

    def changeEvent(self, e):
        """Minimizing the window hides it to the system tray when available."""
        if e.type() == QEvent.Type.WindowStateChange and self.isMinimized():
            tray = getattr(self, "_tray", None)
            if (tray is not None and tray.isVisible()
                    and not getattr(self, "_quit_requested", False)):
                QTimer.singleShot(0, self._hide_to_tray)
        super().changeEvent(e)

    # ── Clipboard intelligence ───────────────────────────────────────────────────

    def _on_clipboard_changed(self):
        try:
            text = QApplication.clipboard().text().strip()
            if len(text) >= 10:
                self._clipboard_sig.emit(text)
        except Exception:
            pass

    def _show_clipboard_panel(self, text: str):
        self._clipboard_panel.show_clipboard(text)
        self._position_clipboard_panel()

    def _position_clipboard_panel(self):
        cw = self.centralWidget()
        pw = ClipboardPanel._W
        ph = self._clipboard_panel.sizeHint().height() or ClipboardPanel._H
        x = (cw.width() - pw) // 2
        y = cw.height() - ph - 6
        self._clipboard_panel.setGeometry(x, y, pw, ph)
        self._clipboard_panel.raise_()

    def _on_clipboard_action(self, cmd: str):
        if self.on_text_command:
            threading.Thread(target=self.on_text_command, args=(cmd,), daemon=True).start()

    # ────────────────────────────────────────────────────────────────────────────

    def _do_interrupt(self):
        if self.on_interrupt:
            self.on_interrupt()

    def _toggle_mute(self):
        self._video_auto_muted = False
        self._set_muted(not self._muted)

    def _set_muted(self, muted: bool, note: str = ""):
        muted = bool(muted)
        if muted == self._muted:
            return
        self._muted = muted
        self.hud.muted = muted
        self._style_mute_btn()
        if muted:
            self._apply_state("MUTED")
            self._log.append_log("SYS: Mikrofon dibisukan." + (f" {note}" if note else ""))
        else:
            self._apply_state("LISTENING")
            self._log.append_log("SYS: Mikrofon aktif." + (f" {note}" if note else ""))

    def _style_mute_btn(self):
        if self._muted:
            self._mute_btn.set_look("mic_off", "MIK BISU", "MUTED_C")
        else:
            self._mute_btn.set_look("mic", "MIK AKTIF", "GREEN")
        self._refresh_status_strip()

    def _send(self):
        txt = self._input.toPlainText().strip()
        if not txt: return
        self._input.clear()
        self._log.append_log(f"Anda: {txt.replace(chr(10), ' ')}")
        # Sending re-engages auto-follow: the reader's own message and the
        # reply that follows must be visible even after scrolling up.
        self._log.resume_bottom()
        low = txt.lower()
        if any(k in low for k in (
            "tutup peta", "kembali ke dashboard", "kembali ke tampilan utama",
            "kembali ke awal", "tutup daftar keahlian",
        )):
            try:
                self._close_skill_map()
            except Exception:
                pass
        elif any(k in low for k in (
            "apa saja keahlianmu", "keahlianmu", "daftar keahlian",
            "peta keahlian", "daftar plugin", "apa yang kamu bisa",
            "bisa ngapain", "fiturmu", "daftar fitur",
        )):
            try:
                self._open_skill_map()
            except Exception:
                pass
        if self.on_text_command:
            threading.Thread(target=self.on_text_command, args=(txt,), daemon=True).start()

    def _apply_state(self, state: str):
        self.hud.state    = state
        self.hud.speaking = (state == "SPEAKING")
        if hasattr(self, "_state_chip"):
            self._state_chip.set_state(state)
        if hasattr(self, "_subsys"):
            self._subsys.set_state(state)

    def _check_config(self) -> bool:
        d = _read_full_config()
        if not d.get("os_system"):
            return False
        providers = d.get("providers") if isinstance(d.get("providers"), dict) else {}
        return bool(d.get("gemini_api_key") or d.get("local_only")
                    or str(providers.get("mode") or "").lower() == "pipeline")

    def _open_first_run_providers(self):
        self._first_run_intro_pending = True
        try:
            from memory.config_manager import update_config
            d = _read_full_config()
            if not d.get("os_system"):
                detected = {"darwin": "mac", "windows": "windows"}.get(_OS.lower(), "linux")
                update_config(os_system=detected)
        except Exception as e:
            self._log.append_log(f"ERR: Gagal menyimpan OS awal — {e}")
        QTimer.singleShot(200, self._open_providers)

    def _show_setup(self):
        self._open_first_run_providers()

    def _on_setup_done(self, key: str, os_name: str):
        from memory.config_manager import update_config
        fields = {"os_system": os_name, "local_only": not key}
        if key:
            fields["gemini_api_key"] = key
        update_config(**fields)
        try:
            from core import gemini as _gemini
            _gemini.api_key(refresh=True)
        except Exception:
            pass
        if not key:
            QTimer.singleShot(400, self._open_providers)
        self._ready = True
        if self._overlay:
            self._overlay.hide()
            self._overlay = None
        self._apply_state("LISTENING")
        self._assistant_name = _read_full_config().get("assistant_name", "Latoel Nexus") or "Latoel Nexus"
        self._log.append_log(f"SYS: Diinisialisasi. OS={os_name.upper()}. {self._assistant_name} aktif.")