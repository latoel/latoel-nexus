"""
core/sentence_tts.py — Sentence-level streaming TTS player (gaya Pipecat).

Pecah teks respons per kalimat (`.`, `!`, `?`) lalu sintesis dan putar
kalimat pertama segera, tanpa menunggu seluruh respons selesai. Setiap
kalimat diputar dalam urutan, di thread latar belakang, sehingga loop utama
dan tugas/tugas berat plugin tetap non-blocking.

Barge-in aware:
  * `stop()` menghentikan pemutaran kalimat ini seketika (sounddevice.stop)
    dan membuang sisa antrian kalimat.
  * Pemanggil bisa meminta status `is_playing()` dan `is_stopped()` untuk
    mengalihkan state speaking → listening di sisi UI.

Engine TTS yang dipakai bawaan adalah TTSPlayer dari core/tts.py
(EdgeTTS default, dapat diganti lewat config). Semua sintesis berjalan di
thread sendiri; audio tidak pernah menyibukkan Qt main thread.
"""

from __future__ import annotations

import threading
from typing import Callable, Optional

from core import tts as _tts_mod

# Jumlah maksimum kalimat yang ditahan dalam antrian sebelum ditolak.
_MAX_QUEUE = 64


class SentenceTTSPlayer:
    """
    Streaming TTS per kalimat.

    Parameter
    ----------
    config : dict
        Konfigurasi TTS (dikonfigurasi sama seperti create_tts_player di
        core/tts.py: tts_engine, tts_voice, dll.).
    on_start : callable, optional
        Dipanggil (di thread audio) sebelum setiap kalimat mulai diputar.
    on_done : callable, optional
        Dipanggil (di thread audio) setelah setiap kalimat selesai diputar.
    on_all_done : callable, optional
        Dipanggil ketika seluruh antrian habis atau dihentikan.
    """

    def __init__(
        self,
        config: Optional[dict] = None,
        on_start: Optional[Callable[[str], None]] = None,
        on_done: Optional[Callable[[str], None]] = None,
        on_all_done: Optional[Callable[[], None]] = None,
    ) -> None:
        self.config = dict(config or {})
        self._on_start = on_start
        self._on_done = on_done
        self._on_all_done = on_all_done

        self._queue: list[str] = []
        self._queue_lock = threading.Lock()
        self._have_item = threading.Event()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._playing = False
        self._lock = threading.Lock()

    # ── publik ─────────────────────────────────────────────────────────

    @property
    def is_playing(self) -> bool:
        with self._lock:
            return self._playing

    @property
    def is_stopped(self) -> bool:
        return self._stop.is_set()

    @property
    def pending(self) -> int:
        with self._queue_lock:
            return len(self._queue)

    def enqueue(self, text: str) -> int:
        """
        Masukkan teks ke antrian streaming. Teks dipecah per kalimat;
        kalimat pertama akan diputar segera jika player siap.

        Mengembalikan jumlah kalimat yang ditambahkan.
        """
        sentences = _split_for_tts(text)
        if not sentences:
            return 0
        with self._queue_lock:
            self._queue.extend(sentences)
            if len(self._queue) > _MAX_QUEUE:
                self._queue = self._queue[:_MAX_QUEUE]
        self._have_item.set()
        self._ensure_thread()
        return len(sentences)

    def stop(self) -> None:
        """Hentikan pemutaran seketika dan buang sisa antrian."""
        self._stop.set()
        try:
            import sounddevice as sd
            sd.stop()  # hentikan semua stream sounddevice seketika
        except Exception:
            pass
        with self._queue_lock:
            self._queue.clear()
        self._have_item.set()

    def wait(self, timeout: Optional[float] = None) -> None:
        """Tunggu antrian selesai (atau dihentikan)."""
        th = self._thread
        if th is not None:
            th.join(timeout=timeout)

    # ── internal ───────────────────────────────────────────────────────

    def _ensure_thread(self) -> None:
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                self._stop.clear()
                self._thread = threading.Thread(
                    target=self._run, daemon=True, name="sentence-tts")
                self._thread.start()

    def _run(self) -> None:
        try:
            with self._lock:
                self._playing = True
            engine = self._build_engine()
            player = _tts_mod.TTSPlayer(engine)

            while True:
                # Tunggu sampai ada kerjaan atau sinyal berhenti.
                self._have_item.wait()
                self._have_item.clear()
                if self._stop.is_set():
                    break

                # Proses seluruh antrian yang terkini sebelum kembali menunggu,
                # agar satu panggilan enqueue() dengan beberapa kalimat tidak
                # menunggu sinyal per kalimat.
                while True:
                    # Jika diminta berhenti dan antrian sudah kosong, keluar.
                    with self._queue_lock:
                        qlen = len(self._queue)
                    if self._stop.is_set() and qlen == 0:
                        break

                    with self._queue_lock:
                        if not self._queue:
                            break
                        sentence = self._queue.pop(0)

                    if self._stop.is_set():
                        break

                    # Sintesis + putar satu kalimat (blokir, tapi dalam thread
                    # ini, jadi loop utama dan tugas/tugas berat plugin tidak
                    # terblokir).
                    try:
                        if self._on_start:
                            try:
                                self._on_start(sentence)
                            except Exception:
                                pass
                        player.speak(sentence)
                    except Exception as exc:  # noqa: BLE001
                        print(f"[SentenceTTS] gagal sintesis kalimat: {exc}")
                    finally:
                        if self._on_done:
                            try:
                                self._on_done(sentence)
                            except Exception:
                                pass

                    if self._stop.is_set():
                        break
                # Inner loop selesai (antrian kosong atau dihentikan); kembali
                # menunggu sinyal enqueue berikutnya.
        except Exception as exc:  # noqa: BLE001
            print(f"[SentenceTTS] thread error: {exc}")
        finally:
            with self._lock:
                self._playing = False
                self._thread = None
            try:
                if self._on_all_done:
                    self._on_all_done()
            except Exception:
                pass

    def _build_engine(self):
        """Buat TTS engine dari config (mirip create_tts_player di core/tts.py)."""
        engine_name = self.config.get("tts_engine", "edgetts").lower()
        if engine_name == "kokoro":
            return _tts_mod.KokoroTTSEngine(
                voice=self.config.get("tts_voice", "af_heart"),
                speed=float(self.config.get("tts_speed", 1.0)),
            )
        if engine_name == "elevenlabs":
            return _tts_mod.ElevenLabsTTSEngine(
                api_key=self.config.get("elevenlabs_api_key", ""),
                voice_id=self.config.get(
                    "tts_voice", "pNInz6obpgDQGcFmaJgB"),
            )
        # edgetts (default)
        return _tts_mod.EdgeTTSEngine(
            voice=self.config.get("tts_voice", "en-US-GuyNeural"))


def _split_for_tts(text: str) -> list[str]:
    from core.sentence_splitter import split_sentences
    return split_sentences(text or "")

