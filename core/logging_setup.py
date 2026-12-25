"""
core/logging_setup.py — setup logging file & crash hook untuk Latoel Nexus.

Pada build Windows `console=False`, output `print()` dan traceback stderr
akan hilang bila tidak diarahkan ke file. Modul ini membuat rotating log di
`%LOCALAPPDATA%\\LatoelNexus\\logs\\` dan memasang hook `sys.excepthook`,
`threading.excepthook`, serta `faulthandler` secara aman.
"""
from __future__ import annotations

import faulthandler
import logging
import os
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

_INITIALIZED = False
_CRASH_FH = None
_LOG_PATH: Path | None = None


def log_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / "LatoelNexus" / "logs"
    return Path(__file__).resolve().parent.parent / "logs"


def get_log_path() -> Path | None:
    return _LOG_PATH


def setup_logging(level: int = logging.INFO) -> Path | None:
    """Inisialisasi rotating file log dan crash hook sekali per proses."""
    global _INITIALIZED, _CRASH_FH, _LOG_PATH
    if _INITIALIZED:
        return _LOG_PATH
    _INITIALIZED = True

    try:
        folder = log_dir()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "latoel_nexus.log"
        crash_path = folder / "crash.log"
        _LOG_PATH = path

        root = logging.getLogger()
        root.setLevel(level)

        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s (%(threadName)s): %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        fh = RotatingFileHandler(
            path,
            maxBytes=2 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
            delay=True,
        )
        fh.setFormatter(fmt)
        root.addHandler(fh)

        log = logging.getLogger("latoel_nexus")

        def _sys_hook(exc_type, exc_value, exc_tb):
            if issubclass(exc_type, KeyboardInterrupt):
                sys.__excepthook__(exc_type, exc_value, exc_tb)
                return
            log.critical("Unhandled exception", exc_info=(exc_type, exc_value, exc_tb))
            try:
                sys.__excepthook__(exc_type, exc_value, exc_tb)
            except Exception:
                pass

        def _thread_hook(args: threading.ExceptHookArgs):
            if args.exc_type and issubclass(args.exc_type, SystemExit):
                return
            tname = args.thread.name if args.thread else "unknown"
            log.critical(
                "Unhandled exception in thread '%s'",
                tname,
                exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
            )

        sys.excepthook = _sys_hook
        threading.excepthook = _thread_hook

        try:
            _CRASH_FH = open(crash_path, "a", encoding="utf-8")
            faulthandler.enable(file=_CRASH_FH, all_threads=True)
        except Exception:
            pass

        log.info("Logging aktif di %s", path)
        return path
    except Exception:
        return None
