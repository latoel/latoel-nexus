from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from memory.config_manager import get_plugin_config

DEFAULT_SEARCH_DIR = str(Path.home() / "Documents")
_CACHE_LOCK = threading.Lock()
_CACHE_PATH = Path(__file__).resolve().parent.parent / "memory" / ".ocr_doc_cache.json"

PLUGIN = {
    "name": "pencari_isi_dokumen",
    "description": (
        "Mencari teks, nomor surat, nama kegiatan, atau kata kunci spesifik di dalam "
        "isi file dokumen (PDF digital, PDF hasil scan, Word .docx, Excel .xlsx, TXT, CSV, "
        "Markdown, serta gambar dokumen JPG/PNG/WEBP/TIFF menggunakan OCR/Vision + Cache) "
        "secara latar belakang dan menampilkan hasilnya ke layar HUD. "
        "Otomatis memeriksa file atau folder yang sedang dimuat di kotak HUD (Drop File/Folder), "
        "atau memindai folder default (Documents)."
    ),
    "behavior": "NON_BLOCKING",
    "scheduling": "WHEN_IDLE",
    "tier": "core",
    "brief": "Cari kata kunci di dalam isi PDF, PDF scan (cached OCR), gambar, Word, dan Excel.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "kata_kunci": {
                "type": "STRING",
                "description": "Kata kunci, nomor surat, atau frasa yang dicari di dalam isi dokumen atau gambar.",
            },
            "folder": {
                "type": "STRING",
                "description": (
                    "Path file atau folder target pencarian. Kosongkan agar otomatis memakai "
                    "file/folder yang di-drop di HUD atau folder utama kantor."
                ),
            },
            "ekstensi": {
                "type": "STRING",
                "description": (
                    "Filter ekstensi file dipisah koma, misalnya 'pdf,jpg,png' atau 'docx'. "
                    "Kosongkan untuk mencari di semua format dokumen dan gambar."
                ),
            },
            "maks_hasil": {
                "type": "INTEGER",
                "description": "Jumlah maksimal dokumen yang ditampilkan (default: 5).",
            },
            "followup": {
                "type": "STRING",
                "enum": ["none", "open", "collect"],
                "description": (
                    "Tindak lanjut hasil: 'open' membuka berkas yang cocok di aplikasi "
                    "bawaannya, 'collect' mengumpulkan daftar path lengkapnya, "
                    "'none' hanya menampilkan daftar."
                ),
            },
        },
        "required": ["kata_kunci"],
    },
}

PLUGIN_SETTINGS = {
    "namespace": "pencari_isi_dokumen",
    "title": "Pencari Isi Dokumen & OCR",
    "fields": [
        {
            "key": "default_dir",
            "label": "Folder Default Pencarian",
            "type": "folder",
            "default": DEFAULT_SEARCH_DIR,
        },
        {
            "key": "enable_ocr",
            "label": "Aktifkan OCR (Gambar & PDF Scan)",
            "type": "toggle",
            "default": True,
        },
    ],
}


# ── Cache OCR Lokal (mencegah pemanggilan Gemini OCR berulang untuk file sama) ─

def _load_cache() -> dict[str, str]:
    try:
        if _CACHE_PATH.exists():
            data = json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_cache(cache: dict[str, str]) -> None:
    try:
        _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        # Batasi maksimal 800 entri cache agar file tetap ringan
        if len(cache) > 800:
            keys = list(cache.keys())[-800:]
            cache = {k: cache[k] for k in keys}
        _CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _file_cache_key(path: Path) -> str:
    st = path.stat()
    raw = f"{path.resolve()}|{st.st_size}|{int(st.st_mtime)}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


# ── Ekstraksi OCR / Vision ───────────────────────────────────────────────────

def _ocr_via_winocr(img_bytes: bytes) -> str:
    import asyncio
    import io
    import winocr
    from PIL import Image

    img = Image.open(io.BytesIO(img_bytes))
    loop = asyncio.new_event_loop()
    try:
        try:
            res = loop.run_until_complete(winocr.recognize_pil(img, lang="id"))
        except Exception:
            res = loop.run_until_complete(winocr.recognize_pil(img, lang="en"))
        return (getattr(res, "text", "") or "").strip()
    finally:
        loop.close()


def _ocr_via_gemini(data_bytes: bytes, mime_type: str) -> str:
    from google import genai
    from google.genai import types
    from memory.config_manager import get_gemini_key

    api_key = get_gemini_key()
    if not api_key:
        return ""

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=30_000))
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=data_bytes, mime_type=mime_type),
            "Ekstrak seluruh teks yang terlihat pada dokumen atau gambar ini secara persis apa adanya tanpa komentar tambahan.",
        ],
    )
    return (resp.text or "").strip()


def _extract_visual_text(data_bytes: bytes, mime_type: str) -> str:
    if mime_type.startswith("image/"):
        try:
            txt = _ocr_via_winocr(data_bytes)
            if txt:
                return txt
        except Exception:
            pass
    try:
        return _ocr_via_gemini(data_bytes, mime_type)
    except Exception:
        return ""


# ── Reader per Format File ───────────────────────────────────────────────────

def _read_txt(path: Path, enable_ocr: bool = True) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _read_docx(path: Path, enable_ocr: bool = True) -> str:
    import docx
    doc = docx.Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
    return "\n".join(parts)


def _read_xlsx(path: Path, enable_ocr: bool = True) -> str:
    import openpyxl
    wb = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    parts = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        parts.append(f"[Sheet: {sheet}]")
        for row in ws.iter_rows(values_only=True):
            vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
            if vals:
                parts.append(" | ".join(vals))
    wb.close()
    return "\n".join(parts)


def _read_image(path: Path, enable_ocr: bool = True) -> str:
    if not enable_ocr:
        return ""
    key = _file_cache_key(path)
    with _CACHE_LOCK:
        cache = _load_cache()
        if key in cache:
            return cache[key]

    ext = path.suffix.lower()
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
        ".tif": "image/tiff",
        ".tiff": "image/tiff",
    }
    text = _extract_visual_text(path.read_bytes(), mime_map.get(ext, "image/jpeg"))
    if text:
        with _CACHE_LOCK:
            cache = _load_cache()
            cache[key] = text
            _save_cache(cache)
    return text


def _read_pdf(path: Path, enable_ocr: bool = True) -> str:
    # 1. Coba baca via PyMuPDF (fitz) jika terpasang
    try:
        import fitz
        parts = []
        with fitz.open(str(path)) as doc:
            for page in doc:
                text = (page.get_text("text") or "").strip()
                if len(text) < 25 and enable_ocr:
                    pix = page.get_pixmap(dpi=150)
                    ocr_text = _extract_visual_text(pix.tobytes("png"), "image/png")
                    parts.append(ocr_text or text)
                elif text:
                    parts.append(text)
        return "\n".join(p for p in parts if p)
    except ImportError:
        pass

    # 2. Fallback teks digital via pypdf
    text_digital = ""
    try:
        import pypdf
        reader = pypdf.PdfReader(str(path))
        text_digital = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception:
        pass

    if len(text_digital) >= 25:
        return text_digital

    # 3. Fallback OCR PDF scan dengan cache lokal
    if enable_ocr and path.stat().st_size <= 15 * 1024 * 1024:
        key = _file_cache_key(path)
        with _CACHE_LOCK:
            cache = _load_cache()
            if key in cache:
                return cache[key]

        ocr_text = _extract_visual_text(path.read_bytes(), "application/pdf")
        if ocr_text:
            with _CACHE_LOCK:
                cache = _load_cache()
                cache[key] = ocr_text
                _save_cache(cache)
            return ocr_text

    return text_digital


def _is_path_within_root(path: Path, root: Path) -> bool:
    """True bila `path` (resolusi) berada di dalam `root` atau sama dengan `root`."""
    try:
        resolved = path.resolve()
        root_resolved = root.resolve()
        return resolved == root_resolved or root_resolved in resolved.parents
    except Exception:
        return False


def _validate_search_root(target_path: str | None, fallback_dir: str) -> Path:
    """Validasi path pencarian: tolak traversal (`..`) dan path yang melintasi
    root yang diizinkan. Kembalikan Path yang aman atau raise ValueError."""
    raw = (target_path or "").strip()
    if not raw:
        raw = fallback_dir

    # Tolak '..' sebagai komponen path apa pun (traversal ke atas)
    parts = Path(raw).parts
    if ".." in parts:
        raise ValueError("Path pencarian tidak boleh mengandung '..' (traversal di atas direktori).")

    target = Path(raw)
    # Root yang diizinkan: direktori tempat plugin berada dan fallback_dir.
    plugin_root = Path(__file__).resolve().parent.parent
    allowed_roots = {plugin_root, Path(fallback_dir).resolve()}

    resolved = target.resolve()
    for root in allowed_roots:
        try:
            if resolved == root or root in resolved.parents:
                return target
        except Exception:
            continue

    raise ValueError(
        f"Path pencarian berada di luar root yang diizinkan: {raw}"
    )


def _iter_target_files(target: Path, allowed_ext: set[str]):
    if target.is_file():
        if target.suffix.lower() in allowed_ext:
            yield target
        return

    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fname in files:
            if fname.startswith("~$") or fname.startswith("."):
                continue
            fpath = Path(root) / fname
            if fpath.suffix.lower() in allowed_ext:
                yield fpath


def _search_files(
    kata_kunci: str,
    target_path: str = "",
    ekstensi: str = "",
    maks_hasil: int = 5,
    player=None,
) -> tuple[str, str, list[str]]:
    cfg = get_plugin_config("pencari_isi_dokumen")
    fallback_dir = str(cfg.get("default_dir") or DEFAULT_SEARCH_DIR).strip()
    raw_ocr = cfg.get("enable_ocr", True)
    if isinstance(raw_ocr, str):
        enable_ocr = raw_ocr.strip().lower() not in ("false", "0", "no", "off", "")
    else:
        enable_ocr = bool(raw_ocr)
    try:
        target = _validate_search_root(target_path, fallback_dir)
    except ValueError as e:
        return str(e), "", []

    if not target.exists():
        return f"File atau folder tidak ditemukan: {target}", "", []

    kw_lower = kata_kunci.lower().strip()
    if not kw_lower:
        return "Kata kunci pencarian tidak boleh kosong.", "", []

    try:
        limit = max(1, min(20, int(maks_hasil)))
    except Exception:
        limit = 5

    readers = {
        ".txt": _read_txt,
        ".md": _read_txt,
        ".csv": _read_txt,
        ".docx": _read_docx,
        ".pdf": _read_pdf,
        ".xlsx": _read_xlsx,
        ".jpg": _read_image,
        ".jpeg": _read_image,
        ".png": _read_image,
        ".webp": _read_image,
        ".bmp": _read_image,
        ".tif": _read_image,
        ".tiff": _read_image,
    }

    allowed_ext = (
        {
            e.strip().lower() if e.strip().startswith(".") else f".{e.strip().lower()}"
            for e in ekstensi.split(",")
            if e.strip()
        }
        if ekstensi and ekstensi.strip()
        else set(readers.keys())
    )
    allowed_ext &= set(readers.keys())

    matches_panel = []
    matched_paths: list[str] = []
    scanned = 0

    for fpath in _iter_target_files(target, allowed_ext):
        scanned += 1
        if scanned % 25 == 0 and player is not None:
            try:
                player.write_log(f"SYS: [CariDokumen] Memeriksa {scanned} berkas...")
            except Exception:
                pass
        try:
            content = readers[fpath.suffix.lower()](fpath, enable_ocr=enable_ocr)
        except Exception:
            continue

        idx = content.lower().find(kw_lower)
        if idx != -1:
            start = max(0, idx - 160)
            end = min(len(content), idx + len(kw_lower) + 220)
            snippet = " ".join(content[start:end].split())

            matches_panel.append(
                f"{len(matches_panel) + 1}. {fpath.name}\n"
                f"   Lokasi  : {fpath}\n"
                f"   Cuplikan: \"...{snippet}...\""
            )
            matched_paths.append(str(fpath))
            if len(matches_panel) >= limit:
                break

    if not matches_panel:
        return (f"Tidak ditemukan kata kunci '{kata_kunci}' di {target} "
                f"(memeriksa {scanned} berkas)."), "", []

    panel_text = (
        f"Hasil Pencarian Isi Dokumen & OCR: '{kata_kunci}'\n"
        f"Target : {target}\n"
        f"Ditemukan: {len(matches_panel)} dokumen cocok\n"
        + "=" * 50 + "\n\n"
        + "\n\n".join(matches_panel)
    )
    return (f"Ditemukan {len(matches_panel)} dokumen yang memuat '{kata_kunci}'.",
            panel_text, matched_paths)


def _open_path(path: str) -> bool:
    """Buka satu berkas di aplikasi bawaannya (Windows: startfile)."""
    try:
        if os.name == "nt":
            os.startfile(path)          # type: ignore[attr-defined]
        else:
            opener = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([opener, path],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"[CariDokumen] open {path}: {e}")
        return False


def _followup_text(followup: str, paths: list[str], player) -> str:
    """Tindak lanjut hasil: buka berkasnya, atau kumpulkan path lengkapnya."""
    if not paths:
        return ""
    if followup == "collect":
        daftar = "\n".join(paths)
        if player is not None:
            try:
                player.write_log(f"SYS: [CariDokumen] {len(paths)} path lengkap dikumpulkan.")
            except Exception:
                pass
        return f"\n\nDAFTAR PATH LENGKAP ({len(paths)}):\n{daftar}"
    if followup == "open":
        target = paths[:8]
        opened = sum(1 for p in target if _open_path(p))
        if player is not None:
            try:
                player.write_log(
                    f"SYS: [CariDokumen] {opened}/{len(target)} berkas dibuka.")
            except Exception:
                pass
        return (f"\n\n{opened} dari {len(target)} berkas dibuka di aplikasi bawaannya."
                + ("" if opened == len(target) else " Sisanya gagal dibuka."))
    return ""


def _search_worker(
    kata_kunci: str,
    target_path: str,
    ekstensi: str,
    maks_hasil: int,
    player,
    session_memory,
    followup: str = "none",
) -> None:
    hud_title = f"DOKUMEN — {kata_kunci[:32]}"
    try:
        summary, panel_text, paths = _search_files(
            kata_kunci=kata_kunci,
            target_path=target_path,
            ekstensi=ekstensi,
            maks_hasil=maks_hasil,
            player=player,
        )
        extra = _followup_text(followup, paths, player)
        panel_text = (panel_text or summary) + extra
        if player is not None:
            try:
                player.write_log(f"SYS: [CariDokumen] {summary}")
                player.show_content(hud_title, panel_text)
            except Exception:
                pass
        if isinstance(session_memory, dict) and panel_text:
            session_memory["last_doc_search"] = panel_text[:3000]
    except Exception as e:
        if player is not None:
            try:
                player.show_content(hud_title, f"Gagal mencari isi dokumen: {e}")
                player.write_log(f"SYS: [CariDokumen] Error: {e}")
            except Exception:
                pass


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        params = parameters or {}
        kata_kunci = str(params.get("kata_kunci", "")).strip()
        target_path = str(params.get("folder", "")).strip()
        ekstensi = str(params.get("ekstensi", "")).strip()
        maks_hasil = params.get("maks_hasil", 5)
        followup = str(params.get("followup", "none") or "none").strip().lower()
        if followup not in ("none", "open", "collect"):
            followup = "none"

        if not kata_kunci:
            return "Kata kunci pencarian dokumen belum disebutkan."

        if not target_path and player is not None:
            loaded = getattr(player, "current_file", None)
            if loaded:
                target_path = str(loaded).strip()

        sumber = Path(target_path).name if target_path else "Data Owncloud"
        if player is not None:
            try:
                player.write_log(f"SYS: Mencari '{kata_kunci}' di [{sumber}]...")
            except Exception:
                pass

        worker = threading.Thread(
            target=_search_worker,
            args=(kata_kunci, target_path, ekstensi, maks_hasil, player,
                  session_memory, followup),
            daemon=True,
            name="doc-content-search",
        )
        worker.start()

        tindak = {"open": " Berkas yang cocok langsung dibuka di aplikasi bawaannya.",
                  "collect": " Daftar path lengkap dikumpulkan di panel."}.get(followup, "")
        return (
            f"Pencarian kata kunci '{kata_kunci}' di {sumber} sedang berjalan di latar belakang. "
            "Daftar berkas dan cuplikan isinya akan segera muncul di layar HUD." + tindak
        )
    except Exception as e:
        return f"Gagal memulai pencarian isi dokumen: {e}"