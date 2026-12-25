"""core/single_instance.py — one AMI at a time, with restore-from-tray.

Clicking the L.A.T.O.E.L desktop icon while AMI already sits in the system
tray must not spawn a second process/window. The first instance owns a
QLocalServer under a unique name; a later launch connects with QLocalSocket,
sends SHOW (the running instance restores its window), and exits cleanly.

Crash safety: a QLockFile mutex (stale detection by PID — a dead owner's
lock is reclaimed automatically) serialises simultaneous launches, because
on Windows QLocalServer.listen() alone cannot detect a duplicate: named
pipes allow several servers on one name. The live probe therefore runs
FIRST; a failed listen afterwards means a stale Unix socket file, which is
removed with QLocalServer.removeServer() before retrying. On Windows the
pipe itself dies with the process and can never block a fresh start.

Threading: the client probe uses only blocking waits and is safe to call
before any QApplication exists (main.py does exactly that). The server side
is a plain QObject — no widgets — created on the Qt main thread by JarvisUI;
its show_requested signal is queued onto the GUI thread like every other
MainWindow signal. release() is idempotent and registered with atexit plus
QApplication.aboutToQuit, so a full quit (tray "Keluar Sepenuhnya",
shutdown_latoel, or the OS session ending) always frees the instance name.
"""
from __future__ import annotations

import atexit

from PyQt6.QtCore import QCoreApplication, QDir, QLockFile, QObject, pyqtSignal
from PyQt6.QtNetwork import QLocalServer, QLocalSocket

# Unique, stable name for this application. Bump the suffix if the wire
# protocol ever changes so old and new builds never talk past each other.
INSTANCE_KEY = "AMI-LATOEL-assistant-instance-v1"

_LOCK_PATH = QDir.tempPath() + "/" + INSTANCE_KEY + ".lock"

_SHOW = b"SHOW\n"
_PROBE_MS = 400          # a live local instance answers well within this


def notify_running_instance(key: str = INSTANCE_KEY,
                            timeout_ms: int = _PROBE_MS) -> bool:
    """Client side: ask an already-running instance to show its window.

    Returns True only when a live instance accepted the SHOW message.
    Blocking QLocalSocket calls only — no event loop and no QApplication
    needed — so main() can call this before building anything. Never raises;
    on any doubt it returns False and the caller starts normally (the
    server-side guard in JarvisUI still catches a true duplicate).
    """
    sock = QLocalSocket()
    try:
        sock.connectToServer(key)
        if not sock.waitForConnected(timeout_ms):
            return False
        sock.write(_SHOW)
        if not sock.waitForBytesWritten(timeout_ms):
            return False
        try:
            sock.flush()
        except Exception:
            pass
        return True
    except Exception:
        return False
    finally:
        try:
            sock.disconnectFromServer()
        except Exception:
            pass


class InstanceGuard(QObject):
    """Server side: owns the instance name while this process lives.

    acquire() -> True  : this is the primary instance (or the guard had to
                         fail open — the app must never be blocked by it).
    acquire() -> False : another live instance received SHOW; the caller
                         should sys.exit(0) without creating any window.
    """

    show_requested = pyqtSignal()   # a second launch asked us to come back

    def __init__(self, parent=None):
        super().__init__(parent)
        self._server: QLocalServer | None = None
        self._lock = QLockFile(_LOCK_PATH)
        self._lock_held = False
        self._released = False

    def acquire(self) -> bool:
        # Probe FIRST: on Windows several QLocalServers can listen on the
        # same pipe name, so a successful listen proves nothing. A live
        # instance that answers has received SHOW and will restore itself.
        if notify_running_instance():
            return False
        # Mutex against the launch race: two processes started together can
        # both pass the probe before either listens. QLockFile reclaims a
        # lock whose owner PID is dead, so a crash never wedges startup.
        if not self._lock.tryLock(250):
            # A live process owns the lock — running, or still starting up
            # (its server may not be reachable yet). Ask it to show once
            # more, best effort, and leave the field to it either way.
            notify_running_instance()
            return False
        self._lock_held = True
        server = QLocalServer(self)
        if not server.listen(INSTANCE_KEY):
            # We hold the mutex and nobody answered the probe: a stale Unix
            # socket file left behind by a crash. Safe to remove and retry.
            QLocalServer.removeServer(INSTANCE_KEY)
            if not server.listen(INSTANCE_KEY):
                # Fail open: single-instance protection is a convenience,
                # never a reason the assistant refuses to start. The mutex
                # still keeps a simultaneous second launch out.
                print("[SingleInstance] messaging disabled — "
                      f"cannot listen on {INSTANCE_KEY}: {server.errorString()}")
                server.deleteLater()
                self._register_cleanup()
                return True
        server.newConnection.connect(self._on_new_connection)
        self._server = server
        self._released = False
        self._register_cleanup()
        return True

    def _register_cleanup(self) -> None:
        atexit.register(self.release)
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.release)

    def _on_new_connection(self) -> None:
        """Qt-thread slot: read each launch request; SHOW restores the window."""
        while self._server is not None and self._server.hasPendingConnections():
            conn = self._server.nextPendingConnection()
            if conn is None:
                continue
            try:
                if not conn.bytesAvailable():
                    conn.waitForReadyRead(200)
                data = bytes(conn.readAll())
                if b"SHOW" in data:
                    self.show_requested.emit()
            except Exception:
                pass
            finally:
                try:
                    conn.disconnectFromServer()
                except Exception:
                    pass
                conn.deleteLater()

    def release(self) -> None:
        """Free the instance name on a full quit. Idempotent, never raises.

        Called from aboutToQuit (Qt thread) and from atexit — which the
        shutdown_latoel path runs on the asyncio worker thread just before
        os._exit(). close() there may print a benign socket-notifier thread
        warning; the handle still closes, and os._exit() would free it anyway.
        """
        if self._released:
            return
        self._released = True
        server, self._server = self._server, None
        if server is not None:
            try:
                server.close()
            except Exception:
                pass
            try:
                QLocalServer.removeServer(INSTANCE_KEY)
            except Exception:
                pass
            try:
                server.deleteLater()
            except Exception:
                pass
        if self._lock_held:
            self._lock_held = False
            try:
                self._lock.unlock()
            except Exception:
                pass