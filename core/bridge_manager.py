"""core/bridge_manager.py — the whatsapp-bridge background process, owned.

The Go bridge (whatsapp-mcp/whatsapp-bridge) serves the REST API and the
SQLite store that plugins/whatsapp.py reads. This module starts it as a
hidden child process (CREATE_NO_WINDOW on Windows — no console flashes),
drains its output on a worker thread into a ring buffer plus a capped log
file, and reports status changes through subscriptions.

Threading: NOTHING here touches Qt. The GUI subscribes from the Qt thread
and re-emits through MainWindow's pyqtSignals; plugins call start/stop from
their worker threads. Every public method is safe from any thread and never
raises — failures come back as (False, message) and an ERROR status.

Preferences live in config/api_keys.json through memory/config_manager,
namespace "whatsapp": bridge_dir, bridge_autostart, bridge_auto_restart,
bridge_log_filter, bridge_log_patterns.
"""
from __future__ import annotations

import atexit
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

try:
    from core.paths import app_dir, config_dir
    BASE_DIR = app_dir()
    _LOG_FILE = config_dir() / "whatsapp_bridge.log"
except Exception:
    BASE_DIR = Path(__file__).resolve().parent.parent
    _LOG_FILE = BASE_DIR / "config" / "whatsapp_bridge.log"
_LOG_FILE_MAX = 512_000          # truncate the raw log past ~0.5 MB

STATUS_RUNNING = "BERJALAN"
STATUS_STOPPED = "BERHENTI"
STATUS_ERROR = "ERROR"
STATUS_QR = "PERLU SCAN QR"

# Log lines that mean the WhatsApp session is gone / out of sync and a fresh
# QR scan is needed. Checked lowercase; kept specific so a JID or timestamp
# containing e.g. "401" never triggers a false alarm.
_QR_HINTS = (
    "qr channel", "qr code", "scan the qr", "scan this qr", "scan qr",
    "logged out", "logout", "client outdated", "stream replaced",
    "failed to authenticate", "not logged in", "session expired",
    "got 401", "status 401", "401 unauthorized", "unauthorized",
    "connect failure", "disconnected", "login event: timeout",
)
# Lines that mean the session is healthy again — the QR status clears only on
# these. "disconnected" must NOT match, so no bare "connected" here.
_QR_OK = (
    "logged in", "successfully authenticated", "login event: success",
    "connected to", "successfully connected", "connection established",
)

# The Go bridge prints its QR with qrterminal half-blocks: one text line carries
# two module rows (█ both dark, ▀ top dark, ▄ bottom dark, space both light).
_QR_BLOCKS = "▀▄█"
_QR_ART_CHARS = frozenset(_QR_BLOCKS + " ")

# Noise the bridge prints for every status broadcast / chat rename — dropped
# from the live stream when filtering is on (the raw file log keeps them).
DEFAULT_NOISE = ("status@broadcast", "using existing chat name")

# Lines worth putting in the assistant's activity log even mid-conversation.
_IMPORTANT = ("error", "panic", "fatal", "failed", "connected", "listening",
              "starting", "started", "qr code", "scan", "logged in",
              "client outdated", "disconnect", "address already in use")

_IS_WIN = sys.platform == "win32"
_HIDE: dict = {"creationflags": subprocess.CREATE_NO_WINDOW} if _IS_WIN else {}

# The Go client colours its log lines; the HUD log is not a terminal.
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _parse_qr_art(lines: list[str]) -> list[list[int]] | None:
    """Turn qrterminal half-block lines into a square 0/1 module matrix.

    Returns None when the art is too small / not square to be a QR. Polarity
    is auto-fixed: after trimming the quiet zone the top-left module sits on
    a finder pattern's dark ring, so a light corner means inverted output.
    """
    rows: list[list[int]] = []
    width = max((len(l) for l in lines), default=0)
    if width < 21 or len(lines) < 10:
        return None
    for ln in lines:
        top: list[int] = []
        bot: list[int] = []
        for ch in ln.ljust(width):
            if ch == "█":
                top.append(1); bot.append(1)
            elif ch == "▀":
                top.append(1); bot.append(0)
            elif ch == "▄":
                top.append(0); bot.append(1)
            else:
                top.append(0); bot.append(0)
        rows.append(top)
        rows.append(bot)
    # Crop to the dark bounding box (drops the quiet zone and padding rows).
    ys = [y for y, r in enumerate(rows) if any(r)]
    xs = [x for x in range(width) if any(r[x] for r in rows)]
    if not ys or not xs:
        return None
    y0, y1, x0, x1 = ys[0], ys[-1], xs[0], xs[-1]
    m = [r[x0:x1 + 1] for r in rows[y0:y1 + 1]]
    n = len(m)
    if n < 21 or n > 177 or abs(n - len(m[0])) > 2:
        return None
    if m[0][0] == 0:                      # inverted terminal colours
        m = [[1 - v for v in r] for r in m]
    return m


def _cfg() -> dict:
    try:
        from memory.config_manager import get_plugin_config
        return get_plugin_config("whatsapp")
    except Exception:
        return {}


class WhatsAppBridgeManager:
    """One hidden whatsapp-bridge child process, with start/stop/restart."""

    def __init__(self):
        self._lock = threading.RLock()
        self._proc: subprocess.Popen | None = None
        self._reader: threading.Thread | None = None
        self._status = STATUS_STOPPED
        self._detail = ""
        self._started_at = 0.0
        self._stopping = False
        self._dir: Path | None = None
        self._cmd: list[str] = []
        self._raw: deque[str] = deque(maxlen=500)
        self._subs: list[tuple] = []
        self._atexit_done = False
        self._filter_on = True
        self._noise = DEFAULT_NOISE
        # QR / session state — guarded by _lock like everything else.
        self._qr_needed = False
        self._qr_matrix: list[list[int]] | None = None
        self._qr_art = ""
        self._qr_art_buf: list[str] = []
        self._qr_flush_timer: threading.Timer | None = None
        self._qr_at = 0.0
        self._auto_attempts = 0
        self.reload_config()

    # ── configuration ────────────────────────────────────────────────────────
    def reload_config(self) -> None:
        cfg = _cfg()
        self._filter_on = bool(cfg.get("bridge_log_filter", True))
        extra = str(cfg.get("bridge_log_patterns") or "")
        self._noise = DEFAULT_NOISE + tuple(
            p.strip().lower() for p in extra.split(",") if p.strip())

    def autostart_enabled(self) -> bool:
        return bool(_cfg().get("bridge_autostart", False))

    def auto_restart_enabled(self) -> bool:
        return bool(_cfg().get("bridge_auto_restart", True))

    # ── locating the bridge ──────────────────────────────────────────────────
    @staticmethod
    def _exe_in(d: Path) -> Path | None:
        names = ("whatsapp-bridge.exe", "main.exe") if _IS_WIN else ("whatsapp-bridge",)
        for name in names:
            p = d / name
            try:
                if p.is_file() and (_IS_WIN or os.access(p, os.X_OK)):
                    return p
            except OSError:
                continue
        return None

    def resolve_dir(self) -> Path | None:
        """The bridge folder: explicit config/env first, then the usual
        checkout locations (same candidates plugins/whatsapp.py probes for
        messages.db). A candidate counts only if it can actually be run."""
        cfg = _cfg()
        candidates: list[Path] = []
        explicit = str(cfg.get("bridge_dir")
                       or os.environ.get("WHATSAPP_BRIDGE_DIR") or "").strip()
        if explicit:
            candidates.append(Path(explicit).expanduser())
        db = str(cfg.get("db_path") or "").strip()
        if db:
            p = Path(db).expanduser()
            candidates.append(p.parent.parent if p.name.lower() == "messages.db"
                              else p.parent)
        candidates += [
            BASE_DIR / "whatsapp-bridge",
            BASE_DIR.parent / "whatsapp-mcp" / "whatsapp-bridge",
            Path.home() / "whatsapp-mcp" / "whatsapp-bridge",
        ]
        for c in candidates:
            try:
                if c.is_dir() and (self._exe_in(c) or (c / "main.go").is_file()):
                    return c
            except OSError:
                continue
        return None

    def _command(self, d: Path) -> list[str] | None:
        exe = self._exe_in(d)
        if exe:
            return [str(exe)]
        go = shutil.which("go")
        if go and (d / "main.go").is_file():
            return [go, "run", "."]
        return None

    # ── subscriptions (GUI signals, activity log) ────────────────────────────
    def subscribe(self, on_line=None, on_status=None):
        """on_line(line, important), on_status(status, detail). Called from
        worker threads. Returns an unsubscribe callable."""
        sub = (on_line, on_status)
        with self._lock:
            self._subs.append(sub)

        def _unsub():
            with self._lock:
                if sub in self._subs:
                    self._subs.remove(sub)
        return _unsub

    def _emit_line(self, line: str, important: bool) -> None:
        with self._lock:
            subs = list(self._subs)
        for on_line, _ in subs:
            if on_line is None:
                continue
            try:
                on_line(line, important)
            except Exception:
                pass

    def _set_status(self, status: str, detail: str = "") -> None:
        with self._lock:
            self._status, self._detail = status, detail
            subs = list(self._subs)
        for _, on_status in subs:
            if on_status is None:
                continue
            try:
                on_status(status, detail)
            except Exception:
                pass

    @staticmethod
    def _is_important(line: str) -> bool:
        low = line.lower()
        return any(k in low for k in _IMPORTANT)

    def _noisy(self, line: str) -> bool:
        low = line.lower()
        return any(n in low for n in self._noise)

    # ── QR / session state ───────────────────────────────────────────────────
    def _mark_qr_needed(self, reason: str) -> None:
        """Session gone / out of sync / fresh QR printed. Holds auto-restart
        until the user scans (or the session recovers by itself)."""
        with self._lock:
            if self._qr_needed:
                return
            self._qr_needed = True
        self._set_status(
            STATUS_QR,
            f"Sesi WhatsApp terputus / perlu scan QR ulang ({reason}). "
            "Buka ATUR → TAMPILKAN JENDELA / QR BRIDGE untuk memindai.")
        self._emit_line(
            "[bridge] PERLU SCAN QR — auto-restart ditahan sampai scan selesai "
            "atau sesi tersambung kembali.", True)

    def _clear_qr(self, reason: str) -> None:
        with self._lock:
            if not self._qr_needed:
                return
            self._qr_needed = False
            self._auto_attempts = 0
            alive = self._alive()
        if alive:
            self._set_status(STATUS_RUNNING, f"Sesi WhatsApp pulih — {reason}")
            self._emit_line(f"[bridge] sesi pulih, tidak perlu scan QR: {reason}", True)

    def _scan_session_line(self, line: str) -> None:
        low = line.lower()
        if any(k in low for k in _QR_OK):
            self._clear_qr(line[:120])
        elif ("tls handshake timeout" in low
              or "failed to dial whatsapp web websocket" in low
              or "no such host" in low):
            cur = self._status
            self._set_status(
                cur,
                "Koneksi ke server WhatsApp Web lambat / timeout. "
                "Cek internet, matikan VPN/proxy, atau izinkan whatsapp-bridge.exe di firewall."
            )
            self._emit_line(
                "[bridge] koneksi ke WhatsApp Web timeout — periksa jaringan, VPN, DNS, atau firewall.",
                True,
            )
        elif any(k in low for k in _QR_HINTS):
            self._mark_qr_needed(line[:160])

    @staticmethod
    def _qr_art_line(line: str) -> bool:
        s = line.strip()
        return (bool(s) and any(c in s for c in _QR_BLOCKS)
                and all(c in _QR_ART_CHARS for c in s))

    def _schedule_qr_flush(self) -> None:
        """Flush buffered QR lines shortly after the bridge stops printing them
        so the QR appears immediately instead of blocking on the next log line."""
        with self._lock:
            t = self._qr_flush_timer
            if t is not None:
                try:
                    t.cancel()
                except Exception:
                    pass
            timer = threading.Timer(0.35, self._flush_qr_art)
            timer.daemon = True
            self._qr_flush_timer = timer
            timer.start()

    def _take_qr_art(self, line: str) -> bool:
        """True when the line belongs to the QR picture and was buffered
        instead of logged: a half-block row, or an all-space row inside a
        run already started (quiet zone / white module rows — dropping
        those would punch holes in the matrix)."""
        matched = False
        with self._lock:
            if self._qr_art_line(line):
                self._qr_art_buf.append(line)
                matched = True
            elif self._qr_art_buf and not line.strip():
                self._qr_art_buf.append(line)
                matched = True
        if matched:
            self._schedule_qr_flush()
        return matched

    def _flush_qr_art(self) -> None:
        """A run of half-block lines ended — keep the art, parse the matrix,
        and raise the QR status so the user knows a scan is waiting."""
        with self._lock:
            t = self._qr_flush_timer
            self._qr_flush_timer = None
            if t is not None and t is not threading.current_thread():
                try:
                    t.cancel()
                except Exception:
                    pass
            buf = self._qr_art_buf
            self._qr_art_buf = []
        if not buf:
            return
        matrix = _parse_qr_art(buf)
        with self._lock:
            self._qr_art = "\n".join(buf)
            if matrix is not None:
                self._qr_matrix = matrix
            self._qr_at = time.time()
        self._mark_qr_needed("QR code baru dicetak bridge")
        if matrix is not None:
            self._emit_line(
                "[bridge] QR code baru diterima — buka ATUR → TAMPILKAN "
                "JENDELA / QR BRIDGE, pindai, lalu sembunyikan kembali.", True)
        else:
            self._emit_line(
                "[bridge] QR code diterima (format tidak dikenali) — "
                "jendela QR menampilkan teks aslinya.", True)

    def qr_snapshot(self) -> dict:
        """Everything the QR window needs, safe from any thread:
        needed, matrix (0/1 rows or None), art (raw half-block text),
        age (seconds since the QR was printed, or None), status, detail."""
        with self._lock:
            return {
                "needed": self._qr_needed,
                "matrix": [r[:] for r in self._qr_matrix] if self._qr_matrix else None,
                "art": self._qr_art,
                "age": (time.time() - self._qr_at) if self._qr_at else None,
                "status": self._status,
                "detail": self._detail,
            }

    # ── lifecycle ────────────────────────────────────────────────────────────
    def _alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self, _auto: bool = False) -> tuple[bool, str]:
        with self._lock:
            if self._alive():
                return True, f"Bridge sudah berjalan (PID {self._proc.pid})."
            self.reload_config()
            d = self.resolve_dir()
            if d is None:
                msg = ("Folder whatsapp-bridge tidak ditemukan — isi 'Folder "
                       "whatsapp-bridge' di ATUR → PENGATURAN PLUGIN → WhatsApp.")
                self._set_status(STATUS_ERROR, msg)
                return False, msg
            cmd = self._command(d)
            if cmd is None:
                msg = (f"Tidak ada whatsapp-bridge.exe maupun Go toolchain "
                       f"untuk menjalankan {d}.")
                self._set_status(STATUS_ERROR, msg)
                return False, msg
            flags = 0
            if _IS_WIN:
                flags = (subprocess.CREATE_NO_WINDOW
                         | subprocess.CREATE_NEW_PROCESS_GROUP)
            try:
                self._stopping = False
                self._proc = subprocess.Popen(
                    cmd, cwd=str(d),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    creationflags=flags,
                    text=True, encoding="utf-8", errors="replace", bufsize=1,
                )
            except Exception as e:
                self._proc = None
                msg = f"Gagal menjalankan bridge: {e}"
                self._set_status(STATUS_ERROR, msg)
                return False, msg
            self._started_at = time.monotonic()
            self._dir, self._cmd = d, cmd
            # A fresh process means a fresh session attempt: drop the old QR
            # and, on a manual start, give auto-restart its full budget again.
            self._qr_needed = False
            self._qr_matrix = None
            self._qr_art = ""
            if self._qr_flush_timer is not None:
                try:
                    self._qr_flush_timer.cancel()
                except Exception:
                    pass
                self._qr_flush_timer = None
            self._qr_art_buf = []
            self._qr_at = 0.0
            if not _auto:
                self._auto_attempts = 0
            self._reader = threading.Thread(
                target=self._pump, args=(self._proc,),
                daemon=True, name="wa-bridge-log")
            self._reader.start()
            if not self._atexit_done:
                atexit.register(self._quiet_stop)
                self._atexit_done = True
            msg = f"Bridge berjalan (PID {self._proc.pid}) di {d}"
            self._set_status(STATUS_RUNNING, msg)
            self._emit_line(f"[bridge] dijalankan: {' '.join(cmd)} (cwd={d})", True)
            return True, msg

    def _kill_tree(self, pid: int, proc: subprocess.Popen) -> bool:
        """Windows: taskkill /T takes the whole tree (a `go run` parent leaves
        a child exe behind otherwise). Verified — a refused kill falls through
        to terminate/kill, never reported as success blind."""
        if _IS_WIN:
            try:
                r = subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    capture_output=True, text=True, timeout=10, **_HIDE)
                if r.returncode == 0 or proc.poll() is not None:
                    return True
                out = (r.stdout or r.stderr or "").strip()
                self._emit_line(f"[bridge] taskkill menolak: {out}", True)
            except Exception as e:
                self._emit_line(f"[bridge] taskkill gagal: {e}", True)
        try:
            proc.terminate()
            proc.wait(timeout=5)
            return True
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=5)
                return True
            except Exception:
                return False

    def stop(self) -> tuple[bool, str]:
        with self._lock:
            proc = self._proc
            if proc is None or proc.poll() is not None:
                self._proc = None
                if self._status != STATUS_ERROR:
                    self._set_status(STATUS_STOPPED, "Bridge tidak berjalan.")
                return True, "Bridge sudah berhenti."
            self._stopping = True
            pid = proc.pid
        ok = self._kill_tree(pid, proc)
        try:
            proc.wait(timeout=8)
        except Exception:
            pass
        with self._lock:
            if self._proc is proc:
                self._proc = None
            if ok:
                self._set_status(STATUS_STOPPED, "Bridge dihentikan.")
            else:
                self._set_status(STATUS_ERROR,
                                 "Bridge tidak bisa dihentikan — periksa Task Manager.")
        return ok, ("Bridge dihentikan." if ok else
                    "Bridge mungkin masih berjalan — periksa Task Manager.")

    def restart(self) -> tuple[bool, str]:
        self.stop()
        time.sleep(0.8)     # let the REST port and the SQLite store settle
        return self.start()

    def reset_qr(self) -> tuple[bool, str]:
        """Stop bridge, back up the linked WhatsApp session DB, then start fresh for a new QR."""
        self.stop()
        time.sleep(0.8)     # ensure SQLite releases whatsapp.db lock
        with self._lock:
            d = self._dir or (BASE_DIR / "whatsapp-bridge")
        store_dir = d / "store"
        wa_db = store_dir / "whatsapp.db"
        stamp = time.strftime("%Y%m%d_%H%M%S")
        backup_note = ""
        try:
            for suffix in ("", "-wal", "-shm"):
                src = Path(f"{wa_db}{suffix}")
                if src.exists():
                    dst = store_dir / f"whatsapp.db.bak_{stamp}{suffix}"
                    shutil.move(str(src), str(dst))
                    if suffix == "":
                        backup_note = f" (sesi lama dibackup ke {dst.name})"
        except Exception as e:
            return False, f"Gagal mereset sesi whatsapp.db: {e}"
        with self._lock:
            for attr, val in (("_qr_matrix", None), ("_qr_art", ""), ("_qr_at", 0.0),
                              ("_qr_lines", [])):
                if hasattr(self, attr):
                    try:
                        setattr(self, attr, val if not isinstance(val, list) else [])
                    except Exception:
                        pass
            self._set_status(STATUS_QR, f"Meminta kode QR baru…{backup_note}")
        return self.start()

    def _quiet_stop(self) -> None:
        """atexit hook — never raises, never blocks the exit for long."""
        try:
            if self._alive():
                self.stop()
        except Exception:
            pass

    # ── output pump (worker thread) ──────────────────────────────────────────
    def _pump(self, proc: subprocess.Popen) -> None:
        fh = None
        try:
            _LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
            if _LOG_FILE.exists() and _LOG_FILE.stat().st_size > _LOG_FILE_MAX:
                _LOG_FILE.write_text("", encoding="utf-8")
            fh = open(_LOG_FILE, "a", encoding="utf-8")
        except Exception:
            fh = None
        try:
            for line in proc.stdout:
                line = _ANSI_RE.sub("", line).rstrip("\r\n")
                if self._take_qr_art(line):
                    # QR half-blocks: captured for the QR window, never dumped
                    # line-by-line into the activity log (hundreds of lines).
                    continue
                self._flush_qr_art()
                if not line.strip():
                    continue        # whitespace outside a QR run carries nothing
                self._raw.append(line)
                if fh is not None:
                    try:
                        fh.write(line + "\n")
                        fh.flush()
                    except Exception:
                        fh = None
                self._scan_session_line(line)
                if self._filter_on and self._noisy(line):
                    continue
                self._emit_line(line, self._is_important(line))
        except Exception:
            pass
        self._flush_qr_art()
        if fh is not None:
            try:
                fh.close()
            except Exception:
                pass
        code = proc.wait()
        with self._lock:
            if proc is self._proc:      # else a newer process already took over
                self._proc = None
                uptime = time.monotonic() - self._started_at
                if uptime > 120.0:      # a stable run earns a fresh budget
                    self._auto_attempts = 0
                if self._stopping:
                    self._set_status(STATUS_STOPPED, "Bridge dihentikan.")
                elif self._qr_needed:
                    # PERLU SCAN QR wins over ERROR/STOPPED: an auto-restart
                    # here would wipe the QR the user is about to scan.
                    self._set_status(
                        STATUS_QR,
                        f"Bridge keluar (kode {code}) saat menunggu scan QR — "
                        "auto-restart ditahan. Tekan NYALAKAN / RESTART BRIDGE "
                        "untuk mendapatkan QR baru.")
                    self._emit_line(
                        "[bridge] auto-restart ditahan: status PERLU SCAN QR aktif.",
                        True)
                elif code != 0 or uptime < 6.0:
                    tail = self._last_meaningful()
                    self._set_status(
                        STATUS_ERROR,
                        f"Bridge keluar (kode {code}, {uptime:.1f} dtk). {tail}")
                    self._maybe_auto_restart()
                else:
                    self._set_status(
                        STATUS_STOPPED, f"Bridge keluar sendiri (kode {code}).")
                    self._maybe_auto_restart()

    def _maybe_auto_restart(self) -> None:
        """Restart an unexpectedly dead bridge after a short backoff — never
        while PERLU SCAN QR is active, never more than 3 tries in a row, and
        never on top of a manual start/stop that happened meanwhile."""
        if self._stopping or not self.auto_restart_enabled():
            return
        with self._lock:
            if self._qr_needed or self._alive():
                return
            if self._auto_attempts >= 3:
                self._emit_line(
                    "[bridge] auto-restart berhenti setelah 3 percobaan — "
                    "nyalakan manual lewat ATUR → WHATSAPP BRIDGE.", True)
                return
            self._auto_attempts += 1
            attempt = self._auto_attempts
        delay = 4.0 * attempt

        def _work():
            time.sleep(delay)
            with self._lock:
                if self._stopping or self._alive():
                    return
                if self._qr_needed:
                    self._emit_line(
                        "[bridge] auto-restart dibatalkan: PERLU SCAN QR aktif — "
                        "tampilan/proses QR tidak boleh terganggu.", True)
                    return
            self._emit_line(
                f"[bridge] auto-restart percobaan {attempt}/3 dalam {delay:.0f} dtk…",
                True)
            ok, msg = self.start(_auto=True)
            self._emit_line(
                f"[bridge] auto-restart {attempt}/3: {'berhasil' if ok else 'gagal'} — {msg}",
                True)

        threading.Thread(target=_work, daemon=True,
                         name="wa-bridge-auto-restart").start()

    def _last_meaningful(self) -> str:
        for line in reversed(self._raw):
            if not self._noisy(line):
                return line[:160]
        return ""

    # ── views ────────────────────────────────────────────────────────────────
    def snapshot(self) -> dict:
        with self._lock:
            alive = self._alive()
            return {
                "status": self._status,
                "detail": self._detail,
                "pid": self._proc.pid if alive else None,
                "dir": str(self._dir) if self._dir else "",
                "command": " ".join(self._cmd),
                "autostart": self.autostart_enabled(),
                "auto_restart": self.auto_restart_enabled(),
                "log_filter": self._filter_on,
                "qr_needed": self._qr_needed,
                "qr_available": self._qr_matrix is not None,
            }

    def recent_log(self, limit: int = 200, filtered: bool = True) -> list[str]:
        with self._lock:
            lines = list(self._raw)
        if filtered and self._filter_on:
            lines = [l for l in lines if not self._noisy(l)]
        return lines[-max(1, int(limit)):]


_MANAGER: WhatsAppBridgeManager | None = None
_MANAGER_LOCK = threading.Lock()


def manager() -> WhatsAppBridgeManager:
    """The one shared manager — the GUI, main.py and the plugin all control
    the same child process through this."""
    global _MANAGER
    with _MANAGER_LOCK:
        if _MANAGER is None:
            _MANAGER = WhatsAppBridgeManager()
        return _MANAGER
