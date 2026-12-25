from __future__ import annotations

import asyncio
import io
from importlib.util import find_spec
from typing import AsyncIterator

from . import audio
from .base import DEFAULT_CAPS, Field

# Pilihan suara neural populer (Bahasa Indonesia & Inggris)
VOICES = (
    "id-ID-ArdiNeural",     # Pria - Bahasa Indonesia (Natural)
    "id-ID-GadisNeural",    # Wanita - Bahasa Indonesia (Natural)
    "en-GB-RyanNeural",     # Pria - British English (Gaya JARVIS)
    "en-US-AndrewNeural",   # Pria - American English (Multilingual)
    "en-US-AvaNeural",      # Wanita - American English (Multilingual)
)
DEFAULT_VOICE = VOICES[0]


def _decode_mp3(data: bytes) -> bytes:
    """Konversi MP3 dari Edge TTS menjadi 24 kHz mono 16-bit PCM untuk speaker Mark-LVIII."""
    if not data:
        return b""
    if find_spec("av") is None:
        raise RuntimeError(
            "Edge TTS menerima audio MP3 dan membutuhkan PyAV untuk dekode: pip install av"
        )
    import av
    import numpy as np

    out = []
    with av.open(io.BytesIO(data)) as container:
        resampler = av.AudioResampler(
            format="s16",
            layout="mono",
            rate=audio.SPEAKER_RATE,
        )
        for frame in container.decode(audio=0):
            for res in resampler.resample(frame):
                out.append(res.to_ndarray().reshape(-1))
        for res in resampler.resample(None):
            out.append(res.to_ndarray().reshape(-1))
    if not out:
        return b""
    return np.concatenate(out).astype("<i2").tobytes()


class EdgeTTS:
    def __init__(self, cfg: dict):
        self.voice = (cfg.get("voice") or DEFAULT_VOICE).strip()
        self.rate = (cfg.get("rate") or "+0%").strip()
        self.pitch = (cfg.get("pitch") or "+0Hz").strip()
        self.caps = dict(DEFAULT_CAPS)
        self.caps["audio_out"] = True

    async def speak(self, text: str, voice: str = "") -> AsyncIterator[bytes]:
        import edge_tts

        chosen_voice = (voice or self.voice or DEFAULT_VOICE).strip()
        text = (text or "").strip()
        if not text:
            return

        communicate = edge_tts.Communicate(
            text=text,
            voice=chosen_voice,
            rate=self.rate,
            pitch=self.pitch,
        )

        mp3_buf = bytearray()
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                mp3_buf.extend(chunk["data"])

        if not mp3_buf:
            return

        pcm = await asyncio.to_thread(_decode_mp3, bytes(mp3_buf))
        for piece in audio.chunk(pcm):
            yield piece

    def voices(self) -> list[tuple[str, str]]:
        return [(v, v) for v in VOICES]

    def probe(self) -> tuple[bool, str]:
        if find_spec("edge_tts") is None:
            return False, "Paket 'edge-tts' belum terpasang (pip install edge-tts)."
        if find_spec("av") is None:
            return False, "Paket 'av' (PyAV) belum terpasang (pip install av)."
        return True, f"Ready: {self.voice} (Edge Neural TTS)"


def _make(cfg: dict) -> EdgeTTS:
    return EdgeTTS(cfg)


PROVIDER = {
    "id": "edge_tts",
    "kind": "tts",
    "label": "Edge Neural TTS (Gratis & Natural)",
    "hint": "Suara neural natural Bahasa Indonesia & Inggris tanpa API key",
    "requires": ("edge_tts", "av"),
    "install": "edge-tts av",
    "catalog": (
        {
            "id": "edge_tts",
            "label": "Microsoft Edge Neural TTS",
            "note": "gratis · suara neural natural tanpa API key",
            "local": False,
            "values": {},
        },
    ),
    "needs": (
        Field(
            "voice",
            "Voice",
            kind="choice",
            choices=VOICES,
            default=DEFAULT_VOICE,
            hint="Pilih id-ID-ArdiNeural (pria) atau id-ID-GadisNeural (wanita)",
        ),
        Field(
            "rate",
            "Kecepatan Bicara",
            kind="text",
            default="+5%",
            required=False,
            advanced=True,
            hint="Contoh: -10%, +0%, +10%",
        ),
        Field(
            "pitch",
            "Nada Suara (Pitch)",
            kind="text",
            default="+0Hz",
            required=False,
            advanced=True,
            hint="Contoh: -5Hz, +0Hz, +5Hz",
        ),
    ),
    "caps": {"audio_out": True},
    "factory": _make,
}


def available() -> bool:
    return find_spec("edge_tts") is not None and find_spec("av") is not None