"""
Plugin JARVIS: Generator Dokumen Laporan Word (.docx)
Simpan di: plugins/buat_laporan_word.py
"""

from datetime import datetime
from pathlib import Path

PLUGIN = {
    "name": "buat_laporan_word",
    "description": (
        "Membuat dan menyimpan file dokumen Microsoft Word (.docx) resmi lengkap dengan kop "
        "Dinas Pendidikan dan Kebudayaan Kabupaten Probolinggo, judul laporan, ringkasan, dan poin-poin isi. "
        "Gunakan tool ini saat pengguna meminta dibuatkan file Word, draf laporan .docx, atau dokumen resmi."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "judul_laporan": {
                "type": "STRING",
                "description": "Judul utama dokumen laporan.",
            },
            "isi_ringkasan": {
                "type": "STRING",
                "description": "Paragraf ringkasan eksekutif atau isi utama laporan.",
            },
            "poin_laporan": {
                "type": "ARRAY",
                "items": {"type": "STRING"},
                "description": "Daftar poin rincian hasil kegiatan atau tindak lanjut.",
            },
            "output_dir": {
                "type": "STRING",
                "description": "Folder tujuan penyimpanan file .docx, misal Documents\\LatoelNexus",
            },
        },
        "required": ["judul_laporan", "isi_ringkasan", "output_dir"],
    },
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    if not isinstance(parameters, dict):
        return "Parameter laporan tidak valid."
    judul_laporan = str(parameters.get("judul_laporan") or "Laporan Kegiatan").strip()
    isi_ringkasan = str(parameters.get("isi_ringkasan") or "").strip()
    poin_laporan = parameters.get("poin_laporan") or []
    output_dir = str(parameters.get("output_dir") or ".").strip()

    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Pt
    except ImportError:
        return "Library python-docx belum terpasang. Jalankan pip install python-docx di terminal."

    default_dir = Path.home() / "Documents" / "LatoelNexus"
    blocked_prefixes = (r"c:\windows", r"c:\program files", r"c:\program files (x86)", r"c:\system volume information")

    try:
        raw_dir = output_dir.strip()
        if not raw_dir or raw_dir == ".":
            tujuan = default_dir
        elif ".." in Path(raw_dir).parts:
            return "Path output_dir tidak diizinkan karena mengandung '..'."
        else:
            tujuan = Path(raw_dir).resolve()
            tujuan_low = str(tujuan).lower()
            if any(tujuan_low == p or tujuan_low.startswith(p + "\\") for p in blocked_prefixes):
                return f"Folder sistem tidak diizinkan untuk penyimpanan laporan: {tujuan}"
        tujuan.mkdir(parents=True, exist_ok=True)

        doc = Document()

        kop = doc.add_paragraph()
        kop.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_kop = kop.add_run(
            "PEMERINTAH KABUPATEN PROBOLINGGO\n"
            "DINAS PENDIDIKAN DAN KEBUDAYAAN\n"
        )
        run_kop.bold = True
        run_kop.font.size = Pt(12)

        judul = doc.add_heading(judul_laporan, level=1)
        judul.alignment = WD_ALIGN_PARAGRAPH.CENTER

        tgl = doc.add_paragraph(f"Tanggal Dokumen: {datetime.now().strftime('%d %B %Y')}")
        tgl.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        doc.add_heading("I. Ringkasan Eksekutif", level=2)
        doc.add_paragraph(isi_ringkasan)

        if poin_laporan:
            doc.add_heading("II. Rincian Capaian & Tindak Lanjut", level=2)
            for poin in poin_laporan:
                doc.add_paragraph(str(poin), style="List Bullet")

        nama_aman = "".join(c if c.isalnum() or c in (" ", "_", "-") else "_" for c in judul_laporan)
        nama_aman = nama_aman.strip().replace(" ", "_")[:60].strip("_") or "Laporan_Kegiatan"
        nama_file = f"{nama_aman}_{datetime.now().strftime('%Y%m%d_%H%M')}.docx"
        file_path = tujuan / nama_file
        doc.save(str(file_path))

        hasil = f"Laporan Word berhasil dibuat dan disimpan di: {file_path}"
        if player:
            try:
                player.write_log(f"LATOEL NEXUS: {hasil}")
            except Exception:
                pass
        return hasil

    except Exception as e:
        return f"Gagal membuat file laporan Word: {e}"