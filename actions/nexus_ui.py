"""
Action bawaan: membuka/menutup menu dock utama & seluruh 11 node menu ATUR
(Nexus Control Hub) di dalam Latoel Nexus lewat perintah suara.
Auto-discovered oleh core/action_loader.py lewat dict TOOL.
"""
from __future__ import annotations

MENU_ALIASES = {
    # Dock bawah
    "atur": "atur",
    "pengaturan": "atur",
    "control_hub": "atur",
    "control hub": "atur",
    "nexus_control_hub": "atur",
    "tampilan": "tampilan",
    "appearance": "tampilan",
    "tema": "tampilan",
    "warna": "tampilan",
    "keahlian": "keahlian",
    "peta keahlian": "keahlian",
    "peta_keahlian": "keahlian",
    "skill": "keahlian",
    "skill_map": "keahlian",
    "plugin": "plugin",
    "kelola plugin": "plugin",
    "daftar plugin": "plugin",
    "memori": "memori",
    "memory": "memori",
    "layar": "layar",
    "layar penuh": "layar",
    "layar_penuh": "layar",
    "fullscreen": "layar",
    "tutup": "tutup",
    "kembali": "tutup",
    "close": "tutup",
    # 11 node di dalam menu ATUR (Nexus Control Hub)
    "providers": "providers",
    "provider": "providers",
    "mesin ai": "providers",
    "mesin & ai": "providers",
    "mesin_ai": "providers",
    "model ai": "providers",
    "api": "providers",
    "customize": "customize",
    "sesuaikan asisten": "customize",
    "atur asisten": "customize",
    "persona": "customize",
    "profil asisten": "customize",
    "pengaturan plugin": "pengaturan_plugin",
    "pengaturan_plugin": "pengaturan_plugin",
    "plugin_settings": "pengaturan_plugin",
    "folder drive": "pengaturan_plugin",
    "folder_drive": "pengaturan_plugin",
    "folder & drive": "pengaturan_plugin",
    "folder riset": "pengaturan_plugin",
    "audio": "audio",
    "perangkat audio": "audio",
    "mic": "audio",
    "mikrofon": "audio",
    "speaker": "audio",
    "audio mic/spk": "audio",
    "whatsapp": "whatsapp",
    "wa": "whatsapp",
    "whatsapp & qr": "whatsapp",
    "qr whatsapp": "whatsapp",
    "scan qr": "whatsapp",
    "ptt": "ptt",
    "tekan bicara": "ptt",
    "tekan-bicara": "ptt",
    "push to talk": "ptt",
    "push-to-talk": "ptt",
    "remote": "remote",
    "jarak jauh": "remote",
    "kendali jarak jauh": "remote",
    "pin": "pin",
    "kunci pin": "pin",
    "pin kunci layar": "pin",
    "kunci layar": "pin",
    "autostart": "autostart",
    "mulai otomatis": "autostart",
    "mulai_otomatis": "autostart",
    "auto start": "autostart",
    "shortcut": "shortcut",
    "pintasan desktop": "shortcut",
    "pintasan_desktop": "shortcut",
    "ikon desktop": "shortcut",
    "brief": "brief",
    "ringkasan pagi": "brief",
    "ringkasan_pagi": "brief",
    "morning brief": "brief",
}

MENU_LABELS = {
    # Dock bawah
    "atur": "menu ATUR (Nexus Control Hub)",
    "tampilan": "menu TAMPILAN",
    "keahlian": "Peta KEAHLIAN",
    "plugin": "menu PLUGIN",
    "memori": "menu MEMORI",
    "layar": "mode LAYAR penuh",
    "tutup": "penutup popup/menu aktif",
    # 11 node ATUR
    "providers": "pengaturan Mesin & AI (provider & model)",
    "customize": "pengaturan Sesuaikan Asisten (nama, suara & persona)",
    "pengaturan_plugin": "pengaturan Folder & Drive (Pengaturan Plugin)",
    "audio": "pengaturan Perangkat Audio (mic & speaker)",
    "whatsapp": "panel WhatsApp & QR",
    "ptt": "toggle Tekan-Bicara (push-to-talk)",
    "remote": "pengaturan Kendali Jarak Jauh",
    "pin": "dialog PIN Kunci Layar",
    "autostart": "toggle Mulai Otomatis saat PC menyala",
    "shortcut": "pembuatan Pintasan Desktop",
    "brief": "toggle Ringkasan Pagi",
}


def open_nexus_menu(parameters: dict | None = None, player=None) -> str:
    params = parameters or {}
    raw = str(params.get("menu", "") or "").strip().lower()
    target = MENU_ALIASES.get(raw)
    if not target:
        valid = ", ".join(sorted(MENU_LABELS.keys()))
        return f"Menu '{raw}' tidak dikenali. Pilihan menu internal Latoel Nexus: {valid}."

    if player is None:
        return "Antarmuka Latoel Nexus belum siap menerima perintah menu."

    fn = getattr(player, "open_ui_menu", None)
    if callable(fn):
        try:
            fn(target)
            return f"Sudah membuka/menjalankan {MENU_LABELS[target]} di Latoel Nexus."
        except Exception as e:
            return f"Gagal membuka {MENU_LABELS[target]}: {e}"

    win = getattr(player, "_win", player)
    sig = getattr(win, "_ui_menu_sig", None)
    if sig is not None:
        try:
            sig.emit(target)
            return f"Sudah membuka/menjalankan {MENU_LABELS[target]} di Latoel Nexus."
        except Exception as e:
            return f"Gagal membuka {MENU_LABELS[target]}: {e}"

    return f"Sinyal menu internal belum terhubung untuk {MENU_LABELS[target]}."


TOOL = {
    "name": "open_nexus_menu",
    "description": (
        "Membuka, menutup, atau mengubah pengaturan INTERNAL di dalam aplikasi Latoel Nexus "
        "(BUKAN pengaturan Windows). Mendukung seluruh menu dock bawah: "
        "'atur' (Nexus Control Hub), 'tampilan' (tema/warna/HUD), 'keahlian' (Peta Keahlian), "
        "'plugin' (kelola plugin), 'memori' (panel memori), 'layar' (layar penuh F11), 'tutup'. "
        "Juga mendukung seluruh 11 item di dalam menu ATUR: "
        "'providers' (Mesin & AI), 'customize' (Sesuaikan Asisten), 'pengaturan_plugin' (Folder & Drive), "
        "'audio' (Perangkat Audio mic/speaker), 'whatsapp' (WhatsApp & QR), 'ptt' (toggle Tekan-Bicara), "
        "'remote' (Kendali Jarak Jauh), 'pin' (PIN Kunci Layar), 'autostart' (toggle Mulai Otomatis), "
        "'shortcut' (buat Pintasan Desktop), dan 'brief' (toggle Ringkasan Pagi). "
        "PENTING: Jika perintah pengguna ambigu (mis. hanya berkata 'buka pengaturan' tanpa menyebut "
        "Latoel Nexus atau Windows), atau untuk aksi sensitif/mengubah sistem ('pin', 'remote', "
        "'autostart', 'shortcut'), TANYAKAN konfirmasi singkat terlebih dahulu sebelum memanggil tool ini."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "menu": {
                "type": "STRING",
                "description": (
                    "Kode menu internal Latoel Nexus: 'atur', 'tampilan', 'keahlian', 'plugin', 'memori', "
                    "'layar', 'tutup', 'providers', 'customize', 'pengaturan_plugin', 'audio', "
                    "'whatsapp', 'ptt', 'remote', 'pin', 'autostart', 'shortcut', atau 'brief'."
                ),
            },
        },
        "required": ["menu"],
    },
    "handler": open_nexus_menu,
}
