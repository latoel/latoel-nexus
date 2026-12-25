"""
core/activity.py
Pelacak jendela & proses aktif (foreground window) Windows dengan cache 2 detik.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import os
import time

_CACHE_TTL = 2.0
_last_check = 0.0
_cached_line = ""


def _query_foreground() -> str:
    if os.name != "nt":
        return ""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""

        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = (buf.value or "").strip()

        pid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        proc_name = ""
        if pid.value:
            # PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            hproc = kernel32.OpenProcess(0x1000, False, pid.value)
            if hproc:
                try:
                    pbuf = ctypes.create_unicode_buffer(260)
                    size = ctypes.wintypes.DWORD(260)
                    if kernel32.QueryFullProcessImageNameW(hproc, 0, pbuf, ctypes.byref(size)):
                        proc_name = os.path.basename(pbuf.value)
                finally:
                    kernel32.CloseHandle(hproc)

        if not title and not proc_name:
            return ""
        if len(title) > 90:
            title = title[:87] + "..."
        return f"Jendela aktif: {title or '-'} ({proc_name or 'unknown'})"
    except Exception:
        return ""


def get_active_window_situation() -> str:
    global _last_check, _cached_line
    now = time.monotonic()
    if now - _last_check >= _CACHE_TTL:
        _cached_line = _query_foreground()
        _last_check = now
    return _cached_line


try:
    from core import situation
    if hasattr(situation, "register"):
        situation.register("active_window", get_active_window_situation)
except Exception:
    pass