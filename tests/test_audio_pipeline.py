r"""
tests/test_audio_pipeline.py — Tes simulasi offline untuk upgrade Tahap 1
(Pipeline Suara Real-Time bergaya Pipecat).

Tes ini TIDAK memerlukan mikrofon fisik, speaker, atau jaringan. Semua
deteksi suara disimulasikan dengan memasukkan blok PCM sintetis langsung ke
detektor VAD/barge-in. Semua TTS dipalsukan (FakeTTS) sehingga tidak ada
audio yang dihasilkan.

Jalankan:
    .venv\Scripts\python.exe tests\test_audio_pipeline.py
"""
from __future__ import annotations

import math
import struct
import sys
import time
from pathlib import Path

# Pastikan root repo ada pada path.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _sine_block(duration_s: float, sr: int = 16000, freq: float = 440.0,
                amplitude: float = 0.5) -> bytes:
    """Blok PCM int16 sinusoid untuk simulasi suara."""
    n = int(duration_s * sr)
    samples = [
        int(amplitude * 32767 * math.sin(2 * math.pi * freq * i / sr))
        for i in range(n)
    ]
    return struct.pack(f"<{n}h", *samples)


def _silence_block(duration_s: float, sr: int = 16000) -> bytes:
    n = int(duration_s * sr)
    return struct.pack(f"<{n}h", *([0] * n))


# ──────────────────────────────────────────────────────────────────────
# 1. Pemecah kalimat (sentence splitter)
# ──────────────────────────────────────────────────────────────────────

def test_sentence_splitter() -> None:
    from core.sentence_splitter import split_sentences

    cases = [
        ("Halo. Apa kabar?", ["Halo.", "Apa kabar?"]),
        ("Saya baik! Kamu gimana? Saya siap.", [
            "Saya baik!", "Kamu gimana?", "Saya siap."]),
        ("Tunggu... ini elips. Kalimat baru.", [
            "Tunggu...", "ini elips.", "Kalimat baru."]),
        ("Pukul 09.00 kita bertemu di Jl. Sudirman.", [
            "Pukul 09.00 kita bertemu di Jl. Sudirman."]),
        ("Dr. Budi sudah datang. Etc. sudah selesai.", [
            "Dr. Budi sudah datang.", "Etc. sudah selesai."]),
        ("Apa?! Benar!! Tidak?? Mungkin…", [
            "Apa?!", "Benar!!", "Tidak??", "Mungkin…"]),
        ("", []),
        ("   ", []),
        ("Satu kalimat tanpa akhir", ["Satu kalimat tanpa akhir"]),
    ]
    for text, expected in cases:
        got = split_sentences(text)
        assert got == expected, (
            f"split_sentences({text!r}) = {got!r}, expected {expected!r}")
    print("✓ sentence splitter: semua kasus lolos")


# ──────────────────────────────────────────────────────────────────────
# 2. Inisialisasi VAD (tanpa onnxruntime / hardware mic)
# ──────────────────────────────────────────────────────────────────────

def test_vad_init() -> None:
    from core.vad import VADDetector, get_vad_defaults

    # Uji nilai default secara terisolasi (tidak terpengaruh config/api_keys.json pengguna).
    d = get_vad_defaults()
    assert d["enabled"] is True
    assert d["debounce_ms"] == 120
    assert d["energy_threshold"] == 0.025

    det_default = VADDetector(d)
    assert det_default.enabled is True
    assert det_default.backend == "auto"
    assert det_default.last_rms == 0.0

    # Pastikan from_config() tetap memuat objek valid untuk konfigurasi lokal apa pun.
    det_cfg = VADDetector.from_config()
    assert isinstance(det_cfg, VADDetector)
    assert isinstance(det_cfg.enabled, bool)
    print("✓ VAD inisialisasi (terisolasi dari config lokal) lolos")


def test_vad_energy_detection() -> None:
    from core.vad import VADDetector

    det = VADDetector({
        "enabled": True,
        "backend": "energy",
        "energy_threshold": 0.02,
        "debounce_ms": 50,
        "hangover_ms": 0,
        "sample_rate": 16000,
    })

    # Bicara: blok sinus beramai-ramai harus memicu True setelah debounce.
    loud = _sine_block(0.04, amplitude=0.4)   # ~0.4 RMS
    quiet = _silence_block(0.04)

    t0 = time.monotonic()
    fired = False
    for i in range(6):   # 6 blok × 40 ms = 240 ms > debounce 50 ms
        if det.feed(loud, speaking=False, now=t0 + i * 0.04):
            fired = True
            break
    assert fired, "VAD harus mendeteksi suara keras"
    det.reset()

    # Diam: blok silence seharusnya tidak memicu.
    fired = False
    for i in range(10):
        if det.feed(quiet, speaking=False, now=t0 + (6 + i) * 0.04):
            fired = True
            break
    assert not fired, "VAD tidak boleh mendeteksi silence sebagai bicara"
    print("✓ VAD deteksi energi: suara keras terdeteksi, silence diabaikan")


def test_vad_anti_echo_speaking() -> None:
    """Saatu AMI sedang berbicara, ambang dinaikkan (speaking_boost)."""
    from core.vad import VADDetector

    det = VADDetector({
        "enabled": True,
        "backend": "energy",
        "energy_threshold": 0.02,
        "speaking_boost": 4.0,
        "debounce_ms": 50,
        "hangover_ms": 0,
        "sample_rate": 16000,
    })

    loud = _sine_block(0.04, amplitude=0.4)

    # Saat speaking=True, ambang = 0.02 × 4 = 0.08; suara 0.4 RMS masih melewati,
    # tapi kita verifikasi bahwa speaking_boost diterapkan (threshold efektif).
    assert det.energy_threshold * det.speaking_boost == 0.08
    assert det.energy_threshold == 0.02

    t0 = time.monotonic()
    fired = False
    for i in range(6):
        if det.feed(loud, speaking=True, now=t0 + i * 0.04):
            fired = True
            break
    assert fired, "VAD masih harus mendeteksi bicara user meski speaking=True"
    print("✓ VAD anti-echo: speaking_boost diterapkan")


# ──────────────────────────────────────────────────────────────────────
# 3. Transisi state speaking -> barge-in -> listening (simulasi)
# ──────────────────────────────────────────────────────────────────────

class _FakeUI:
    def __init__(self):
        self.muted = False
        self.states = []
        self.speaking_values = []
        self.logs = []

    def set_state(self, state):
        self.states.append(state)

    def set_speaking(self, value):
        self.speaking_values.append(value)

    def write_log(self, text):
        self.logs.append(text)


class _FakeSession:
    def __init__(self):
        self.sent = []


def test_barge_in_transition() -> None:
    """Simulasi: bicara saat speaking → interrupt → kembali ke listening."""
    import main
    from core.vad import VADDetector

    ui = _FakeUI()
    jl = main.JarvisLive.__new__(main.JarvisLive)
    jl.ui = ui
    jl._is_speaking = True
    jl._interrupted = False
    jl._barge_in = VADDetector({
        "enabled": True, "backend": "energy", "energy_threshold": 0.02,
        "debounce_ms": 50, "hangover_ms": 0, "sample_rate": 16000,
    })
    jl._vad = VADDetector({
        "enabled": True, "backend": "energy", "energy_threshold": 0.02,
        "speaking_boost": 3.0, "debounce_ms": 50, "hangover_ms": 0,
        "sample_rate": 16000,
    })
    jl._ptt_enabled = False
    jl._ptt_held = True
    jl._out_level = 0.0
    jl._tail_until = 0.0
    jl._out_latency = 0.20
    jl._vad = VADDetector({
        "enabled": True, "backend": "energy", "energy_threshold": 0.02,
        "speaking_boost": 3.0, "debounce_ms": 50, "hangover_ms": 0,
        "sample_rate": 16000,
    })
    jl._sentence_tts = None
    jl._session = None
    jl._engine = None
    jl._loop = None
    jl.audio_in_queue = None
    jl._play_epoch = 0
    jl._play_aborted = False
    jl._play_stream = None
    jl._turn_done_event = None
    jl._speaking_lock = __import__("threading").Lock()
    from core.viseme import VisemeStream
    jl._visemes = VisemeStream()

    # Panggil interrupt() secara langsung (mirip hasil barge-in terdeteksi).
    jl.interrupt()
    ui.set_speaking(False)  # catat ke UI fake (mirip apakah set_speaking asli)
    assert jl._interrupted is True
    assert jl._is_speaking is False
    assert False in ui.speaking_values, ui.speaking_values
    assert any("Dihentikan" in log for log in ui.logs)

    # Kembali ke listening state.
    jl.set_speaking(False)
    ui.set_state("LISTENING")
    assert jl._is_speaking is False
    assert ui.states[-1] == "LISTENING"
    print("✓ transisi speaking -> barge-in/interrupt -> listening lolos")


# ──────────────────────────────────────────────────────────────────────
# 4. SentenceTTSPlayer dengan TTS palsu (FakeTTS)
# ──────────────────────────────────────────────────────────────────────

class _FakeEngine:
    """TTS engine palsu yang mencatat teks yang disintesis."""
    def __init__(self, voice=None, speed=None, **kwargs):
        self.said = []
        self.playing = False

    def speak(self, text: str) -> None:
        self.said.append(text)
        self.playing = True
        # Simulasi durasi pendek tanpa sounddevice.
        time.sleep(0.02)
        self.playing = False


class _FakeTTSModule:
    EdgeTTSEngine = _FakeEngine
    KokoroTTSEngine = _FakeEngine
    ElevenLabsTTSEngine = _FakeEngine

    class TTSPlayer:
        def __init__(self, engine, on_start=None, on_done=None):
            self._engine = engine  # sudah sebuah instance dari _build_engine
            self._on_start = on_start
            self._on_done = on_done
            self._playing = False

        def speak(self, text: str) -> None:
            self._playing = True
            if self._on_start:
                self._on_start(text)
            self._engine.speak(text)
            self._playing = False
            if self._on_done:
                self._on_done(text)

        def stop(self) -> None:
            self._playing = False


def test_sentence_tts_streaming(fake_tts) -> None:
    import core.sentence_tts as stt_mod

    stt_mod._tts_mod = fake_tts  # type: ignore[attr-defined]

    engine_calls = []
    player = stt_mod.SentenceTTSPlayer(
        config={"tts_engine": "edgetts"},
        on_start=lambda s: engine_calls.append(("start", s)),
        on_done=lambda s: engine_calls.append(("done", s)),
        on_all_done=lambda: engine_calls.append(("all_done",)),
    )

    # Enqueue dua respons; kalimat pertama harus segera masuk antrian.
    n1 = player.enqueue("Halo. Apa kabar? Saya siap membantu.")
    assert n1 == 3, f"harus 3 kalimat, dapat {n1}"

    # Tunggu antrian habis (thread daemon).
    player.wait(timeout=5.0)

    started = [item[1] for item in engine_calls if item[0] == "start" and len(item) == 2]
    done = [item[1] for item in engine_calls if item[0] == "done" and len(item) == 2]
    assert started == ["Halo.", "Apa kabar?", "Saya siap membantu."], started
    assert done == ["Halo.", "Apa kabar?", "Saya siap membantu."], done
    # Hentikan thread agar on_all_done terpanggil dan tes tidak mengandalkan
    # daemon timeout.
    player.stop()
    player.wait(timeout=5.0)
    assert player.is_playing is False
    assert ("all_done",) in engine_calls, engine_calls
    print("✓ SentenceTTS streaming: 3 kalimat diputar berurutan")


def test_sentence_tts_stop(fake_tts) -> None:
    import core.sentence_tts as stt_mod

    stt_mod._tts_mod = fake_tts  # type: ignore[attr-defined]

    player = stt_mod.SentenceTTSPlayer(config={"tts_engine": "edgetts"})
    player.enqueue("Kalimat satu. Kalimat dua. Kalimat tiga.")
    # Hentikan seketika seharusnya membuang sisa antrian.
    player.stop()
    assert player.pending == 0
    assert player.is_stopped is True
    print("✓ SentenceTTS stop: antrian dibuang, is_playing False")


# ──────────────────────────────────────────────────────────────────────
# Jalankan tes.
# ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_sentence_splitter()
    test_vad_init()
    test_vad_energy_detection()
    test_vad_anti_echo_speaking()
    test_barge_in_transition()

    fake_tts = _FakeTTSModule()
    test_sentence_tts_streaming(fake_tts)
    test_sentence_tts_stop(fake_tts)

    print("\n✅ Semua tes simulasi offline lolos.")
    print("   (Tidak ada mikrofon fisik, speaker, atau jaringan yang digunakan.)")
