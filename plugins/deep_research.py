from __future__ import annotations

import json
import re
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from memory.config_manager import get_plugin_config

DEFAULT_REPORT_DIR = str(Path.home() / "Documents" / "LatoelNexus")

PLUGIN = {
    "name": "deep_research",
    "description": (
        "Melakukan riset mendalam (Deep Research) multi-tahap secara otomatis di latar belakang: "
        "memecah topik menjadi beberapa sub-pertanyaan, mencari berbagai sumber di internet, membaca "
        "isi halaman web secara paralel, mengekstrak fakta/angka kunci (Extract-First), menyusun "
        "laporan analisis terstruktur dengan penanda celah data, serta menjalankan audit angka & "
        "ulasan kritis otomatis sebelum menyimpannya ke Microsoft Word (.docx) dan menampilkannya "
        "ke layar HUD. Gunakan tool ini ketika pengguna meminta riset mendalam, kajian komprehensif, "
        "perbandingan regulasi/teknologi, atau investigasi topik."
    ),
    "behavior": "NON_BLOCKING",
    "scheduling": "WHEN_IDLE",
    "tier": "core",
    "brief": "Riset mendalam multi-tahap (ekstrak fakta, audit angka & QA) ke Word (.docx).",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "topik": {
                "type": "STRING",
                "description": "Topik utama atau pertanyaan riset mendalam yang ingin dikaji.",
            },
            "kedalaman": {
                "type": "STRING",
                "description": "Tingkat kedalaman riset: 'cepat' (3 sub-kueri) atau 'mendalam' (5 sub-kueri). Default: 'mendalam'.",
            },
            "bahasa": {
                "type": "STRING",
                "description": "Bahasa penulisan laporan akhir (default: 'Bahasa Indonesia').",
            },
            "folder": {
                "type": "STRING",
                "description": "Opsional: path folder tujuan penyimpanan laporan (jika pengguna memilih folder lewat tombol + di sebelah chat atau menyebutkannya).",
            },
        },
        "required": ["topik"],
    },
}

PLUGIN_SETTINGS = {
    "namespace": "deep_research",
    "title": "Deep Research Engine (Word Output)",
    "fields": [
        {
            "key": "report_dir",
            "label": "Folder Penyimpanan Laporan Riset (.docx)",
            "type": "folder",
            "default": DEFAULT_REPORT_DIR,
        },
        {
            "key": "confirm_folder",
            "label": "Konfirmasi & Pilih Folder di Sebelah Chat Dulu",
            "type": "toggle",
            "default": False,
        },
        {
            "key": "auto_upload_drive",
            "label": "Otomatis Unggah Laporan (.docx) ke Google Drive",
            "type": "toggle",
            "default": False,
        },
        {
            "key": "drive_folder_url",
            "label": "Link Folder Google Drive Khusus Riset (kosong = ikut Drive Link Manager)",
            "type": "text",
            "default": "",
            "placeholder": "https://drive.google.com/drive/folders/...",
        },
        {
            "key": "model_name",
            "label": "Model Gemini Teks Utama / Cadangan Laporan",
            "type": "text",
            "default": "gemini-2.5-flash",
        },
    ],
}


def _generate_text(prompt: str, smart: bool = False, fallback_model: str = "gemini-2.5-flash") -> str:
    """Gunakan model REST teks panjang (lewati model suara LIVE & timeout 10 detik) agar laporan tidak terpotong."""
    timeout_ms = 90_000 if smart else 60_000
    max_tokens = 8192 if smart else 4096
    preferred = str(fallback_model or "").strip()

    try:
        from google.genai import types
        from core import gemini

        key = gemini.api_key()
        if key:
            tier = gemini.SMART if smart else gemini.FAST
            raw_ladder = [m for m in gemini._LADDERS.get(tier, ()) if m != gemini.LIVE]
            if preferred:
                raw_ladder = [preferred] + [m for m in raw_ladder if m != preferred]
            tried = gemini.usable_rungs(raw_ladder)
            cl = gemini.client(timeout_ms=timeout_ms, key=key)
            cfg = types.GenerateContentConfig(max_output_tokens=max_tokens)
            for model_name in tried:
                try:
                    resp = cl.models.generate_content(model=model_name, contents=prompt, config=cfg)
                    txt = (getattr(resp, "text", None) or "").strip()
                    if txt:
                        return txt
                except Exception as e:
                    msg = str(e)
                    if gemini.is_key_error(msg):
                        break
                    if gemini.is_quota_error(msg):
                        gemini._cool(model_name)
                    elif gemini.is_gone_error(msg):
                        gemini._cool(model_name, gemini._GONE_SECONDS)
                    elif gemini.is_unavailable_error(msg):
                        gemini._cool(model_name, gemini._UNAVAILABLE_SECONDS)
    except Exception:
        pass

    from google import genai
    from google.genai import types
    from memory.config_manager import get_gemini_key

    api_key = get_gemini_key()
    if not api_key:
        raise RuntimeError("gemini_api_key belum diisi di config/api_keys.json")
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=timeout_ms))
    resp = client.models.generate_content(
        model=fallback_model,
        contents=prompt,
        config=types.GenerateContentConfig(max_output_tokens=max_tokens),
    )
    return (resp.text or "").strip()


def _plan_queries(model: str, topik: str, count: int, bahasa: str) -> list[str]:
    prompt = (
        f"Anda adalah perencana riset senior. Pecah topik riset berikut menjadi tepat {count} "
        f"kueri pencarian mesin pencari (Google/DuckDuckGo) yang berbeda sudut pandangnya, spesifik, "
        f"dan faktual untuk mengumpulkan data lengkap.\n"
        f"Topik: {topik}\n"
        f"Bahasa target laporan: {bahasa}\n\n"
        f"Keluarkan HANYA daftar kueri, satu per baris, tanpa nomor dan tanpa penjelasan tambahan."
    )
    raw = _generate_text(prompt, smart=False, fallback_model=model)
    lines = [
        re.sub(r"^[\d\-\.\*\s]+", "", ln).strip()
        for ln in raw.splitlines()
        if ln.strip()
    ]
    queries = [q for q in lines if len(q) > 4][:count]
    return queries or [topik]


def _web_search(query: str, max_results: int = 4) -> list[dict]:
    # Utama: actions.web_search.search_results — sudah menormalisasi kueri,
    # retry ringan saat gagal/ kosong, fallback kueri lebih ringkas, lalu
    # Wikipedia. Jalur DDGS langsung di bawah hanya cadangan terakhir.
    try:
        from actions.web_search import search_results
        rows = search_results(query, max_results=max_results)
        if rows:
            return rows
    except Exception:
        pass

    results = []
    try:
        from ddgs import DDGS
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })
        return results
    except ImportError:
        pass

    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })
    except Exception:
        pass
    return results


def _fetch_page_text(url: str, max_chars: int = 12000) -> str:
    if not url or not url.startswith("http"):
        return ""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
                )
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            ctype = resp.headers.get("Content-Type", "")
            if "text/html" not in ctype and "text/plain" not in ctype:
                return ""
            raw = resp.read(450_000).decode("utf-8", errors="ignore")

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(raw, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
                tag.decompose()
            text = " ".join(soup.get_text(separator=" ").split())
        except ImportError:
            clean = re.sub(r"<(script|style).*?>.*?</\1>", " ", raw, flags=re.S | re.I)
            clean = re.sub(r"<[^>]+>", " ", clean)
            text = " ".join(clean.split())

        return text[:max_chars]
    except Exception:
        return ""


def _fetch_all_parallel(items: list[dict], progress_cb=None) -> list[str]:
    """Mengunduh & mengekstrak seluruh halaman web secara paralel (4x lebih cepat)."""
    extracted: dict[int, str] = {}
    total = len(items)
    done_count = 0

    def _task(idx: int, item: dict) -> tuple[int, str]:
        page_text = _fetch_page_text(item["url"])
        body = page_text if len(page_text) > 200 else item["snippet"]
        block = (
            f"[SUMBER {idx}]\n"
            f"Judul: {item['title']}\n"
            f"URL: {item['url']}\n"
            f"Isi Ekstrak:\n{body}\n"
        )
        return idx, block

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_task, i, it) for i, it in enumerate(items, 1)]
        for fut in as_completed(futures):
            done_count += 1
            try:
                idx, block = fut.result()
                extracted[idx] = block
            except Exception:
                pass
            if callable(progress_cb) and (done_count == total or done_count % 2 == 0):
                try:
                    progress_cb(f"Membaca halaman web ({done_count}/{total})...")
                except Exception:
                    pass

    return [extracted[i] for i in sorted(extracted)]


def _add_formatted_runs(paragraph, text: str) -> None:
    tokens = re.split(r"(\*\*.*?\*\*|\*[^\*]+?\*)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            run = paragraph.add_run(tok[2:-2])
            run.bold = True
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            run = paragraph.add_run(tok[1:-1])
            run.italic = True
        else:
            paragraph.add_run(tok)


def _save_to_docx(out_path: Path, topik: str, report_md: str, sources_count: int) -> None:
    import docx
    from docx.shared import Inches, Pt, RGBColor

    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.9)
        section.bottom_margin = Inches(0.9)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(33, 37, 41)

    title_p = doc.add_heading(f"LAPORAN DEEP RESEARCH: {topik.upper()}", level=0)
    for r in title_p.runs:
        r.font.color.rgb = RGBColor(13, 71, 161)

    meta_p = doc.add_paragraph()
    meta_run = meta_p.add_run(
        f"Tanggal Penyusunan: {datetime.now().strftime('%d %B %Y, %H:%M WIB')}  |  "
        f"Jumlah Sumber Dianalisis: {sources_count} referensi"
    )
    meta_run.italic = True
    meta_run.font.size = Pt(9.5)
    meta_run.font.color.rgb = RGBColor(100, 110, 120)

    doc.add_paragraph("_" * 72)

    for raw_line in report_md.splitlines():
        line = raw_line.strip()
        if not line or line in ("---", "***", "==="):
            continue

        if line.startswith("### "):
            h = doc.add_heading(line[4:].strip(), level=3)
            for r in h.runs:
                r.font.color.rgb = RGBColor(25, 118, 210)
        elif line.startswith("## "):
            h = doc.add_heading(line[3:].strip(), level=2)
            for r in h.runs:
                r.font.color.rgb = RGBColor(13, 71, 161)
        elif line.startswith("# "):
            h = doc.add_heading(line[2:].strip(), level=1)
            for r in h.runs:
                r.font.color.rgb = RGBColor(13, 71, 161)
        elif re.match(r"^[\-\*\•]\s+", line):
            clean_item = re.sub(r"^[\-\*\•]\s+", "", line)
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(3)
            _add_formatted_runs(p, clean_item)
        elif re.match(r"^\d+[\.\)]\s+", line):
            clean_item = re.sub(r"^\d+[\.\)]\s+", "", line)
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.space_after = Pt(3)
            _add_formatted_runs(p, clean_item)
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            _add_formatted_runs(p, line)

    doc.save(str(out_path))


def _extract_evidence_sheet(model: str, topik: str, corpus_blocks: list[str], bahasa: str) -> str:
    """Tahap Extract-First: kumpulkan fakta, angka, tanggal, kutipan, & konflik sebelum menulis draf."""
    prompt = (
        f"Anda adalah analis verifikasi data riset. Tugas Anda mengekstrak LEMBAR BUKTI (Evidence Sheet) "
        f"secara ketat dalam **{bahasa}** hanya dari sumber di bawah ini.\n\n"
        f"**TOPIK RISET:** {topik}\n\n"
        f"**PRINSIP WAJIB (A gap is safer than a guess):**\n"
        f"- Jangan mengarang angka, tahun, kutipan, nama lembaga, atau URL yang tidak tertulis di sumber.\n"
        f"- Salin angka, persentase, nominal, tanggal, dan metrik persis seperti yang tercantum di sumber.\n"
        f"- Jika dua sumber menampilkan angka atau klaim yang bertabrakan, catat keduanya secara eksplisit.\n"
        f"- Jika data penting tidak ditemukan di sumber mana pun, tulis di bagian celah data sebagai [DATA: keterangan].\n\n"
        f"**FORMAT KELUARAN (daftar poin ringkas, tanpa tabel Markdown):**\n"
        f"### Fakta & Temuan Kunci\n"
        f"- [1] Fakta/temuan spesifik beserta konteks waktunya\n"
        f"### Angka, Tanggal & Metrik Terverifikasi\n"
        f"- [1] Angka/persentase/tanggal persis — keterangan singkat\n"
        f"### Sudut Pandang Pembanding / Konflik Antar Sumber\n"
        f"- Perbedaan data atau argumen antar sumber (cantumkan nomor sumbernya), atau tulis 'Tidak ditemukan konflik mencolok'.\n"
        f"### Celah Data yang Belum Terjawab\n"
        f"- [DATA: aspek yang belum tercakup atau belum terverifikasi di sumber]\n\n"
        f"**DATA SUMBER:**\n\n"
        + "\n---\n".join(corpus_blocks)
    )
    return _generate_text(prompt, smart=False, fallback_model=model)


def _audit_and_refine_report(
    model: str,
    topik: str,
    draft_md: str,
    evidence_sheet: str,
    corpus_blocks: list[str],
    bahasa: str,
) -> str:
    """Tahap numbers-audit + peer-reviewer: verifikasi angka, klaim vs bukti, & rapikan draf akhir."""
    prompt = (
        f"Anda adalah editor pemeriksa fakta (Numbers Audit & Peer Reviewer). Periksa dan sempurnakan "
        f"draf laporan Deep Research berikut dalam **{bahasa}** sebelum diterbitkan.\n\n"
        f"**TOPIK RISET:** {topik}\n\n"
        f"**DAFTAR PERIKSA AUDIT (WAJIB):**\n"
        f"1. **Audit Angka (Numbers Audit):** Cocokkan setiap angka, persentase, nominal, tahun, dan metrik "
        f"di draf terhadap Lembar Bukti & Data Sumber. Hapus atau koreksi angka yang meleset/salah pembulatan. "
        f"Jika suatu angka tidak ada di sumber, ganti dengan penanda `[DATA: perlu verifikasi]` atau hapus klaimnya.\n"
        f"2. **Klaim vs Bukti (Peer Review):** Lunakkan klaim yang terlalu absolut/berlebihan jika hanya didukung "
        f"satu sumber atau konteks terbatas. Pastikan argumen pembanding dan konflik antar sumber dijelaskan seimbang.\n"
        f"3. **Anti-Halusinasi Sitasi:** Pastikan setiap sitasi `[1]`, `[2]`, dst. benar-benar sesuai dengan isi sumber "
        f"tersebut. Tandai klaim penting yang belum bersumber dengan `[CITE: topik]`.\n"
        f"4. **Kebersihan Bahasa:** Hapus kalimat basa-basi khas AI dan pengulangan, tetapi **JANGAN meringkas, "
        f"memotong, atau memendekkan isi pembahasan**. Pertahankan seluruh kedalaman analisis, sub-bab, contoh, "
        f"dan detail faktual dari draf; Anda justru boleh memperjelas/memperluas bagian yang masih tipis jika didukung sumber.\n"
        f"5. **Format:** Pertahankan heading Markdown (`## `, `### `), paragraf naratif utuh, dan daftar poin (`- ` atau `1. `). "
        f"Jangan gunakan tabel Markdown. Jangan menghapus `## Daftar Referensi`.\n"
        f"6. **Catatan Audit:** Tambahkan sub-bagian singkat `## Catatan Audit Kualitas` tepat sebelum "
        f"`## Daftar Referensi` berisi: status konsistensi angka, konflik sumber yang ditemukan, dan keterbatasan utama data.\n\n"
        f"Keluarkan HANYA laporan akhir yang sudah diperbaiki secara utuh (tanpa pengantar atau komentar meta di luar laporan).\n\n"
        f"**DRAF LAPORAN:**\n{draft_md}\n\n"
        f"**LEMBAR BUKTI (EXTRACT-FIRST):**\n{evidence_sheet}\n\n"
        f"**DATA SUMBER:**\n\n"
        + "\n---\n".join(corpus_blocks)
    )
    return _generate_text(prompt, smart=True, fallback_model=model)


def _log(player, msg: str) -> None:
    if player is not None:
        try:
            player.write_log(f"SYS: [DeepResearch] {msg}")
        except Exception:
            pass


def _show_hud(player, title: str, body: str) -> None:
    if player is not None:
        try:
            player.show_content(title, body)
        except Exception:
            pass


def _research_worker(
    topik: str,
    kedalaman: str,
    bahasa: str,
    player,
    session_memory,
    job=None,
    target_dir: str = "",
) -> None:
    hud_title = f"DEEP RESEARCH — {topik[:30]}"

    def _progress(msg: str) -> None:
        _log(player, msg)
        if job is not None:
            try:
                job.note(msg)
            except Exception:
                pass

    def _is_cancelled() -> bool:
        try:
            return bool(job is not None and job.cancelled)
        except Exception:
            return False

    try:
        cfg = get_plugin_config("deep_research")
        model = str(cfg.get("model_name") or "gemini-2.5-flash").strip()
        report_dir = Path((target_dir or str(cfg.get("report_dir") or DEFAULT_REPORT_DIR)).strip())
        q_count = 3 if kedalaman == "cepat" else 6
        per_query_results = 4 if kedalaman == "cepat" else 6

        if _is_cancelled():
            return
        _progress(f"Menyusun {q_count} sudut pencarian untuk: '{topik}'...")
        queries = _plan_queries(model, topik, q_count, bahasa)

        seen_urls: set[str] = set()
        candidates: list[dict] = []
        for idx, q in enumerate(queries, 1):
            if _is_cancelled():
                return
            _progress(f"Mencari sumber ({idx}/{len(queries)}): {q}")
            hits = _web_search(q, max_results=per_query_results)
            for h in hits:
                u = h.get("url", "")
                if u and u not in seen_urls:
                    seen_urls.add(u)
                    h["query"] = q
                    candidates.append(h)

        if not candidates:
            msg = (
                f"Tidak ditemukan sumber web untuk topik '{topik}'. "
                "Pastikan koneksi internet aktif dan paket 'ddgs' terpasang (pip install ddgs)."
            )
            _show_hud(player, hud_title, msg)
            _log(player, msg)
            if job is not None:
                job.finish(status="failed", error=msg)
            return

        if _is_cancelled():
            return
        max_pages = 6 if kedalaman == "cepat" else 15
        selected = candidates[:max_pages]
        _progress(f"Membaca {len(selected)} halaman web secara paralel...")
        corpus_blocks = _fetch_all_parallel(selected, progress_cb=_progress)

        if _is_cancelled():
            return
        _progress("Tahap 1/3: Mengekstrak fakta, kutipan & angka kunci...")
        evidence_sheet = ""
        try:
            evidence_sheet = _extract_evidence_sheet(model, topik, corpus_blocks, bahasa)
        except Exception as ext_err:
            _log(player, f"Info: tahap ekstrak awal dilewati ({ext_err})")

        if _is_cancelled():
            return
        _progress("Tahap 2/3: Menyusun draf laporan terstruktur...")
        evidence_block = (
            f"**LEMBAR BUKTI (EXTRACT-FIRST):**\n{evidence_sheet}\n\n"
            if evidence_sheet
            else ""
        )
        if kedalaman == "cepat":
            depth_instruction = (
                "Target panjang: **1.000–1.500 kata** yang padat, jelas, dan langsung ke inti analisis. "
                "Gunakan minimal 3–4 bab tematik dengan paragraf analitis utuh."
            )
        else:
            depth_instruction = (
                "Target panjang: **2.500–4.000+ kata** (setara laporan Word mendalam 7–12 halaman). "
                "Gunakan minimal **5–7 bab tematik** dan masing-masing dibagi menjadi sub-bab `### `. "
                "Setiap sub-bab wajib ditulis dalam **2–3 paragraf analitis utuh** (bukan sekadar daftar poin 1 baris), "
                "memuat konteks latar belakang, mekanisme/detail teknis atau regulasi, data/angka konkret, contoh nyata, "
                "sudut pandang pembanding atau pro-kontra, serta implikasi praktisnya."
            )
        synthesis_prompt = (
            f"Anda adalah penulis dan analis riset senior. Susun laporan **Deep Research** yang benar-benar "
            f"mendalam, komprehensif, objektif, dan kaya bukti dalam **{bahasa}** berdasarkan Lembar Bukti dan Data Sumber berikut.\n\n"
            f"**TOPIK RISET:** {topik}\n\n"
            f"**TARGET KEDALAMAN:** {depth_instruction}\n\n"
            f"**STRUKTUR & ATURAN PENYUSUNAN:**\n"
            f"1. Gunakan heading Markdown standar (`## ` untuk bab utama dan `### ` untuk sub-bab).\n"
            f"2. Awali dengan `## Ringkasan Eksekutif` (2–3 paragraf padat yang langsung memaparkan inti temuan, angka utama, dan implikasi praktis tanpa basa-basi pembuka).\n"
            f"3. Bagi pembahasan menjadi beberapa bab tematik mendalam; setiap klaim penting didukung fakta/angka persis dari sumber serta memuat sudut pandang pembanding atau nuansa jika tersedia.\n"
            f"4. Prinsip anti-halusinasi: **celah lebih aman daripada menebak**. Jangan mengarang angka, tahun, kutipan, atau URL. Jika ada fakta yang belum lengkap atau butuh verifikasi tambahan, tandai secara jujur dengan `[CITE: topik]` atau `[DATA: keterangan]`.\n"
            f"5. Sertakan sitasi nomor sumber seperti `[1]`, `[2]` di setiap klaim faktual penting.\n"
            f"6. Hindari bahasa basa-basi khas AI, kalimat pengisi, dan klaim berlebihan. Tulis lugas dan padat informasi.\n"
            f"7. Sertakan `## Celah Data dan Keterbatasan` bila ada aspek penting yang belum terjawab oleh sumber.\n"
            f"8. Akhiri dengan `## Kesimpulan dan Rekomendasi` (berisi langkah tindak lanjut yang konkret dan terukur) serta `## Daftar Referensi` berisi judul dan URL lengkap.\n"
            f"9. Jangan gunakan tabel Markdown; gunakan paragraf naratif yang mengalir dan daftar poin (`- ` atau `1. `) hanya sebagai pelengkap.\n\n"
            f"{evidence_block}"
            f"**DATA SUMBER YANG DIKUMPULKAN:**\n\n"
            + "\n---\n".join(corpus_blocks)
        )

        draft_md = _generate_text(synthesis_prompt, smart=True, fallback_model=model)
        if not draft_md:
            err = "Gagal menghasilkan sintesis laporan riset."
            _show_hud(player, hud_title, err)
            if job is not None:
                job.finish(status="failed", error=err)
            return

        report_md = draft_md
        if kedalaman != "cepat" and not _is_cancelled():
            _progress("Tahap 3/3: Audit angka & ulasan kritis kualitas...")
            try:
                audited_md = _audit_and_refine_report(
                    model,
                    topik,
                    draft_md,
                    evidence_sheet,
                    corpus_blocks,
                    bahasa,
                )
                if audited_md and len(audited_md) >= int(len(draft_md) * 0.9):
                    report_md = audited_md
                    _progress("Audit angka & ulasan kritis selesai.")
                else:
                    _log(player, "Info: hasil audit meringkas draf terlalu banyak, memakai draf penuh tahap 2.")
            except Exception as audit_err:
                _log(player, f"Info: tahap audit otomatis dilewati ({audit_err})")

        saved_path_str = ""
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", topik)[:45].strip("_") or "riset"
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Daftar folder tujuan berurutan (fallback jika Documents diblokir Windows Defender / OneDrive)
        app_reports_dir = Path(__file__).resolve().parent.parent / "reports"
        candidate_dirs: list[Path] = [report_dir]
        onedrive_docs = Path.home() / "OneDrive" / "Documents"
        if onedrive_docs.is_dir():
            candidate_dirs.append(onedrive_docs / "LatoelNexus")
        candidate_dirs.extend([
            Path.home() / "Downloads" / "LatoelNexus",
            app_reports_dir,
        ])

        last_err: Exception | None = None
        seen_dirs: set[str] = set()
        for idx, cand in enumerate(candidate_dirs):
            key = str(cand).lower()
            if key in seen_dirs:
                continue
            seen_dirs.add(key)
            try:
                cand.mkdir(parents=True, exist_ok=True)
                if not cand.is_dir():
                    raise FileNotFoundError(f"Folder tidak dapat dibuat: {cand}")
                # Uji tulis cepat agar langsung pindah ke folder cadangan jika diblokir Windows Defender
                probe = cand / ".write_test"
                probe.write_text("ok", encoding="utf-8")
                try:
                    probe.unlink()
                except Exception:
                    pass

                if idx > 0:
                    _progress(f"Folder utama tidak bisa ditulis; beralih ke folder cadangan: {cand}")

                out_docx = cand / f"DeepResearch_{slug}_{ts}.docx"
                try:
                    _save_to_docx(out_docx, topik, report_md, len(selected))
                    saved_path_str = str(out_docx)
                    _progress(f"Dokumen Word tersimpan: {out_docx}")
                except Exception as docx_err:
                    _log(player, f"Fallback ke Markdown (DOCX gagal: {docx_err})")
                    out_md = cand / f"DeepResearch_{slug}_{ts}.md"
                    out_md.write_text(report_md, encoding="utf-8")
                    saved_path_str = str(out_md)
                    _progress(f"Laporan Markdown tersimpan: {out_md}")
                break
            except Exception as e:
                last_err = e
                _log(player, f"Tidak bisa menyimpan ke {cand}: {e}")

        if not saved_path_str and last_err is not None:
            _progress(f"Gagal menyimpan file laporan di semua folder: {last_err}")

        drive_note = ""
        if saved_path_str and bool(cfg.get("auto_upload_drive", False)):
            drive_cfg = get_plugin_config("drive_link_manager")
            drive_url = str(
                cfg.get("drive_folder_url") or drive_cfg.get("default_drive_url") or ""
            ).strip()
            if not drive_url:
                drive_note = "Upload Drive dilewati: link folder Google Drive belum diisi di ATUR → Pengaturan Plugin."
                _progress(drive_note)
            else:
                _progress("Mengunggah laporan ke Google Drive...")
                try:
                    from plugins import drive_link_manager
                    res_up = drive_link_manager.run(
                        {
                            "action": "upload_batch",
                            "drive_url": drive_url,
                            "local_paths": [saved_path_str],
                            "organize_by": "none",
                        },
                        player=player,
                    )
                    res_text = str(res_up or "").strip()
                    low_res = res_text.lower()
                    upload_ok = bool(re.search(r"selesai mengunggah\s+[1-9]\d*\s+dari\s+\d+", low_res)) and (
                        "gagal / dilewati" not in low_res
                    )
                    drive_note = f"Google Drive: {res_text[:300]}"
                    if upload_ok:
                        _progress("Laporan berhasil diunggah ke Google Drive.")
                    else:
                        _progress(f"Upload Google Drive belum berhasil: {res_text[:180]}")
                except Exception as up_err:
                    drive_note = f"Upload Google Drive gagal: {up_err}"
                    _progress(drive_note)

        header_lines = []
        if saved_path_str:
            header_lines.append(f"File Tersimpan: {saved_path_str}")
        if drive_note:
            header_lines.append(drive_note)
        header_lines.append(f"Total Sumber  : {len(selected)} referensi")
        if saved_path_str and len(report_md) > 3500:
            header_lines.append("Catatan HUD   : Pratinjau dibatasi ~4.000 karakter; isi lengkap ada di file laporan.")
        header_info = "\n".join(header_lines) + f"\n{'─' * 48}\n\n"
        _show_hud(player, hud_title, header_info + report_md)

        if isinstance(session_memory, dict):
            session_memory["last_research_topic"] = topik
            session_memory["last_research_file"] = saved_path_str
            session_memory["last_research_summary"] = report_md[:3000]

        if job is not None:
            if not saved_path_str:
                job.finish(
                    status="failed",
                    error=f"Laporan selesai disusun, tetapi gagal disimpan ke semua folder: {last_err}",
                    result=f"Gagal menyimpan file ({len(selected)} referensi)",
                )
            else:
                res_summary = f"Selesai ({len(selected)} referensi) — {Path(saved_path_str).name}"
                if drive_note:
                    res_summary += f" | {drive_note[:120]}"
                job.finish(
                    status="done",
                    result=res_summary,
                    report=saved_path_str,
                )

    except Exception as e:
        _show_hud(player, hud_title, f"Terjadi kendala saat Deep Research: {e}")
        _log(player, f"Error: {e}")
        if job is not None:
            try:
                job.finish(status="failed", error=str(e))
            except Exception:
                pass
    finally:
        if job is not None:
            try:
                job.release()
            except Exception:
                pass


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        params = parameters or {}
        topik = str(params.get("topik", "")).strip()
        kedalaman = str(params.get("kedalaman", "mendalam")).strip().lower()
        bahasa = str(params.get("bahasa", "Bahasa Indonesia")).strip() or "Bahasa Indonesia"

        if not topik:
            return "Topik riset tidak boleh kosong."

        cfg = get_plugin_config("deep_research")
        confirm_folder = bool(cfg.get("confirm_folder", False))
        param_folder = str(params.get("folder") or "").strip()

        chat_folder = ""
        raw_cur = getattr(player, "_current_file", None) if player is not None else None
        if raw_cur and Path(str(raw_cur)).is_dir():
            chat_folder = str(raw_cur).strip()

        if param_folder:
            target_dir = param_folder
        elif chat_folder:
            target_dir = chat_folder
        elif confirm_folder:
            return (
                "Sebelum memulai riset mendalam, silakan pilih folder penyimpanan terlebih dahulu "
                "melalui tombol '+' di sebelah kolom chat (Pilih folder…). "
                "Setelah folder dipilih, minta saya jalankan risetnya kembali — atau matikan opsi "
                "'Konfirmasi & Pilih Folder di Sebelah Chat Dulu' di ATUR → Pengaturan Plugin "
                f"jika ingin langsung memakai folder default ({cfg.get('report_dir') or DEFAULT_REPORT_DIR})."
            )
        else:
            target_dir = str(cfg.get("report_dir") or DEFAULT_REPORT_DIR).strip()

        job = None
        try:
            from core.tasks import desktop
            eng = desktop.engine()
            if eng is None:
                eng = desktop.ensure(player)
            if eng is not None:
                job = eng.register_job(
                    title=f"Riset: {topik[:36]}",
                    task=topik,
                    agent="research",
                    origin="plugin",
                    minutes=3 if kedalaman == "cepat" else 6,
                    deliver="panel",
                    meta={"kind": "deep_research"},
                )
        except Exception as e:
            _log(player, f"Info: gagal mendaftarkan riset ke panel TUGAS — {e}")

        worker = threading.Thread(
            target=_research_worker,
            args=(topik, kedalaman, bahasa, player, session_memory, job, target_dir),
            daemon=True,
            name="deep-research-worker",
        )
        worker.start()

        return (
            f"Riset mendalam tentang '{topik}' sudah masuk ke daftar TUGAS dan sedang dijalankan di latar belakang. "
            f"Hasil lengkap akan tampil di layar HUD dan tombol BUKA akan aktif setelah file tersimpan di {target_dir}."
        )
    except Exception as e:
        return f"Gagal memulai Deep Research: {e}"