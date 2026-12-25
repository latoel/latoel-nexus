"""
core/vision_watch.py
Hybrid Camera Watcher untuk AMI — MARK LVIII (Windows 11 / Gemini 4 Live)
- Deteksi gerakan & kehadiran wajah secara lokal (hemat CPU & 0 kuota saat kosong)
- Auto-Wake saat user duduk di meja & Auto-Sleep saat meja ditinggalkan
- Deteksi gestur tangan lokal (Open Palm = Interrupt/Stop, Thumbs Up = Confirm)
- Smart Keyframe Streaming (max 1 FPS) ke Gemini Live API saat ada aktivitas
- Auto-Yield kamera saat tool `screen_process(angle='camera')` dipanggil
"""

from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

import cv2
import numpy as np

try:
    import mediapipe as mp  # Opsional: untuk deteksi gestur tangan (Open Palm & Thumbs Up)
    _HAS_MEDIAPIPE = True
except Exception:
    mp = None
    _HAS_MEDIAPIPE = False


@dataclass
class VisionWatchConfig:
    camera_index: int = 0
    capture_fps: float = 10.0          # FPS analisis lokal (ringan di i5-1235U)
    stream_active_fps: float = 1.0     # FPS kirim ke Gemini saat ada gerakan
    stream_idle_fps: float = 0.2       # FPS heartbeat saat user hadir tapi diam (1 frame / 5 dtk)
    jpeg_width: int = 640              # Lebar frame kirim ke Gemini (hemat bandwidth)
    jpeg_quality: int = 72
    motion_threshold: float = 1.8      # Ambang sensitivitas gerakan (% piksel berubah)
    delta_threshold: float = 3.0       # Selisih rata-rata thumbnail (0-255) agar frame dianggap berubah
    heartbeat_sec: float = 30.0        # Frame wajib dikirim walau gambar diam (jaga sesi tetap hidup)
    absence_sleep_sec: float = 120.0   # Auto-sleep jika tidak ada wajah/gerakan selama 2 menit
    greeting_absence_sec: float = 30.0 # Minimal jeda kosong sebelum sapaan kehadiran baru
    greeting_cooldown_sec: float = 180.0
    gesture_hold_frames: int = 4       # ~0.4 detik tahan gestur agar tidak false-trigger
    gesture_cooldown_sec: float = 2.5


class VisionWatcher:
    def __init__(
        self,
        on_presence_enter: Optional[Callable[[], None]] = None,
        on_presence_leave: Optional[Callable[[], None]] = None,
        on_stop_gesture: Optional[Callable[[], None]] = None,
        on_confirm_gesture: Optional[Callable[[], None]] = None,
        logger: Optional[Callable[[str], None]] = None,
        config: Optional[VisionWatchConfig] = None,
    ) -> None:
        self.cfg = config or VisionWatchConfig()
        self.on_presence_enter = on_presence_enter
        self.on_presence_leave = on_presence_leave
        self.on_stop_gesture = on_stop_gesture
        self.on_confirm_gesture = on_confirm_gesture
        self._log = logger or (lambda msg: print(f"[VisionWatch] {msg}"))

        self._enabled = False
        self._suspended = False        # True sementara saat `screen_process(camera)` memakai webcam
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._state_lock = threading.Lock()

        # Queue frame JPEG untuk dikirim oleh loop asyncio di main.py
        self._frame_queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=2)
        self._loop: Optional[asyncio.AbstractEventLoop] = None

        # Pelacakan status kehadiran & waktu
        self._person_present = False
        self._last_seen_ts = 0.0
        self._last_absence_start = time.monotonic()
        self._last_greeting_ts = 0.0
        self._last_sent_ts = 0.0
        self._last_sent_thumb: Optional[np.ndarray] = None

        # Pelacakan gestur lokal
        self._palm_streak = 0
        self._thumb_streak = 0
        self._last_gesture_ts = 0.0

        # Haar Cascade bawaan OpenCV untuk deteksi wajah super ringan
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._face_cascade = cv2.CascadeClassifier(cascade_path)

        # MediaPipe Hands (jika terinstal)
        self._hands = None
        if _HAS_MEDIAPIPE:
            try:
                self._hands = mp.solutions.hands.Hands(
                    static_image_mode=False,
                    max_num_hands=1,
                    model_complexity=0,
                    min_detection_confidence=0.65,
                    min_tracking_confidence=0.60,
                )
            except Exception as e:
                self._log(f"MediaPipe Hands nonaktif ({e}), lanjut mode OpenCV.")
                self._hands = None

    @property
    def enabled(self) -> bool:
        with self._state_lock:
            return self._enabled

    @property
    def person_present(self) -> bool:
        with self._state_lock:
            return self._person_present

    def start(self, loop: Optional[asyncio.AbstractEventLoop] = None) -> bool:
        with self._state_lock:
            if self._enabled:
                return True
            if loop is not None:
                self._loop = loop
            self._enabled = True
            self._suspended = False
            self._stop_event.clear()

        self._thread = threading.Thread(
            target=self._capture_loop,
            daemon=True,
            name="ami-vision-watch",
        )
        self._thread.start()
        mode_info = "OpenCV + MediaPipe Gestures" if self._hands else "OpenCV Motion & Face"
        self._log(f"Aktif ({mode_info}).")
        return True

    def stop(self) -> None:
        with self._state_lock:
            if not self._enabled:
                return
            self._enabled = False
            self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        self._drain_queue()
        self._log("Dimatikan.")

    def suspend(self) -> None:
        """Lepas kamera sementara saat tool screen_process(angle='camera') berjalan."""
        with self._state_lock:
            self._suspended = True
        time.sleep(0.25)  # Beri waktu OS melepas handle DirectShow/MSMF

    def resume(self) -> None:
        """Ambil alih kembali pemantauan kamera setelah tool screen_process selesai."""
        with self._state_lock:
            self._suspended = False

    def _drain_queue(self) -> None:
        while not self._frame_queue.empty():
            try:
                self._frame_queue.get_nowait()
            except Exception:
                break

    def _enqueue_frame(self, jpeg_bytes: bytes) -> None:
        loop = self._loop
        if loop is None or loop.is_closed():
            return

        def _put() -> None:
            if self._frame_queue.full():
                try:
                    self._frame_queue.get_nowait()
                except Exception:
                    pass
            try:
                self._frame_queue.put_nowait(jpeg_bytes)
            except Exception:
                pass

        try:
            loop.call_soon_threadsafe(_put)
        except Exception:
            pass

    def _open_camera(self) -> Optional[cv2.VideoCapture]:
        # CAP_DSHOW jauh lebih cepat & stabil di Windows 11 daripada backend default
        cap = cv2.VideoCapture(self.cfg.camera_index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(self.cfg.camera_index)
        if not cap.isOpened():
            return None
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
        cap.set(cv2.CAP_PROP_FPS, 15)
        return cap

    def _detect_gesture(self, rgb_small: np.ndarray) -> Optional[str]:
        if self._hands is None:
            return None
        res = self._hands.process(rgb_small)
        if not res.multi_hand_landmarks:
            return None

        lm = res.multi_hand_landmarks[0].landmark
        # Indeks landmark MediaPipe:
        # Thumb: 4 (tip), 3 (ip), 2 (mcp)
        # Index: 8 (tip), 6 (pip) | Middle: 12, 10 | Ring: 16, 14 | Pinky: 20, 18
        fingers_up = [
            lm[8].y < lm[6].y,
            lm[12].y < lm[10].y,
            lm[16].y < lm[14].y,
            lm[20].y < lm[18].y,
        ]
        fingers_curled = [
            lm[8].y > lm[6].y,
            lm[12].y > lm[10].y,
            lm[16].y > lm[14].y,
            lm[20].y > lm[18].y,
        ]

        # 1. Telapak tangan terbuka menghadap kamera -> STOP / INTERRUPT
        if all(fingers_up) and abs(lm[8].x - lm[20].x) > 0.12:
            return "OPEN_PALM"

        # 2. Jempol ke atas (4 jari lain menekuk) -> CONFIRM
        if all(fingers_curled) and lm[4].y < lm[3].y < lm[2].y and lm[4].y < lm[6].y:
            return "THUMBS_UP"

        return None

    def _capture_loop(self) -> None:
        cap: Optional[cv2.VideoCapture] = None
        prev_gray: Optional[np.ndarray] = None
        interval = 1.0 / max(1.0, self.cfg.capture_fps)
        frame_counter = 0

        try:
            while not self._stop_event.is_set():
                t0 = time.monotonic()

                with self._state_lock:
                    active = self._enabled and not self._suspended

                if not active:
                    if cap is not None:
                        cap.release()
                        cap = None
                        prev_gray = None
                    self._last_sent_thumb = None
                    time.sleep(0.2)
                    continue

                if cap is None:
                    cap = self._open_camera()
                    if cap is None:
                        self._log("Kamera tidak dapat dibuka — mencoba lagi dalam 3 detik.")
                        time.sleep(3.0)
                        continue

                ok, frame = cap.read()
                if not ok or frame is None:
                    cap.release()
                    cap = None
                    time.sleep(0.5)
                    continue

                frame_counter += 1
                now = time.monotonic()

                # 1. Analisis gerakan ringan (160x90 grayscale)
                small_gray = cv2.resize(frame, (160, 90))
                small_gray = cv2.cvtColor(small_gray, cv2.COLOR_BGR2GRAY)
                small_gray = cv2.GaussianBlur(small_gray, (9, 9), 0)

                motion_pct = 0.0
                if prev_gray is not None:
                    diff = cv2.absdiff(prev_gray, small_gray)
                    _, thresh = cv2.threshold(diff, 22, 255, cv2.THRESH_BINARY)
                    motion_pct = (float(np.count_nonzero(thresh)) / thresh.size) * 100.0
                prev_gray = small_gray

                has_motion = motion_pct >= self.cfg.motion_threshold

                # 2. Deteksi wajah tiap 3 frame (~3x/detik) untuk hemat CPU
                has_face = False
                if frame_counter % 3 == 0:
                    faces = self._face_cascade.detectMultiScale(
                        small_gray,
                        scaleFactor=1.2,
                        minNeighbors=4,
                        minSize=(24, 24),
                    )
                    has_face = len(faces) > 0

                # 3. Update status kehadiran (Auto-Wake & Auto-Sleep)
                if has_face or has_motion:
                    self._last_seen_ts = now
                    if not self._person_present:
                        absence_dur = now - self._last_absence_start
                        self._person_present = True
                        if (
                            absence_dur >= self.cfg.greeting_absence_sec
                            and (now - self._last_greeting_ts) >= self.cfg.greeting_cooldown_sec
                        ):
                            self._last_greeting_ts = now
                            if self.on_presence_enter:
                                try:
                                    self.on_presence_enter()
                                except Exception:
                                    pass
                else:
                    if self._person_present and (now - self._last_seen_ts) >= self.cfg.absence_sleep_sec:
                        self._person_present = False
                        self._last_absence_start = now
                        if self.on_presence_leave:
                            try:
                                self.on_presence_leave()
                            except Exception:
                                pass

                # 4. Deteksi gestur tangan (jika MediaPipe aktif & ada aktivitas)
                if self._hands is not None and (has_motion or self._person_present):
                    rgb_med = cv2.cvtColor(cv2.resize(frame, (320, 180)), cv2.COLOR_BGR2RGB)
                    gest = self._detect_gesture(rgb_med)
                    if gest == "OPEN_PALM":
                        self._palm_streak += 1
                        self._thumb_streak = 0
                    elif gest == "THUMBS_UP":
                        self._thumb_streak += 1
                        self._palm_streak = 0
                    else:
                        self._palm_streak = 0
                        self._thumb_streak = 0

                    if (now - self._last_gesture_ts) >= self.cfg.gesture_cooldown_sec:
                        if self._palm_streak >= self.cfg.gesture_hold_frames:
                            self._palm_streak = 0
                            self._last_gesture_ts = now
                            if self.on_stop_gesture:
                                try:
                                    self.on_stop_gesture()
                                except Exception:
                                    pass
                        elif self._thumb_streak >= self.cfg.gesture_hold_frames:
                            self._thumb_streak = 0
                            self._last_gesture_ts = now
                            if self.on_confirm_gesture:
                                try:
                                    self.on_confirm_gesture()
                                except Exception:
                                    pass

                # 5. Kirim frame ke Gemini Live hanya saat user hadir, dan hanya
                #    bila gambarnya berubah bermakna — plus satu heartbeat wajib
                #    tiap `heartbeat_sec` supaya diam yang panjang tidak diputus.
                if self._person_present:
                    min_gap = (
                        1.0 / self.cfg.stream_active_fps
                        if has_motion
                        else 1.0 / self.cfg.stream_idle_fps
                    )
                    changed = False
                    thumb = cv2.resize(small_gray, (32, 18))
                    if self._last_sent_thumb is None:
                        changed = True
                    else:
                        delta = float(np.mean(cv2.absdiff(thumb, self._last_sent_thumb)))
                        changed = delta >= self.cfg.delta_threshold
                    heartbeat = (now - self._last_sent_ts) >= self.cfg.heartbeat_sec
                    if (changed or heartbeat) and (now - self._last_sent_ts) >= min_gap:
                        h, w = frame.shape[:2]
                        target_w = self.cfg.jpeg_width
                        target_h = int(h * (target_w / max(w, 1)))
                        resized = cv2.resize(frame, (target_w, target_h))
                        ok_jpg, buf = cv2.imencode(
                            ".jpg",
                            resized,
                            [int(cv2.IMWRITE_JPEG_QUALITY), self.cfg.jpeg_quality],
                        )
                        if ok_jpg:
                            self._last_sent_ts = now
                            self._last_sent_thumb = thumb
                            self._enqueue_frame(buf.tobytes())

                elapsed = time.monotonic() - t0
                if elapsed < interval:
                    time.sleep(interval - elapsed)
        finally:
            if cap is not None:
                cap.release()

    async def stream_loop(self, get_session: Callable[[], object]) -> None:
        """Coroutine yang berjalan di TaskGroup main.py untuk mengirim frame ke Gemini Live."""
        from google.genai import types

        while True:
            jpeg_bytes = await self._frame_queue.get()
            session = get_session()
            if session is None or not self.enabled:
                continue
            try:
                await session.send_realtime_input(
                    video=types.Blob(
                        data=jpeg_bytes,
                        mime_type="image/jpeg",
                    )
                )
            except Exception as e:
                self._log(f"Gagal kirim frame video: {e}")
                await asyncio.sleep(1.0)