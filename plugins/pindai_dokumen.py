"""
Plugin JARVIS: Pemindai Direktori Dokumen Lokal (Visual HUD + Ringkasan Suara Singkat)
Simpan di: plugins/pindai_dokumen.py
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

PLUGIN = {
    "name": "pindai_dokumen",
    "description": (
        "Memindai folder lokal di komputer Windows untuk melihat daftar file dokumen "
        "(.docx, .xlsx, .pdf, gambar, atau semua file) beserta ukuran, jumlah total, dan waktu "
        "modifikasinya, lalu menampilkan daftar lengkapnya ke layar HUD. "
        "Gunakan tool ini saat pengguna meminta scan, cek isi folder, atau mencari nama file "
        "di drive lokal seperti folder Documents atau folder proyek pengguna. JANGAN gunakan web_search atau research untuk folder lokal."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "folder_path": {
                "type": "STRING",
                "description": "Path lengkap folder lokal yang akan dipindai, misal C:\\Users\\Nama\\Documents",
            },
            "ekstensi": {
                "type": "STRING",
                "description": "Filter ekstensi file seperti .docx, .xlsx, .pdf, atau kosongkan untuk semua file.",
            },
            "nama_file": {
                "type": "STRING",
                "description": "Filter kata kunci nama file tertentu (opsional, kosongkan untuk semua file).",
            },
        },
        "required": ["folder_path"],
    },
}


def _format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        params = parameters or {}
        folder_path = str(params.get("folder_path", "")).strip()
        ekstensi = str(params.get("ekstensi", "")).strip().lower()
        nama_filter = str(params.get("nama_file", "")).strip().lower()

        if not folder_path and player is not None:
            loaded = getattr(player, "current_file", None)
            if loaded:
                p_loaded = Path(str(loaded).strip())
                folder_path = str(p_loaded if p_loaded.is_dir() else p_loaded.parent)

        if not folder_path:
            return "Path folder belum disebutkan."

        target = Path(folder_path)
        if not target.exists() or not target.is_dir():
            return f"Direktori tidak ditemukan di komputer: {folder_path}"

        ext_filter = ""
        if ekstensi and ekstensi not in ("semua", "*", "all"):
            ext_filter = ekstensi if ekstensi.startswith(".") else f".{ekstensi}"

        daftar_file: list[tuple[float, str]] = []
        total_bytes = 0

        for root, dirs, files in os.walk(target):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for fname in files:
                if fname.startswith("~$") or fname.startswith("."):
                    continue
                item = Path(root) / fname
                if ext_filter and item.suffix.lower() != ext_filter:
                    continue
                if nama_filter and nama_filter not in fname.lower():
                    continue
                try:
                    st = item.stat()
                except OSError:
                    continue

                total_bytes += st.st_size
                waktu = datetime.fromtimestamp(st.st_mtime).strftime("%d-%m-%Y %H:%M")
                rel_path = item.relative_to(target)
                baris = f"{rel_path}  |  {_format_size(st.st_size)}  |  {waktu}"
                daftar_file.append((st.st_mtime, baris))

        # Urutkan dari file yang paling baru diubah
        daftar_file.sort(key=lambda x: x[0], reverse=True)
        total = len(daftar_file)

        if total == 0:
            ket_filter = f" (filter: {ext_filter or nama_filter})" if (ext_filter or nama_filter) else ""
            msg = f"Tidak ditemukan file yang cocok di {folder_path}{ket_filter}."
            if player is not None:
                try:
                    player.write_log(f"SYS: [PindaiDokumen] {msg}")
                except Exception:
                    pass
            return msg

        max_hud = 150
        baris_hud = [f"{idx}. {line}" for idx, (_, line) in enumerate(daftar_file[:max_hud], 1)]
        sisa_hud = f"\n\n...dan {total - max_hud} file lainnya." if total > max_hud else ""

        panel_text = (
            f"Folder     : {target}\n"
            f"Total File : {total} berkas ({_format_size(total_bytes)})\n"
            f"Filter     : {ext_filter or 'Semua ekstensi'}"
            + (f" | Nama: '{nama_filter}'" if nama_filter else "")
            + f"\nUrutan     : Terbaru diubah lebih dulu\n"
            + "─" * 52 + "\n\n"
            + "\n".join(baris_hud)
            + sisa_hud
        )

        if player is not None:
            try:
                player.write_log(f"SYS: [PindaiDokumen] Ditemukan {total} file di {target.name}.")
                player.show_content(f"FOLDER — {target.name[:32]}", panel_text)
            except Exception:
                pass

        if isinstance(session_memory, dict):
            session_memory["last_folder_scan"] = panel_text[:3000]

        contoh_3 = ", ".join(line.split("  |  ")[0] for _, line in daftar_file[:3])
        return (
            f"Ditemukan {total} file dengan total ukuran {_format_size(total_bytes)} di {target.name}. "
            f"File terbaru antara lain: {contoh_3}. Daftar lengkapnya sudah ditampilkan di layar HUD."
        )

    except Exception as e:
        return f"Gagal memindai folder {folder_path}: {e}"