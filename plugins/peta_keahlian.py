"""
Plugin Latoel Nexus: Kontrol Peta Keahlian (Voice & Text Native)
Memungkinkan Gemini Live membuka, menutup, atau beralih ke tampilan Peta Keahlian
yang memancar langsung di sekitar avatar HOLO utama.
"""

PLUGIN = {
    "name": "peta_keahlian",
    "description": (
        "Membuka, menutup, atau berpindah halaman pada Peta Keahlian / daftar plugin "
        "interaktif langsung di layar utama di sekitar avatar HOLO. "
        "Gunakan mode='open' setiap kali pengguna bertanya 'apa yang kamu bisa?', "
        "'apa saja keahlianmu?', 'kamu bisa ngapain aja?', 'tampilkan fiturmu', "
        "atau 'daftar plugin'. "
        "Gunakan mode='next' saat pengguna berkata 'halaman berikutnya', 'berikutnya', "
        "'geser kanan', 'lihat keahlian lain', atau 'tampilkan keahlian yang lain'. "
        "Gunakan mode='prev' saat pengguna berkata 'halaman sebelumnya', 'kembali', "
        "atau 'geser kiri'. "
        "Gunakan mode='page_1'/'page_2'/'page_3'/'page_4' atau parameter page=2 "
        "saat pengguna menyebut nomor halaman tertentu (misal 'halaman 2', 'slide 3'). "
        "Gunakan mode='plugin', 'harian', 'dev', atau 'kustom' saat pengguna menyebut "
        "nama kategori keahlian. "
        "Gunakan mode='restore' saat pengguna berkata 'kembali ke nexus', "
        "'tampilkan nexus', 'munculkan nexus', 'buka lagi nexus', atau 'tampilkan layar'. "
        "Gunakan mode='minimize' saat pengguna berkata 'minimize nexus', "
        "'kecilkan nexus', atau 'sembunyikan jendela'. "
        "Gunakan mode='close' saat pengguna berkata 'tutup peta keahlian', "
        "'kembali ke dashboard', atau 'tutup daftar keahlian'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "mode": {
                "type": "STRING",
                "description": (
                    "Pilih: 'open', 'close', 'toggle', 'next', 'prev', "
                    "'page_1', 'page_2', 'page_3', 'page_4', "
                    "'plugin', 'harian', 'dev', 'kustom', 'restore', atau 'minimize'."
                ),
            },
            "page": {
                "type": "INTEGER",
                "description": "Nomor halaman tujuan (1-based, opsional, misal 2 untuk halaman 2).",
            },
        },
        "required": ["mode"],
    },
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    params = parameters or {}
    mode = str(params.get("mode") or "open").strip().lower()
    page_num = params.get("page")

    if page_num is not None:
        try:
            p_int = max(1, int(page_num))
            mode = f"page_{p_int}"
        except (TypeError, ValueError):
            pass

    if mode in ("1", "2", "3", "4", "5"):
        mode = f"page_{mode}"
    elif mode in ("berikutnya", "lanjut", "selanjutnya", "geser_kanan", "lain", "lainnya"):
        mode = "next"
    elif mode in ("sebelumnya", "geser_kiri"):
        mode = "prev"
    elif mode in ("dev & file", "dev_file", "file"):
        mode = "dev"
    elif mode in ("kembali", "tampilkan", "munculkan", "show", "maximize", "depan"):
        mode = "restore"
    elif mode in ("kecilkan", "sembunyikan", "hide", "min"):
        mode = "minimize"

    valid_modes = (
        "open", "close", "toggle", "next", "prev",
        "plugin", "harian", "dev", "kustom", "restore", "minimize",
    )
    if mode not in valid_modes and not mode.startswith("page_"):
        mode = "open"

    if player is None:
        return "Jendela utama Latoel Nexus belum terhubung."

    if mode == "restore":
        if hasattr(player, "restore_window"):
            player.restore_window()
            return "Siap, jendela Latoel Nexus sudah ditampilkan kembali di layar."
        return "Fungsi tampilkan jendela belum tersedia."

    if mode == "minimize":
        if hasattr(player, "minimize_window"):
            player.minimize_window()
            return "Siap, jendela Latoel Nexus sudah dikecilkan ke taskbar."
        return "Fungsi minimize jendela belum tersedia."

    if not hasattr(player, "skill_map"):
        return "Tampilan Peta Keahlian belum terhubung dengan jendela utama."

    try:
        snap = player.skill_map(mode)
    except Exception as e:
        return f"Maaf, gagal mengatur Peta Keahlian: {e}"

    if mode == "close":
        return "Siap, Peta Keahlian ditutup dan tampilan kembali ke dashboard utama."

    if not isinstance(snap, dict) or not snap.get("slides"):
        if mode == "toggle":
            return "Siap, tampilan Peta Keahlian telah diperbarui."
        if mode == "next":
            return "Siap, Peta Keahlian sudah digeser ke halaman berikutnya."
        if mode == "prev":
            return "Siap, Peta Keahlian sudah digeser ke halaman sebelumnya."
        if mode.startswith("page_"):
            return f"Siap, Peta Keahlian sekarang menampilkan halaman {mode.split('_', 1)[1]}."
        if mode in ("plugin", "harian", "dev", "kustom"):
            return f"Siap, Peta Keahlian sekarang menampilkan kategori {mode.upper()}."
        return (
            "Siap, Peta Keahlian sudah ditampilkan mengelilingi layar utama. "
            "Anda bisa bilang 'halaman 2', 'berikutnya', 'sebelumnya', atau 'tutup peta keahlian'."
        )

    page_idx = int(snap.get("page_index") or 1)
    total_pages = int(snap.get("total_pages") or 1)
    cur_label = str(snap.get("current_label") or "PLUGIN")
    cur_items = [str(it.get("title") or "") for it in (snap.get("current_items") or []) if it.get("title")]
    cur_list = ", ".join(cur_items) if cur_items else "belum ada item"

    if mode == "open" or mode == "toggle":
        if not snap.get("visible", True):
            return "Siap, Peta Keahlian ditutup dan tampilan kembali ke dashboard utama."
        ringkasan = "; ".join(
            f"Halaman {s.get('index')} ({s.get('label')}): {len(s.get('items') or [])} keahlian"
            for s in snap.get("slides") or []
        )
        return (
            f"Peta Keahlian sudah tampil ({total_pages} halaman: {ringkasan}). "
            f"Saat ini di Halaman {page_idx}/{total_pages} — {cur_label}, berisi: {cur_list}. "
            "Sebutkan hanya daftar persis di atas saat menjelaskan ke pengguna. "
            "Pengguna bisa bilang 'halaman 2', 'berikutnya', 'sebelumnya', atau 'tutup peta keahlian'."
        )

    return (
        f"Peta Keahlian sekarang di Halaman {page_idx}/{total_pages} — {cur_label}, "
        f"berisi {len(cur_items)} keahlian: {cur_list}. "
        "Sebutkan hanya daftar persis di atas saat menjelaskan ke pengguna."
    )
