"""core/system_tools.py — real local system diagnostics for Windows.

Two plain functions, usable from the Live session and from background task
workers alike (core/tasks/tools.py). No Qt, no subprocess — psutil for the
metrics and ctypes for the Windows working-set API, so they are safe on any
worker thread and cost only a moment of CPU.

    system_status()    CPU %, RAM used/total, disk usage, and the five
                       application processes holding the most RAM right now.
    optimize_memory()  gc.collect() plus EmptyWorkingSet on every process
                       that is not in the foreground, then the before/after
                       RAM difference so the caller can report a real number.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import gc
import os
import platform
import time

import psutil

_OS = platform.system()  # "Windows" | "Darwin" | "Linux"

# Processes Windows itself needs resident — trimming them only causes page
# faults and a slower desktop, never more free RAM for the user.
_PROTECTED = {
    "system", "system idle process", "registry", "secure system",
    "memcompression", "smss.exe", "csrss.exe", "wininit.exe",
    "winlogon.exe", "services.exe", "lsass.exe", "dwm.exe",
    "fontdrvhost.exe",
}

PROCESS_SET_QUOTA = 0x0100
PROCESS_QUERY_INFORMATION = 0x0400


def _gb(n: float) -> float:
    return round(n / 1024 ** 3, 2)


def _mb(n: float) -> float:
    return round(n / 1024 ** 2, 1)


def _top_processes(limit: int = 5) -> list[dict]:
    """The `limit` processes with the largest resident set, biggest first."""
    rows = []
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = proc.info
            mem = info.get("memory_info")
            if mem is None or not info.get("pid"):
                continue  # pid 0 = System Idle, has no meaningful RSS
            rows.append({
                "pid": int(info["pid"]),
                "name": str(info.get("name") or "?"),
                "ram_mb": _mb(mem.rss),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    rows.sort(key=lambda r: r["ram_mb"], reverse=True)
    return rows[:limit]


def system_status() -> dict:
    """Snapshot of CPU, RAM, disk and the top RAM consumers — never raises."""
    cpu = psutil.cpu_percent(interval=0.2)
    ram = psutil.virtual_memory()

    drive = (os.environ.get("SystemDrive", "C:") + "\\") if _OS == "Windows" else "/"
    try:
        disk = psutil.disk_usage(drive)
        disk_info = {
            "disk_drive": drive,
            "disk_percent": round(disk.percent, 1),
            "disk_used_gb": _gb(disk.used),
            "disk_total_gb": _gb(disk.total),
            "disk_free_gb": _gb(disk.free),
        }
    except Exception:
        disk_info = {"disk_drive": drive, "disk_percent": None}

    uptime_secs = time.time() - psutil.boot_time()
    out = {
        "cpu_percent": round(cpu, 1),
        "ram_percent": round(ram.percent, 1),
        "ram_used_gb": _gb(ram.used),
        "ram_total_gb": _gb(ram.total),
        **disk_info,
        "top_ram_processes": _top_processes(5),
        "uptime": f"{int(uptime_secs // 3600)}h {int((uptime_secs % 3600) // 60)}m",
        "process_count": len(psutil.pids()),
    }

    # Keep the temperature/GPU readings the old system_status had, when the
    # platform can actually provide them (helpers never raise).
    try:
        from actions.system_monitor import _get_cpu_temp, _get_gpu_usage
        temp, gpu = _get_cpu_temp(), _get_gpu_usage()
        out["cpu_temp_c"] = round(temp, 1) if temp > 0 else None
        out["gpu_percent"] = round(gpu, 1) if gpu >= 0 else None
    except Exception:
        pass
    return out


def _foreground_pid() -> int:
    """PID of the app the user is looking at — it must not be trimmed."""
    if _OS != "Windows":
        return -1
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return -1
        pid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return int(pid.value)
    except Exception:
        return -1


def _trim_working_sets() -> int:
    """Empty the working set of every non-foreground, non-critical process.

    psapi.EmptyWorkingSet first; kernel32.SetProcessWorkingSetSize(-1, -1)
    as the documented fallback. Returns how many processes were trimmed.
    """
    if _OS != "Windows":
        return 0
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.OpenProcess.argtypes = [
        ctypes.wintypes.DWORD, ctypes.wintypes.BOOL, ctypes.wintypes.DWORD]
    kernel32.OpenProcess.restype = ctypes.wintypes.HANDLE
    kernel32.GetCurrentProcess.restype = ctypes.wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
    psapi.EmptyWorkingSet.argtypes = [ctypes.wintypes.HANDLE]
    psapi.EmptyWorkingSet.restype = ctypes.wintypes.BOOL
    kernel32.SetProcessWorkingSetSize.argtypes = [
        ctypes.wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t]
    kernel32.SetProcessWorkingSetSize.restype = ctypes.wintypes.BOOL

    skip_pid = _foreground_pid()
    own_pid = os.getpid()
    trimmed = 0
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            pid = int(proc.info.get("pid") or 0)
            name = str(proc.info.get("name") or "").lower()
            if pid <= 4 or pid == skip_pid or name in _PROTECTED:
                continue
            if pid == own_pid:
                handle = kernel32.GetCurrentProcess()
                pseudo = True
            else:
                handle = kernel32.OpenProcess(
                    PROCESS_SET_QUOTA | PROCESS_QUERY_INFORMATION, False, pid)
                pseudo = False
            if not handle:
                continue
            ok = psapi.EmptyWorkingSet(handle)
            if not ok:
                # (SIZE_T)-1 for both bounds = "trim to the minimum".
                minus1 = ctypes.c_size_t(-1).value
                ok = kernel32.SetProcessWorkingSetSize(handle, minus1, minus1)
            if ok:
                trimmed += 1
            if not pseudo:
                kernel32.CloseHandle(handle)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
        except Exception:
            continue
    return trimmed


def optimize_memory() -> dict:
    """GC + working-set trim; returns the measured RAM difference, never raises."""
    before = psutil.virtual_memory()
    self_before = psutil.Process().memory_info().rss

    collected = gc.collect()
    trimmed = _trim_working_sets()
    time.sleep(0.3)  # let the memory manager settle before measuring

    after = psutil.virtual_memory()
    self_after = psutil.Process().memory_info().rss
    return {
        "before_ram_used_mb": _mb(before.used),
        "after_ram_used_mb": _mb(after.used),
        "freed_mb": _mb(before.used - after.used),
        "before_ram_percent": round(before.percent, 1),
        "after_ram_percent": round(after.percent, 1),
        "processes_trimmed": trimmed,
        "gc_collected": collected,
        "self_rss_before_mb": _mb(self_before),
        "self_rss_after_mb": _mb(self_after),
    }


def format_status(data: dict) -> str:
    """One compact, human-readable report for the model to speak from."""
    lines = [
        f"CPU: {data.get('cpu_percent')}% | "
        f"RAM: {data.get('ram_used_gb')}/{data.get('ram_total_gb')} GB "
        f"({data.get('ram_percent')}%)",
    ]
    if data.get("disk_percent") is not None:
        lines.append(
            f"Disk {data.get('disk_drive')}: {data.get('disk_used_gb')}/"
            f"{data.get('disk_total_gb')} GB ({data.get('disk_percent')}%), "
            f"free {data.get('disk_free_gb')} GB")
    extras = []
    if data.get("cpu_temp_c") is not None:
        extras.append(f"CPU temp {data['cpu_temp_c']} C")
    if data.get("gpu_percent") is not None:
        extras.append(f"GPU {data['gpu_percent']}%")
    extras.append(f"uptime {data.get('uptime')}")
    extras.append(f"{data.get('process_count')} processes")
    lines.append(" | ".join(extras))
    top = data.get("top_ram_processes") or []
    if top:
        lines.append("Top 5 RAM processes: " + "; ".join(
            f"{i}. {p['name']} (pid {p['pid']}) {p['ram_mb']} MB"
            for i, p in enumerate(top, 1)))
    return "\n".join(lines)


def format_optimize(data: dict) -> str:
    """The real before/after numbers, so no caller has to invent a result."""
    return (
        f"RAM cleanup done: system usage {data['before_ram_used_mb']} MB -> "
        f"{data['after_ram_used_mb']} MB (difference {data['freed_mb']} MB). "
        f"{data['processes_trimmed']} process working sets trimmed, "
        f"GC collected {data['gc_collected']} objects. "
        f"This process: {data['self_rss_before_mb']} MB -> "
        f"{data['self_rss_after_mb']} MB. "
        f"System RAM now at {data['after_ram_percent']}%."
    )
