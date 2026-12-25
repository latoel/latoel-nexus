"""Barge-in selektif: menghentikan AMI saat pengguna bicara di tengah kalimat.

Cara kerja
----------
Dua syarat harus terpenuhi sebelum mikrofon dianggap "memotong" AMI:

1. **Energi (RMS)** melewati ambang. Energi dihitung dari blok PCM mikrofon
   dan dinormalkan ke 0..1 (RMS / 32768) supaya angkanya tidak bergantung pada
   panjang blok maupun sample rate.
2. **Durasi tahan (debounce)**: energi harus bertahan di atas ambang selama
   `debounce_ms` (default 200 ms) berturut-turut. Ketukan, suara meja, atau
   letupan satu blok tidak akan memicu interupsi.

Saat AMI sedang berbicara (`speaking=True`), ambang dikalikan `speaking_boost`
(default 3.0) agar suara speaker yang bocor ke mikrofon tidak memicu interupsi
palsu. Saat AMI diam, ambang kembali normal sehingga pengguna cukup bicara
dengan volume biasa.

Modul ini murni perhitungan (tanpa Qt, tanpa thread) sehingga aman dipanggil
dari callback audio sounddevice.
"""

from __future__ import annotations

import time

import numpy as np

# Nilai bawaan; dapat diubah lewat config/api_keys.json → "barge_in".
DEFAULTS = {
    "enabled": True,
    "rms_threshold": 0.035,    # RMS ternormalisasi (≈ -29 dBFS) saat AMI diam
    "speaking_boost": 3.0,     # pengali ambang saat AMI sedang bersuara
    "debounce_ms": 200,        # durasi tahan (ms) sebelum dianggap interupsi
}


def normalized_rms(pcm) -> float:
    """RMS blok PCM (int16 atau float 0..1), dinormalkan ke 0..1."""
    try:
        if isinstance(pcm, (bytes, bytearray, memoryview)):
            x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            arr = np.asarray(pcm)
            x = arr.astype(np.float32)
            if arr.dtype.kind in "iu":      # PCM int16 penuh = 32768
                x = x / 32768.0
        if x.size == 0:
            return 0.0
        return float(np.sqrt(np.mean(x * x)))
    except Exception:
        return 0.0


class BargeInDetector:
    """Deteksi interupsi berbasis RMS + debounce, dengan ambang dinamis."""

    def __init__(self, rms_threshold: float = DEFAULTS["rms_threshold"],
                 speaking_boost: float = DEFAULTS["speaking_boost"],
                 debounce_ms: int = DEFAULTS["debounce_ms"],
                 enabled: bool = True) -> None:
        self.enabled = bool(enabled)
        self.rms_threshold = float(rms_threshold)
        self.speaking_boost = float(speaking_boost)
        self.debounce_s = max(0.0, float(debounce_ms) / 1000.0)
        self._above_since: float | None = None
        self._fired = False
        self._last_rms = 0.0

    # ── konfigurasi ──────────────────────────────────────────────────────────

    def configure(self, cfg: dict | None) -> None:
        """Terapkan config (hasil get_barge_in()) tanpa membuat instance baru."""
        if not isinstance(cfg, dict):
            return
        try:
            self.enabled = bool(cfg.get("enabled", self.enabled))
            self.rms_threshold = max(
                0.0, float(cfg.get("rms_threshold", self.rms_threshold)))
            self.speaking_boost = max(
                1.0, float(cfg.get("speaking_boost", self.speaking_boost)))
            self.debounce_s = max(
                0.0, float(cfg.get("debounce_ms", self.debounce_s * 1000.0)) / 1000.0)
        except Exception:
            pass

    @classmethod
    def from_config(cls) -> "BargeInDetector":
        try:
            from memory.config_manager import get_barge_in
            cfg = get_barge_in()
        except Exception:
            cfg = DEFAULTS
        det = cls()
        det.configure(cfg)
        return det

    @property
    def threshold(self) -> float:
        """Ambang RMS dasar saat ini."""
        return self.rms_threshold

    def effective_threshold(self, speaking: bool) -> float:
        """Ambang RMS yang berlaku untuk keadaan `speaking` tertentu."""
        if speaking:
            return self.rms_threshold * self.speaking_boost
        return self.rms_threshold

    @property
    def last_rms(self) -> float:
        return self._last_rms

    # ── entry point dari callback mikrofon ───────────────────────────────────

    def reset(self) -> None:
        self._above_since = None
        self._fired = False

    def feed(self, pcm, speaking: bool = False, now: float | None = None) -> bool:
        """Umpan satu blok mikrofon. True = interupsi valid (debounce terlampaui).

        Hanya dipanggil saat AMI sedang bersuara; setelah True dikembalikan,
        detektor harus di-reset() (biasanya oleh interrupt()).
        """
        if not self.enabled:
            return False
        try:
            t = time.monotonic() if now is None else now
            rms = normalized_rms(pcm)
            self._last_rms = rms
            thr = self.effective_threshold(speaking)
            if thr <= 0.0:
                return False
            if rms >= thr:
                if self._above_since is None:
                    self._above_since = t
                if not self._fired and (t - self._above_since) >= self.debounce_s:
                    self._fired = True
                    return True
                return False
            # di bawah ambang → mulai hitung ulang
            self._above_since = None
            self._fired = False
            return False
        except Exception:
            return False
