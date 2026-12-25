from __future__ import annotations

import base64
import json
import mimetypes
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from memory.config_manager import get_plugin_config

DEFAULT_WEBAPP_URL = "https://script.google.com/macros/s/AKfycbybRa7wqYMWbkp2HKH7xt6D17_uD0bQGS0d2cOmtSd6B_TpE1k8hGM5rvNCOEDUtaqF/exec"

PLUGIN = {
    "name": "drive_link_manager",
    "description": (
        "Upload multiple local files or entire local directories (including all nested subfolders "
        "with preserved folder structure) to a specific Google Drive folder link, optionally organize "
        "into subfolders based on criteria, and search files recursively across all subfolders inside "
        "a given Google Drive link.\n"
        "Supported actions:\n"
        "- 'upload_batch': upload one or multiple files or entire local folders recursively "
        "to a target Google Drive folder URL. By default ('preserve_structure'), keeps the exact "
        "local folder & subfolder hierarchy. Also supports 'none' (flat), 'extension' (PDF, DOCX, etc.), "
        "'date' (YYYY-MM), or 'custom' (explicit nested folder path).\n"
        "- 'search_link': search files inside a Google Drive folder URL and all its subfolders."
    ),
    "behavior": "NON_BLOCKING",
    "scheduling": "WHEN_IDLE",
    "tier": "core",
    "brief": "Batch upload local folders/subfolders with preserved structure, organize, and search in a Google Drive link.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "Action to perform: upload_batch | search_link",
            },
            "drive_url": {
                "type": "STRING",
                "description": "Full Google Drive folder URL (e.g., https://drive.google.com/drive/folders/...).",
            },
            "local_paths": {
                "type": "ARRAY",
                "items": {"type": "STRING"},
                "description": "List of local file paths or local folder paths to upload recursively.",
            },
            "organize_by": {
                "type": "STRING",
                "description": (
                    "Folder organization mode: "
                    "'preserve_structure' (default when uploading a folder — mirrors exact local folder & subfolder tree), "
                    "'none' (flat into root link), 'extension' (PDF, DOCX, JPG, etc.), "
                    "'date' (YYYY-MM), or 'custom' (uses custom_subfolders)."
                ),
            },
            "custom_subfolders": {
                "type": "ARRAY",
                "items": {"type": "STRING"},
                "description": "Explicit nested subfolder names when organize_by='custom' (e.g. ['2026', 'Keuangan']).",
            },
            "include_root_folder_name": {
                "type": "BOOLEAN",
                "description": (
                    "When uploading a local folder with preserve_structure, if True (default), "
                    "creates the top local folder name in Drive first before its subfolders."
                ),
            },
            "query": {
                "type": "STRING",
                "description": "Filename keyword to search when action='search_link' (leave empty to list all).",
            },
        },
        "required": ["action", "drive_url"],
    },
}

PLUGIN_SETTINGS = {
    "namespace": "drive_link_manager",
    "title": "Google Drive Link & Batch Organizer",
    "fields": [
        {
            "key": "webapp_url",
            "label": "Google Apps Script Web App URL (/exec)",
            "type": "text",
            "default": DEFAULT_WEBAPP_URL,
        },
        {
            "key": "default_drive_url",
            "label": "Link Folder Google Drive Default (Opsional)",
            "type": "text",
            "default": "",
        },
    ],
}


def _get_webapp_url() -> str:
    cfg = get_plugin_config("drive_link_manager")
    url = str(cfg.get("webapp_url") or DEFAULT_WEBAPP_URL).strip()
    if not url:
        raise ValueError(
            "Web App URL belum diatur. Buka ATUR → Pengaturan Plugin "
            "dan masukkan URL Google Apps Script (/exec)."
        )
    # Fallback aman: hanya terima URL yang terlihat seperti https://.../exec
    # agar konfigurasi yang salah tidak diam-diam mengirim data ke tempat lain.
    low = url.lower()
    if not (low.startswith("https://") and "/exec" in low):
        raise ValueError(
            f"Web App URL tidak valid (harus https://.../exec): {url[:80]}…"
        )
    return url


def _send_to_gas(payload: dict[str, Any], timeout: float = 25.0) -> dict[str, Any]:
    url = _get_webapp_url()
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "LatoelNexus/1.0",
            "Accept": "application/json, text/plain, */*",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
    except urllib.error.HTTPError as e:
        raise RuntimeError(
            f"Endpoint Google Apps Script menolak permintaan (HTTP {e.code}). "
            "Pastikan Web App sudah di-deploy dengan akses 'Anyone' (Siapa saja)."
        ) from e
    except urllib.error.URLError as e:
        raise RuntimeError(
            f"Tidak bisa menghubungi Google Apps Script ({e.reason}). Periksa koneksi internet atau URL /exec."
        ) from e
    except TimeoutError as e:
        raise RuntimeError(
            "Koneksi ke Google Apps Script terlalu lama (timeout). "
            "Coba persempit pencarian atau periksa apakah Web App masih aktif."
        ) from e

    if not raw:
        raise RuntimeError("Google Apps Script mengembalikan respons kosong.")
    low = raw.lower()
    if low.startswith("<!doctype") or low.startswith("<html"):
        raise RuntimeError(
            "Google Apps Script mengembalikan halaman HTML (kemungkinan minta login Google atau URL /exec salah). "
            "Pastikan deployment Web App diset 'Execute as: Me' dan 'Who has access: Anyone'."
        )
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"Respons Google Apps Script bukan JSON valid: {raw[:140]}"
        ) from e


def _collect_local_items(
    paths: list[str], include_root_folder_name: bool = True
) -> list[tuple[Path, list[str]]]:
    """
    Mengembalikan daftar tuple: (file_path, relative_subfolder_parts)
    Menelusuri seluruh folder dan subfolder secara rekursif (rglob).
    """
    collected: list[tuple[Path, list[str]]] = []
    for raw_p in paths:
        p = Path(raw_p).expanduser().resolve()
        if p.is_file():
            collected.append((p, []))
        elif p.is_dir():
            for item in sorted(p.rglob("*")):
                if item.is_file():
                    rel_parent = item.parent.relative_to(p)
                    rel_parts = list(rel_parent.parts) if str(rel_parent) != "." else []
                    if include_root_folder_name:
                        rel_parts = [p.name] + rel_parts
                    collected.append((item, rel_parts))
    return collected


def _determine_subfolders(
    file_path: Path,
    relative_parts: list[str],
    organize_by: str,
    custom_subfolders: list[str],
) -> list[str]:
    mode = organize_by.strip().lower()
    if mode in ("", "preserve_structure", "structure", "tree"):
        return relative_parts
    elif mode == "extension":
        ext = file_path.suffix.lstrip(".").upper() or "LAINNYA"
        return [ext]
    elif mode == "date":
        mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
        return [mtime.strftime("%Y-%m")]
    elif mode == "custom":
        base = [str(s).strip() for s in custom_subfolders if str(s).strip()]
        return base + relative_parts
    return []


def _upload_batch(
    drive_url: str,
    local_paths: list[str],
    organize_by: str = "preserve_structure",
    custom_subfolders: list[str] | None = None,
    include_root_folder_name: bool = True,
) -> str:
    items = _collect_local_items(local_paths, include_root_folder_name=include_root_folder_name)
    if not items:
        return "Gagal: tidak ada file lokal valid yang ditemukan dari path atau folder yang diberikan."

    custom_list = custom_subfolders or []
    success_logs = []
    error_logs = []

    for f, rel_parts in items:
        if f.stat().st_size > 35 * 1024 * 1024:
            error_logs.append(f"- {f.name}: Melewati batas ukuran 35 MB.")
            continue

        subfolders = _determine_subfolders(f, rel_parts, organize_by, custom_list)
        mime_type, _ = mimetypes.guess_type(str(f))
        b64_data = base64.b64encode(f.read_bytes()).decode("ascii")

        payload = {
            "action": "upload",
            "folder_url": drive_url,
            "file_name": f.name,
            "mime_type": mime_type or "application/octet-stream",
            "file_base64": b64_data,
            "subfolders": subfolders,
        }

        res = _send_to_gas(payload)
        if res.get("status") == "success":
            dest = "/".join(subfolders) if subfolders else "Root Link"
            success_logs.append(f"- {dest}/{f.name}")
        else:
            error_logs.append(f"- {f.name}: {res.get('message', 'Gagal upload')}")

    summary = [f"Selesai mengunggah {len(success_logs)} dari {len(items)} file ke Google Drive:"]
    summary.extend(success_logs)
    if error_logs:
        summary.append("\nGagal / Dilewati:")
        summary.extend(error_logs)
    return "\n".join(summary)


def _search_link(drive_url: str, query: str = "") -> str:
    payload = {
        "action": "search",
        "folder_url": drive_url,
        "query": query.strip(),
    }
    res = _send_to_gas(payload)
    if res.get("status") != "success":
        return f"Gagal mencari di Google Drive: {res.get('message')}"

    files = res.get("files", [])
    if not files:
        return (
            f"Tidak ditemukan file dengan kata kunci '{query}' di dalam folder maupun subfolder link tersebut."
            if query
            else "Folder dan subfolder pada link tersebut kosong."
        )

    lines = [f"Ditemukan {res.get('total', len(files))} file (menampilkan {len(files)} teratas):"]
    for item in files:
        lines.append(f"- {item['path']} (Diubah: {item['updated']}) | Link: {item['url']}")
    return "\n".join(lines)


def run(parameters: dict[str, Any], player=None, session_memory=None) -> str:
    params = parameters or {}
    action = str(params.get("action") or "").strip().lower()

    cfg = get_plugin_config("drive_link_manager")
    drive_url = str(params.get("drive_url") or cfg.get("default_drive_url") or "").strip()
    if not drive_url:
        return "Gagal: link folder Google Drive ('drive_url') wajib diberikan."

    low_url = drive_url.lower()
    if any(p in low_url for p in ("/file/d/", "docs.google.com/document", "docs.google.com/spreadsheets", "docs.google.com/presentation")):
        return (
            "Link yang diberikan adalah link FILE tunggal (bukan folder). "
            "Plugin drive_link_manager saat ini hanya mendukung link FOLDER Google Drive "
            "(format: https://drive.google.com/drive/folders/...). "
            "Jika ingin membaca isi file, silakan lampirkan file tersebut atau gunakan link foldernya."
        )

    try:
        if action == "upload_batch":
            local_paths = params.get("local_paths") or []
            if isinstance(local_paths, str):
                local_paths = [local_paths]
            include_root = params.get("include_root_folder_name")
            if include_root is None:
                include_root = True
            return _upload_batch(
                drive_url=drive_url,
                local_paths=local_paths,
                organize_by=str(params.get("organize_by") or "preserve_structure"),
                custom_subfolders=params.get("custom_subfolders") or [],
                include_root_folder_name=bool(include_root),
            )
        elif action == "search_link":
            return _search_link(
                drive_url=drive_url,
                query=str(params.get("query") or ""),
            )
        return f"Action '{action}' tidak dikenali. Gunakan 'upload_batch' atau 'search_link'."
    except Exception as e:
        return f"Drive Link Manager error: {e}"