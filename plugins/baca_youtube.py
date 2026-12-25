"""
Plugin JARVIS: Pembaca & Peringkas Video YouTube (Non-Blocking + Visual HUD + Multimodal)
Simpan di: plugins/baca_youtube.py
"""

import json
import re
import threading
import urllib.parse
import urllib.request

PLUGIN = {
    "name": "baca_youtube",
    "description": (
        "Membaca dan meringkas isi video YouTube dari URL atau ID video secara latar belakang, "
        "lalu menampilkan hasil ringkasannya ke layar HUD. Otomatis membaca transkrip/subtitle jika ada, "
        "atau menganalisis audio & visual video secara langsung via Gemini jika tanpa subtitle. "
        "Gunakan tool ini setiap kali pengguna memberikan link YouTube atau meminta ringkasan video."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "url_or_id": {
                "type": "STRING",
                "description": (
                    "URL lengkap video YouTube (misal https://youtu.be/xxxx atau "
                    "https://www.youtube.com/watch?v=xxxx) atau 11-karakter ID videonya."
                ),
            },
            "dengan_waktu": {
                "type": "BOOLEAN",
                "description": "Isi true jika pengguna meminta ringkasan per menit/timestamp [MM:SS].",
            },
            "fokus_pertanyaan": {
                "type": "STRING",
                "description": "Pertanyaan spesifik atau fokus ringkasan yang diminta pengguna (opsional).",
            },
        },
        "required": ["url_or_id"],
    },
}

_YT_ID_RE = re.compile(
    r"(?:v=|\/v\/|\/embed\/|youtu\.be\/|\/shorts\/|\/live\/|^)([a-zA-Z0-9_-]{11})(?:[&?\/]|$)"
)


def _extract_video_id(url_or_id: str) -> str | None:
    text = (url_or_id or "").strip()
    m = _YT_ID_RE.search(text)
    return m.group(1) if m else None


def _fetch_oembed_meta(video_id: str) -> dict[str, str]:
    watch_url = f"https://www.youtube.com/watch?v={video_id}"
    api_url = (
        "https://www.youtube.com/oembed?format=json&url="
        + urllib.parse.quote(watch_url, safe="")
    )
    try:
        req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {
                "title": str(data.get("title") or "Video YouTube"),
                "author": str(data.get("author_name") or "Tidak diketahui"),
            }
    except Exception:
        return {"title": "Video YouTube", "author": "Tidak diketahui"}


def _format_ts(seconds: float) -> str:
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _fetch_transcript(video_id: str, include_timestamps: bool = False) -> tuple[str, str]:
    from youtube_transcript_api import YouTubeTranscriptApi

    preferred_langs = ["id", "en", "jv", "ms"]

    if hasattr(YouTubeTranscriptApi, "list_transcripts"):
        t_list = YouTubeTranscriptApi.list_transcripts(video_id)
        try:
            transcript = t_list.find_transcript(preferred_langs)
        except Exception:
            transcript = next(iter(t_list))
        lang_code = getattr(transcript, "language_code", "auto")
        entries = transcript.fetch()
    else:
        api = YouTubeTranscriptApi()
        t_list = api.list(video_id)
        try:
            transcript = t_list.find_transcript(preferred_langs)
        except Exception:
            transcript = next(iter(t_list))
        lang_code = getattr(transcript, "language_code", "auto")
        entries = transcript.fetch()

    lines = []
    for item in entries:
        raw_text = item["text"] if isinstance(item, dict) else getattr(item, "text", "")
        clean = " ".join(str(raw_text).replace("\n", " ").split())
        if not clean:
            continue
        if include_timestamps:
            start = item["start"] if isinstance(item, dict) else getattr(item, "start", 0.0)
            lines.append(f"[{_format_ts(float(start))}] {clean}")
        else:
            lines.append(clean)

    joined = "\n".join(lines) if include_timestamps else " ".join(lines)
    return lang_code, joined


def _summarize_transcript_via_core(
    meta: dict[str, str],
    transcript_text: str,
    dengan_waktu: bool = False,
    fokus: str = "",
) -> str:
    """Ringkas teks transkrip melalui core.gemini (mengikuti ladder & provider pengguna)."""
    from core import gemini

    instruksi = (
        "Ringkas transkrip video YouTube berikut dalam Bahasa Indonesia yang jelas dan terstruktur "
        "(1. Inti Pembahasan, 2. Poin-Poin Utama, 3. Kesimpulan/Tindak Lanjut)."
    )
    if dengan_waktu:
        instruksi += " Sertakan penanda waktu [MM:SS] di setiap poin penting."
    if fokus:
        instruksi += f" Fokuskan ringkasan untuk menjawab: {fokus}."

    prompt = (
        f"{instruksi}\n\n"
        f"Judul: {meta['title']}\n"
        f"Channel: {meta['author']}\n\n"
        f"Transkrip:\n{transcript_text[:24000]}"
    )
    summary = gemini.text(prompt, tier=gemini.FAST)
    if summary and summary.strip():
        return summary.strip()

    # Built-in fallback jika core.gemini mengembalikan None
    return transcript_text[:4000] + ("…" if len(transcript_text) > 4000 else "")


def _summarize_via_gemini_video(
    watch_url: str,
    dengan_waktu: bool = False,
    fokus: str = "",
) -> str:
    """Fallback multimodal: kirim URL YouTube langsung ke Gemini API (tanpa perlu subtitle)."""
    from google import genai
    from google.genai import types
    from memory.config_manager import get_gemini_key

    api_key = get_gemini_key()
    if not api_key:
        return "Gagal: Gemini API Key belum terkonfigurasi di config/api_keys.json."

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=60_000))

    instruksi = (
        "Tonton dan dengarkan video YouTube ini secara menyeluruh, lalu buat ringkasan lengkap "
        "dalam Bahasa Indonesia yang terstruktur (1. Inti Pembahasan, 2. Poin-Poin Utama, "
        "3. Kesimpulan/Tindak Lanjut)."
    )
    if dengan_waktu:
        instruksi += " Sertakan penanda waktu [MM:SS] untuk setiap bagian penting."
    if fokus:
        instruksi += f" Fokuskan ringkasan pada pertanyaan berikut: {fokus}."

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=types.Content(
            parts=[
                types.Part.from_uri(file_uri=watch_url, mime_type="video/mp4"),
                types.Part.from_text(text=instruksi),
            ]
        ),
    )
    return (response.text or "").strip()


def _log(player, msg: str) -> None:
    if player is not None:
        try:
            player.write_log(msg)
        except Exception:
            pass


def _show_hud(player, title: str, body: str) -> None:
    if player is not None:
        try:
            player.show_content(title, body)
        except Exception:
            pass


def _process_youtube_worker(
    video_id: str,
    dengan_waktu: bool,
    fokus: str,
    player,
    session_memory,
) -> None:
    watch_url = f"https://www.youtube.com/watch?v={video_id}"
    meta = _fetch_oembed_meta(video_id)
    hud_title = f"YOUTUBE SUMMARY — {meta['title']}"

    # ── Jalur 1: Cek transkrip/subtitle lebih dulu ───────────────────────────
    try:
        _log(player, f"YOUTUBE: Mengecek subtitle '{meta['title'][:40]}'...")
        lang, transcript_text = _fetch_transcript(video_id, include_timestamps=dengan_waktu)

        if transcript_text.strip():
            _log(player, f"YOUTUBE: Subtitle ({lang}) ditemukan, menyusun ringkasan...")
            ringkasan = _summarize_transcript_via_core(
                meta=meta,
                transcript_text=transcript_text,
                dengan_waktu=dengan_waktu,
                fokus=fokus,
            )
            output = (
                f"Channel : {meta['author']}\n"
                f"URL     : {watch_url}\n"
                f"Sumber  : Transkrip Subtitle ({lang})\n"
                f"{'─' * 48}\n\n"
                f"{ringkasan}"
            )
            _show_hud(player, hud_title, output)
            _log(player, "YOUTUBE: Ringkasan ditampilkan di layar HUD.")
            if isinstance(session_memory, dict):
                session_memory["last_youtube_summary"] = output[:3000]
            return
    except Exception:
        pass

    # ── Jalur 2: Fallback Multimodal Gemini API (tanpa subtitle) ─────────────
    try:
        _log(player, "YOUTUBE: Tanpa subtitle — menganalisis audio & visual via Gemini...")
        hasil_gemini = _summarize_via_gemini_video(
            watch_url=watch_url,
            dengan_waktu=dengan_waktu,
            fokus=fokus,
        )
        if not hasil_gemini:
            err_msg = (
                f"Video '{meta['title']}' tidak memiliki subtitle dan analisis video "
                "tidak mengembalikan hasil."
            )
            _show_hud(player, hud_title, err_msg)
            _log(player, "YOUTUBE: Analisis tidak menghasilkan teks.")
            return

        output = (
            f"Channel : {meta['author']}\n"
            f"URL     : {watch_url}\n"
            f"Sumber  : Analisis Langsung Audio & Visual (Gemini Multimodal)\n"
            f"{'─' * 48}\n\n"
            f"{hasil_gemini}"
        )
        _show_hud(player, hud_title, output)
        _log(player, "YOUTUBE: Analisis multimodal selesai & tampil di HUD.")
        if isinstance(session_memory, dict):
            session_memory["last_youtube_summary"] = output[:3000]

    except Exception as e:
        err_msg = (
            f"Channel : {meta['author']}\n"
            f"URL     : {watch_url}\n\n"
            f"Gagal menganalisis video YouTube: {e}\n"
            "Pastikan video bersifat publik dan tidak dibatasi login/usia."
        )
        _show_hud(player, hud_title, err_msg)
        _log(player, f"YOUTUBE: Error — {e}")


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        url_or_id = str((parameters or {}).get("url_or_id", "")).strip()
        dengan_waktu = bool((parameters or {}).get("dengan_waktu", False))
        fokus = str((parameters or {}).get("fokus_pertanyaan", "")).strip()

        if not url_or_id:
            return "Link atau ID video YouTube belum disebutkan."

        video_id = _extract_video_id(url_or_id)
        if not video_id:
            return f"Format link atau ID YouTube tidak dikenali: {url_or_id}"

        worker = threading.Thread(
            target=_process_youtube_worker,
            args=(video_id, dengan_waktu, fokus, player, session_memory),
            daemon=True,
            name=f"yt-reader-{video_id}",
        )
        worker.start()

        return (
            "Video YouTube sedang dianalisis di latar belakang. "
            "Hasil ringkasannya akan segera muncul di layar."
        )
    except Exception as e:
        return f"Gagal memulai pembacaan YouTube: {e}"