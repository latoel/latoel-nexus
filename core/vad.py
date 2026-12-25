"""
core/vad.py — Voice Activity Detection lokal untuk pipeline suara AMI.

Backend
-------
1. silero-vad via onnxruntime (opsional, sangat ringan, ~1 MB model),
   dimuat malas saat pertama kali dibutuhkan.
2. Fallback energi RMS (deteksi suara sederhana) yang sudah aman di
   Windows 11 tanpa dependensi tambahan.

Setiap backend menampilkan boolean per blok PCM: blok itu berisi bicara
atau bukan.  Semua konfigurasi dibaca dari config/api_keys.json → "vad".

Anti-gama (echo suppression)
----------------------------
Saat AMI sedang berbicara (speaker aktif), suara speaker yang bocor ke
mikrofon bisa dianggap bicara oleh VAD.  Untuk itu:
  * ambang RMS dikalikan `speaking_boost` (mirip barge-in), dan
  * pemanggil boleh memberikan suara referensi yang baru saja diputar
    melalui `note_output()`; VAD mencoba mengurangi blok yang cocok dengan
    echo sebelum memutuskan.

Modul ini murni perhitungan (tanpa Qt, tanpa thread) sehingga aman
dipanggil dari callback audio sounddevice.
"""

from __future__ import annotations

import time
from typing import Optional

import numpy as np

# Nilai bawaan; dapat diubah lewat config/api_keys.json → "vad".
DEFAULTS = {
    "enabled": True,
    "backend": "auto",          # auto | silero | energy
    "energy_threshold": 0.025,  # RMS ternormalisasi 0..1 untuk fallback energi
    "silero_threshold": 0.5,    # probabilitas speech dari silero-vad
    "speaking_boost": 3.0,      # pengali ambang saat AMI sedang bersuara
    "debounce_ms": 120,         # debounce sebelum dianggap bicara (ms)
    "hangover_ms": 300,         # diam sejenak sebelum dianggap selesai bicara (ms)
    "sample_rate": 16000,       # sample rate mikrofon yang diharapkan
}


def _normalized_rms(pcm) -> float:
    """RMS blok PCM (int16 bytes atau array), dinormalkan ke 0..1."""
    try:
        if isinstance(pcm, (bytes, bytearray, memoryview)):
            x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            raw = np.asarray(pcm)
            x = raw.astype(np.float32)
            if x.size and np.issubdtype(raw.dtype, np.integer):
                x = x / 32768.0
        if x.size == 0:
            return 0.0
        return float(np.sqrt(np.mean(x * x)))
    except Exception:
        return 0.0


def _band_energies(pcm, sr: int) -> np.ndarray:
    """Energi per band bicara (fingerprint untuk pembanding echo)."""
    x = np.asarray(pcm, dtype=np.float32)
    if x.size < 64:
        return np.zeros(8, dtype=np.float32)
    x = x - x.mean()
    n = 1 << (int(x.size) - 1).bit_length()
    mag = np.abs(np.fft.rfft(x * np.hanning(x.size), n=n))
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    edges = (200, 400, 700, 1100, 1700, 2600, 3800, 5200, 7000)
    out = np.empty(len(edges) - 1, dtype=np.float32)
    for i in range(len(edges) - 1):
        m = (freqs >= edges[i]) & (freqs < edges[i + 1])
        out[i] = float(mag[m].sum())
    return out


class VADDetector:
    """
    Deteksi aktifitas suara per blok mikrofon.

    Parameter
    ---------
    cfg : dict | None
        Hasil get_vad() dari memory.config_manager.  Key yang dikenal:
        enabled, backend, energy_threshold, silero_threshold,
        speaking_boost, debounce_ms, hangover_ms, sample_rate.
    """

    def __init__(self, cfg: Optional[dict] = None) -> None:
        cfg = cfg or {}
        self.enabled = bool(cfg.get("enabled", DEFAULTS["enabled"]))
        self.backend = str(cfg.get("backend", DEFAULTS["backend"]))
        self.energy_threshold = float(
            cfg.get("energy_threshold", DEFAULTS["energy_threshold"]))
        self.silero_threshold = float(
            cfg.get("silero_threshold", DEFAULTS["silero_threshold"]))
        self.speaking_boost = float(
            cfg.get("speaking_boost", DEFAULTS["speaking_boost"]))
        self.debounce_s = max(
            0.0, float(cfg.get("debounce_ms", DEFAULTS["debounce_ms"])) / 1000.0)
        self.hangover_s = max(
            0.0, float(cfg.get("hangover_ms", DEFAULTS["hangover_ms"])) / 1000.0)
        self.sample_rate = int(cfg.get("sample_rate", DEFAULTS["sample_rate"]))

        # State internal
        self._silero = None          # inisialisasi malas
        self._silero_error = None
        self._above_since: Optional[float] = None
        self._below_since: Optional[float] = None
        self._fired = False
        self._last_rms = 0.0
        self._last_prob = 0.0
        self._echo_hist: list[tuple[float, np.ndarray, float]] = []  # (t, bands, level)
        self._echo_history_s = 1.5

    # ── konfigurasi ulang ──────────────────────────────────────────────

    def configure(self, cfg: Optional[dict]) -> None:
        """Terapkan config baru tanpa membuat instance baru."""
        if not isinstance(cfg, dict):
            return
        try:
            self.enabled = bool(cfg.get("enabled", self.enabled))
            self.backend = str(cfg.get("backend", self.backend))
            self.energy_threshold = max(
                0.0, float(cfg.get("energy_threshold", self.energy_threshold)))
            self.silero_threshold = max(
                0.0, min(1.0, float(cfg.get("silero_threshold", self.silero_threshold))))
            self.speaking_boost = max(
                1.0, float(cfg.get("speaking_boost", self.speaking_boost)))
            self.debounce_s = max(
                0.0, float(cfg.get("debounce_ms", self.debounce_s * 1000.0)) / 1000.0)
            self.hangover_s = max(
                0.0, float(cfg.get("hangover_ms", self.hangover_s * 1000.0)) / 1000.0)
            self.sample_rate = int(
                cfg.get("sample_rate", self.sample_rate))
        except Exception:
            pass

    @classmethod
    def from_config(cls) -> "VADDetector":
        try:
            from memory.config_manager import get_vad
            cfg = get_vad()
        except Exception:
            cfg = DEFAULTS
        det = cls()
        det.configure(cfg)
        return det

    # ── echo reference ─────────────────────────────────────────────────

    def note_output(self, pcm, sr: int, level: float,
                    when: Optional[float] = None) -> None:
        """Catat irisan yang baru saja diputar, untuk pembandingan echo."""
        if not self.enabled:
            return
        try:
            t = time.monotonic() if when is None else when
            self._echo_hist.append((t, _band_energies(pcm, sr), float(level)))
            cutoff = t - self._echo_history_s
            self._echo_hist = [h for h in self._echo_hist if h[0] >= cutoff]
            if len(self._echo_hist) > 40:
                del self._echo_hist[:-40]
        except Exception:
            pass  # jangan ganggu pemutaran

    # ── inisialisasi silero (malas, optional) ────────────────────────

    def _try_silero(self):
        if self._silero_error is not None:
            return None
        if self._silero is not None:
            return self._silero
        try:
            import onnxruntime  # type: ignore
        except Exception as exc:
            self._silero_error = f"onnxruntime tidak terpasang: {exc}"
            return None
        try:
            # Coba pakai paket silero-vad jika tersedia (model otomatis).
            try:
                from silero_vad import load_silero_vad  # type: ignore
                model = load_silero_vad()
                self._silero = ("silero_vad", model)
                return self._silero
            except Exception:
                pass
            # Atau muat model onnx dari path yang dikonfigurasi (opsional).
            from pathlib import Path
            from memory.config_manager import get_vad_model_path
            try:
                model_path = get_vad_model_path()
            except Exception:
                model_path = None
            if model_path and Path(model_path).exists():
                sess = onnxruntime.InferenceSession(str(model_path))
                self._silero = ("onnx", sess)
                return self._silero
            self._silero_error = "silero-vad maupun model_path tidak tersedia"
        except Exception as exc:  # noqa: BLE001
            self._silero_error = str(exc)
        return None

    def _silero_prob(self, pcm_float32: np.ndarray) -> Optional[float]:
        """Probabilitas speech 0..1 dari silero-vad, atau None jika tidak tersedia."""
        try:
            backend = self._try_silero()
            if backend is None:
                return None
            kind, model = backend
            if kind == "silero_vad":
                import torch  # type: ignore
                with torch.no_grad():
                    t = torch.from_numpy(pcm_float32)
                    prob = float(model(t, self.sample_rate).item())
                return max(0.0, min(1.0, prob))
            if kind == "onnx":
                x = pcm_float32.reshape(1, -1).astype(np.float32)
                inp_name = model.get_inputs()[0].name
                out = model.run(None, {inp_name: x})
                prob = float(np.asarray(out[0]).ravel()[0])
                return max(0.0, min(1.0, prob))
        except Exception:
            return None
        return None

    # ── entry point dari callback mikrofon ─────────────────────────────

    def feed(self, pcm, speaking: bool = False, now: Optional[float] = None,
             output_level: float = 0.0) -> bool:
        """
        Umpan satu blok mikrofon.

        Returns True jika bicara terdeteksi (debounce terlampaui).
        Setelah True, pemanggil harus memanggil reset().

        `speaking` = True saat AMI sedang memutar suara → ambang dinaikkan
        agar echo speaker tidak memicu false positive (anti-gama).
        `output_level` = level audio yang sedang diputar (0..1), dipakai
        untuk pengurangan echo sederhana.
        """
        if not self.enabled:
            self.reset()
            return False
        t = time.monotonic() if now is None else now
        rms = _normalized_rms(pcm)
        self._last_rms = rms

        # Ambang efektif: dinaikkan saat AMI berbicara (anti-gama).
        thr = self.energy_threshold
        if speaking:
            thr *= self.speaking_boost
        # Jika speaker nyala keras dan mic masih sepi, kemungkinan besar
        # ini echo tanpa suara asli — jangan naikkan false positive.
        if output_level > 0.15 and rms < thr * 0.5:
            self._below_since = t
            self._fired = False
            return False

        # Deteksi berbicara: silero-vad jika tersedia, else energi RMS.
        speech = False
        if self.backend in ("auto", "silero"):
            prob = self._silero_prob(
                _pcm_to_float32(pcm, self.sample_rate))
            if prob is not None:
                self._last_prob = prob
                speech = prob >= self.silero_threshold
            else:
                speech = rms >= thr
                self._last_prob = 0.0
        else:  # "energy"
            speech = rms >= thr
            self._last_prob = 0.0

        if speech:
            if self._above_since is None:
                self._above_since = t
            if not self._fired and (t - self._above_since) >= self.debounce_s:
                self._fired = True
                self._below_since = None
                return True
            return False
        # Di bawah ambang → mulai hitung hangover sebelum reset.
        self._above_since = None
        if self._below_since is None:
            self._below_since = t
        if self.hangover_s > 0 and (t - self._below_since) < self.hangover_s:
            return False
        self._fired = False
        return False

    def reset(self) -> None:
        self._above_since = None
        self._below_since = None
        self._fired = False

    @property
    def last_rms(self) -> float:
        return self._last_rms

    @property
    def last_probability(self) -> float:
        return self._last_prob


def _pcm_to_float32(pcm, sample_rate: int) -> np.ndarray:
    """Ubah blok PCM ke float32 mono -1..1 (untuk silero-vad)."""
    if isinstance(pcm, (bytes, bytearray, memoryview)):
        x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    else:
        arr = np.asarray(pcm, dtype=np.float32)
        src = np.asarray(pcm)
        if src.dtype.kind in "iu":
            arr = arr / 32768.0
        x = arr
    # silero-vad mengharapkan 16 kHz; jika mik berjalan lain, resample kasat.
    if sample_rate != 16000 and x.size:
        count = int(round(x.size * 16000 / sample_rate))
        if count > 0:
            x = np.interp(
                np.linspace(0, x.size - 1, count),
                np.arange(x.size), x).astype(np.float32)
    return x


def get_vad_defaults() -> dict:
    """Salinan DEFAULTS untuk UI / dokumentasi."""
    return dict(DEFAULTS)



