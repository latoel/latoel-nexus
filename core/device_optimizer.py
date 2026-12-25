"""
core/device_optimizer.py
Optimasi RAM Windows & Mode Tablet Layar Sentuh untuk AMI — MARK LVIII.
- Pembersihan working set RAM Windows + garbage collection otomatis saat sleep atau RAM > 80%.
- Pemangkasan buffer log UI agar memori tidak membengkak pada sesi panjang.
- Deteksi otomatis transisi lepas-pasang keyboard (Slate Mode) untuk menampilkan Touch Dock.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import gc
import os
import tkinter as tk
from typing import Callable, Optional


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.wintypes.DWORD),
        ("dwMemoryLoad", ctypes.wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("ullAvailExtendedVirtual", ctypes.c_uint64),
    ]


def get_system_ram_percent() -> float:
    """Ambil persentase penggunaan RAM Windows saat ini tanpa psutil."""
    try:
        stat = _MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return float(stat.dwMemoryLoad)
    except Exception:
        pass
    return 0.0


def get_process_rss_mb() -> float:
    """Ambil ukuran working set proses Python saat ini dalam MB."""
    try:
        class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.wintypes.DWORD),
                ("PageFaultCount", ctypes.wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        hproc = ctypes.windll.kernel32.GetCurrentProcess()
        fn = ctypes.windll.psapi.GetProcessMemoryInfo
        fn.argtypes = [ctypes.wintypes.HANDLE,
                       ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
                       ctypes.wintypes.DWORD]
        if fn(hproc, ctypes.byref(pmc), pmc.cb):
            return round(pmc.WorkingSetSize / (1024 * 1024), 1)
    except Exception:
        pass
    return 0.0


def is_slate_tablet_mode() -> bool:
    """Cek status Windows Convertible Slate Mode: 0 berarti mode tablet tanpa keyboard."""
    if os.name != "nt":
        return False
    try:
        # SM_CONVERTIBLESLATEMODE = 0x2003
        return ctypes.windll.user32.GetSystemMetrics(0x2003) == 0
    except Exception:
        return False


class TabletTouchDock:
    """Bilah tombol besar ramah sentuhan jari saat perangkat digunakan dalam mode tablet."""

    _BG = "#07111f"
    _CARD = "#0d1f38"
    _BORDER = "#24597a"
    _CYAN = "#8fe3ff"
    _WARN = "#ff6b6b"
    _OK = "#5ce1e6"

    def __init__(
        self,
        parent: tk.Tk,
        on_toggle_mic: Optional[Callable[[], None]] = None,
        on_stop_speech: Optional[Callable[[], None]] = None,
        on_toggle_camera: Optional[Callable[[], None]] = None,
        on_toggle_sleep: Optional[Callable[[], None]] = None,
    ) -> None:
        self._parent = parent
        self._on_toggle_mic = on_toggle_mic
        self._on_stop_speech = on_stop_speech
        self._on_toggle_camera = on_toggle_camera
        self._on_toggle_sleep = on_toggle_sleep

        self._win: Optional[tk.Toplevel] = None
        self._visible = False
        self._drag_x = 0
        self._drag_y = 0

    @property
    def visible(self) -> bool:
        return self._visible

    def _build_window(self) -> None:
        if self._win is not None and self._win.winfo_exists():
            return

        win = tk.Toplevel(self._parent)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        try:
            win.attributes("-alpha", 0.94)
        except Exception:
            pass
        win.configure(bg=self._BORDER, padx=1, pady=1)

        outer = tk.Frame(win, bg=self._BG, padx=10, pady=8)
        outer.pack(fill="both", expand=True)

        # Area pegangan geser di sisi kiri untuk memindahkan posisi dock dengan jari
        grip = tk.Label(
            outer,
            text="⋮⋮\nAMI",
            bg=self._BG,
            fg=self._CYAN,
            font=("Segoe UI Semibold", 8),
            padx=6,
            cursor="fleur",
        )
        grip.pack(side="left", padx=(0, 6))
        grip.bind("<ButtonPress-1>", self._start_drag)
        grip.bind("<B1-Motion>", self._on_drag)

        buttons = [
            ("MIK", self._OK, self._on_toggle_mic),
            ("STOP", self._WARN, self._on_stop_speech),
            ("KAMERA", self._CYAN, self._on_toggle_camera),
            ("TIDUR / BANGUN", "#cfefff", self._on_toggle_sleep),
            ("✕", "#7a9bb5", self.hide),
        ]

        for label, fg_col, cb in buttons:
            btn = tk.Button(
                outer,
                text=label,
                command=cb if cb is not None else (lambda: None),
                bg=self._CARD,
                fg=fg_col,
                activebackground="#16355c",
                activeforeground="#ffffff",
                relief="flat",
                bd=0,
                font=("Segoe UI Bold", 10),
                padx=14,
                pady=10,
                cursor="hand2",
            )
            btn.pack(side="left", padx=4)

        win.update_idletasks()
        w = win.winfo_reqwidth()
        h = win.winfo_reqheight()
        sw = self._parent.winfo_screenwidth()
        sh = self._parent.winfo_screenheight()
        x = max(12, (sw - w) // 2)
        y = max(12, sh - h - 64)
        win.geometry(f"{w}x{h}+{x}+{y}")

        self._win = win

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event: tk.Event) -> None:
        if self._win is None:
            return
        nx = self._win.winfo_x() + (event.x - self._drag_x)
        ny = self._win.winfo_y() + (event.y - self._drag_y)
        self._win.geometry(f"+{nx}+{ny}")

    def show(self) -> None:
        self._build_window()
        if self._win is not None and not self._visible:
            self._visible = True
            self._win.deiconify()
            self._win.lift()

    def hide(self) -> None:
        self._visible = False
        if self._win is not None and self._win.winfo_exists():
            self._win.withdraw()

    def destroy(self) -> None:
        self.hide()
        if self._win is not None and self._win.winfo_exists():
            try:
                self._win.destroy()
            except Exception:
                pass
        self._win = None


class DeviceOptimizer:
    def __init__(
        self,
        ui_ref: object,
        on_toggle_mic: Optional[Callable[[], None]] = None,
        on_stop_speech: Optional[Callable[[], None]] = None,
        on_toggle_camera: Optional[Callable[[], None]] = None,
        on_toggle_sleep: Optional[Callable[[], None]] = None,
        ram_threshold_pct: float = 80.0,
        logger: Optional[Callable[[str], None]] = None,
    ) -> None:
        self._ui = ui_ref
        self._ram_threshold = ram_threshold_pct
        self._log = logger or (lambda m: print(f"[Optimizer] {m}"))
        self._running = False
        self._monitor_job: Optional[str] = None
        self._last_slate_state: Optional[bool] = None

        root = getattr(self._ui, "root", None)
        self.touch_dock: Optional[TabletTouchDock] = None
        if isinstance(root, tk.Tk):
            self.touch_dock = TabletTouchDock(
                parent=root,
                on_toggle_mic=on_toggle_mic,
                on_stop_speech=on_stop_speech,
                on_toggle_camera=on_toggle_camera,
                on_toggle_sleep=on_toggle_sleep,
            )

    def start(self) -> None:
        root = getattr(self._ui, "root", None)
        if root is None or self._running:
            return
        self._running = True
        self._last_slate_state = is_slate_tablet_mode()
        self._schedule_tick()

    def stop(self) -> None:
        self._running = False
        root = getattr(self._ui, "root", None)
        if root is not None and self._monitor_job is not None:
            try:
                root.after_cancel(self._monitor_job)
            except Exception:
                pass
            self._monitor_job = None
        if self.touch_dock is not None:
            self.touch_dock.destroy()

    def _schedule_tick(self) -> None:
        root = getattr(self._ui, "root", None)
        if not self._running or root is None:
            return
        self._monitor_job = root.after(3000, self._tick)

    def _tick(self) -> None:
        if not self._running:
            return
        try:
            # 1. Deteksi otomatis saat keyboard perangkat dilepas menjadi mode tablet
            current_slate = is_slate_tablet_mode()
            if self._last_slate_state is False and current_slate is True:
                if self.touch_dock is not None:
                    self.touch_dock.show()
                self._log("Mode Tablet terdeteksi — Touch Dock aktif.")
            elif self._last_slate_state is True and current_slate is False:
                if self.touch_dock is not None and self.touch_dock.visible:
                    self.touch_dock.hide()
                self._log("Mode Laptop terdeteksi — Touch Dock disembunyikan.")
            self._last_slate_state = current_slate

            # 2. Cek lonjakan RAM sistem
            sys_ram = get_system_ram_percent()
            if sys_ram >= self._ram_threshold:
                self.optimize_ram(reason=f"RAM sistem {sys_ram:.0f}%", silent=True)
        finally:
            self._schedule_tick()

    def _trim_ui_logs(self, max_lines: int = 240) -> None:
        """Pangkas baris log lama di widget Tkinter agar tidak menumpuk di memori."""
        for attr in ("log_text", "txt_log", "_log_widget"):
            widget = getattr(self._ui, attr, None)
            if isinstance(widget, tk.Text):
                try:
                    line_count = int(widget.index("end-1c").split(".")[0])
                    if line_count > max_lines:
                        state = str(widget.cget("state"))
                        if state == "disabled":
                            widget.configure(state="normal")
                        widget.delete("1.0", f"{line_count - max_lines}.0")
                        if state == "disabled":
                            widget.configure(state="disabled")
                except Exception:
                    pass

    def optimize_ram(self, reason: str = "manual", silent: bool = False) -> str:
        """Jalankan GC Python, pangkas log UI, dan kosongkan working set RAM Windows."""
        before_mb = get_process_rss_mb()
        self._trim_ui_logs(max_lines=240)
        gc.collect()

        if os.name == "nt":
            try:
                hproc = ctypes.windll.kernel32.GetCurrentProcess()
                ctypes.windll.psapi.EmptyWorkingSet(hproc)
            except Exception:
                pass

        after_mb = get_process_rss_mb()
        sys_ram = get_system_ram_percent()
        msg = (
            f"Optimasi RAM ({reason}) selesai: proses {before_mb} MB -> {after_mb} MB "
            f"(RAM sistem {sys_ram:.0f}%)."
        )
        if not silent:
            self._log(msg)
        return msg

    def set_tablet_mode(self, enabled: bool) -> str:
        """Aktifkan atau sembunyikan bilah kontrol layar sentuh secara manual."""
        if self.touch_dock is None:
            return "Touch Dock tidak tersedia."
        if enabled:
            self.touch_dock.show()
            return "Mode Tablet layar sentuh aktif."
        self.touch_dock.hide()
        return "Mode Tablet layar sentuh dimatikan."