# Panduan Pengembang — Latoel Nexus

Panduan teknis untuk memahami arsitektur dan mengembangkan Latoel Nexus. Baca **[AGENTS.md](../AGENTS.md)** — daftar aturan operasional yang wajib diikuti **sebelum** mengubah kode.

## 1. Prasyarat

| Komponen | Kebutuhan |
|---|---|
| Python | 3.11–3.13 (disarankan; `setup.py` memeriksa versi) |
| Dependensi | `requirements.txt` — dipasang oleh `setup.py` |
| Build | `pyinstaller` (di venv) + **Inno Setup 6** |
| Editor | VS Code / PyCharm + ekstensi Python |

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe setup.py
.\.venv\Scripts\python.exe main.py
```

## 2. Peta arsitektur

```text
main.py            Titik masuk: sesi suara asyncio di thread latar, deklarasi tool inti,
                   orkestrasi perintah, konfirmasi, dan pemanggilan tool/plugin
ui.py              JarvisUI — jembatan thread-safe antara worker thread dan GUI
gui/               Jendela (Qt main thread):
  window.py        MainWindow: kolom TUGAS, PERCAKAPAN, panel konten, dock, sinyal
  overlays.py      Overlay Tentang, Petunjuk, Mesin & AI, dsb.
  skill_map.py     Halaman awal & Peta Keahlian
  control_hub.py   Panel ATUR
  theme.py         Palet warna `C` + APP_VERSION
  style.py         hud_font(), mono_font(), px_font(), stylesheet
  widgets.py, hud.py, providers_panel.py, ...
core/              Layanan: gemini, action_loader, plugin_loader, secretstore, paths,
                   logging_setup, hotkey, session_memory, undo, tasks/, routines/, ...
actions/           Tool yang dimuat otomatis: satu berkas = satu TOOL dict
plugins/           Plugin yang dimuat otomatis: satu berkas = PLUGIN dict + run()
providers/         Pipeline "Rakit Sendiri": llm_openai, stt_whisper, tts_*, engine_pipeline
memory/            long_term.json, SQLite FTS5, config_manager.py
dashboard/         Server dasbor ponsel (HTTP default 8000; HTTPS opsional 8001) + static/
agents/            Definisi agen tugas latar (.md)
locales/           Terjemahan UI (id.json, en.json)
config/            Konfigurasi runtime (tidak di-commit: api_keys.json, certs, store)
models/, assets/, skills/, tools/
tests/             Tes offline (test_audio_pipeline.py)
```

## 3. Alur saat aplikasi mulai

1. `main.py` merekonfigurasi stdout ke UTF-8 dan memasang hook logging (`core/logging_setup.py`).
2. `ui.py` membuat satu `QApplication` dan `MainWindow` di **Qt main thread**; `JarvisUI` menyediakan metode thread-safe yang mengirim sinyal ke `MainWindow`.
3. Thread asyncio menjalankan sesi suara:
   - `core/action_loader.py` memindai `actions/*.py` dan mengumpulkan dict `TOOL`;
   - `core/plugin_loader.py` memindai `plugins/*.py` (yang tidak diawali `_`) dan `user_plugins/<id>/`;
   - deklarasi dikirim ke model (tanpa kunci meta lewat `strip_meta()`).
4. Saat model memanggil tool: handler dijalankan di worker thread dengan `player`, `speak`, `response`, `session_memory`. Hasil kembali ke percakapan (langsung atau lewat task engine sesuai `behavior`/`scheduling`).

## 4. Aturan threading (paling sering dilanggar)

| Lokasi | Thread | Boleh menyentuh Qt? |
|---|---|---|
| `gui/`, `ui.py` | Qt main thread | Ya |
| `main.py` (sesi suara) | asyncio di thread latar | Tidak — lewat `JarvisUI` |
| `actions/*.py`, `plugins/*.py` | worker thread | **Tidak** |

- Jangan pernah membuat/mengimpor-memakai `QWidget`, `QDialog`, `QMainWindow`, `QThread`, `QApplication` di `actions/` atau `plugins/`.
- Untuk menampilkan sesuatu gunakan metode thread-safe di `player`:

| Kebutuhan | Metode |
|---|---|
| Baris di log aktivitas | `player.write_log("teks")` |
| Teks di panel konten | `player.show_content(judul, teks)` |
| Kuis interaktif | `player.show_quiz(topic, questions, grade=None)` |
| Tinjauan terstruktur | `player.show_review(judul, ringkasan, temuan)` |
| Video di HUD | `player.show_video(path_atau_url, judul)` |

- `player` bisa bernilai `None` (tes, dasbor ponsel) — selalu jaga dengan `if player:`.
- Jangan memulai program GUI PyQt terpisah lewat `subprocess` untuk mengakali aturan ini.

## 5. Menambah aksi/tool (`actions/<nama>.py`)

Berkas baru otomatis ditemukan — tidak perlu registrasi. Kontraknya: sebuah dict `TOOL`:

```python
def web_search(parameters, player=None, session_memory=None, **kwargs):
    ...

TOOL = {
    "name": "web_search",                 # nama unik (snake_case)
    "description": "Kapan & bagaimana model memakainya...",
    "parameters": {                        # skema JSON ala Gemini: type OBJECT/STRING/...
        "type": "OBJECT",
        "properties": {"query": {"type": "STRING", "description": "..."}},
        "required": ["query"],
    },
    "behavior": "NON_BLOCKING",            # opsional: BLOCKING (default) | NON_BLOCKING
    "scheduling": "WHEN_IDLE",             # opsional: WHEN_IDLE (default) | SILENT | INTERRUPT
    "handler": web_search,
}
```

- `BLOCKING` — model menunggu hasil. `NON_BLOCKING` — model tidak menunggu; hasil masuk belakangan sesuai `scheduling` (`WHEN_IDLE` menunggu jeda bicara, `SILENT` dicatat tanpa memicu balasan, `INTERRUPT` memotong sekarang).
- Kunci meta (`behavior`, `scheduling`, `tier`, `brief`) dibuang oleh `core/action_loader.strip_meta()` sebelum deklarasi dikirim ke vendor — jangan menambah kunci asing lain di deklarasi.
- Handler harus menangani error sendiri dan mengembalikan string pendek untuk diucapkan.
- Contoh lengkap: `actions/web_search.py`, `actions/system_monitor.py`, `actions/nexus_ui.py` (menu internal: `atur`, `tampilan`, `keahlian`, `plugin`, `memori`, `layar`, `tutup`).

## 6. Menambah plugin (`plugins/<nama>.py`)

Plugin adalah satu berkas dengan `PLUGIN` dict dan `run()`; nama berawalan `_` adalah helper dan dilewati loader. Plugin **aktif otomatis** saat berkasnya ada (opt-out lewat `plugins_enabled` di `config/api_keys.json` melalui `memory/config_manager.py:get_plugin_enabled`).

```python
PLUGIN = {
    "name": "contoh_plugin",
    "description": "Apa yang dilakukan plugin ini (untuk routing model).",
    "parameters": {
        "type": "OBJECT",
        "properties": {"aksi": {"type": "STRING", "description": "render | status"}},
        "required": ["aksi"],
    },
}

def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        # kerja cepat di sini; kerja lambat -> threading.Thread
        if player:
            player.write_log("contoh_plugin: mulai")
        return "Selesai."
    except Exception as e:
        return f"contoh_plugin gagal: {e}"
```

- **Tidak boleh melempar exception** — bungkus semua dengan `try/except` dan kembalikan kalimat error.
- **Kembali dalam beberapa detik** — pekerjaan lambat jalankan di `threading.Thread` dan laporkan hasilnya lewat `player`.
- **Kembalikan string pendek** — jawaban diubah menjadi suara.
- Lihat `plugins/_template.py` dan plugin nyata seperti `plugins/baca_youtube.py`, `plugins/deep_research.py`.
- Untuk penulisan dokumen (Word/Excel) dan berkas lokal, ikuti pola plugin yang sudah ada; jangan menaruh logo/kop instansi di paket umum.

## 7. Memanggil model

Selalu lewat `core.gemini` (menangani deadline, fallback, dan penyedia pilihan pengguna):

```python
from core import gemini

teks = gemini.text(prompt, tier=gemini.FAST)     # jawaban pendek
data = gemini.as_json(prompt, tier=gemini.SMART)  # struktur; bisa None
```

Setiap panggilan bisa gagal atau mengembalikan `None` — sediakan fallback kecil, jangan sampai crash.

## 8. Konfigurasi, path, dan logging

- **Pengaturan & kunci:** `config/api_keys.json` — **hanya** diubah lewat `memory/config_manager.py` (jangan tulis langsung). Kunci disimpan terenkripsi (`core/secretstore.py`: DPAPI di Windows, AES-GCM lintas platform).
- **Path:** `core/paths.py` — `app_dir()` (folder exe saat compiled, root proyek saat sumber), `data_dir()`, `resource()`.
- **Log:** `core/logging_setup.py` → `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log` (rotating) + excepthook + faulthandler. Wajib ada karena build memakai `console=False`.
- **Aturan subproses:** jangan pernah mengirim output child process ke `DEVNULL` tanpa dicatat; jangan melaporkan sukses tanpa memverifikasi hasilnya.
- **ZIP/arsip temp:** pakai `tempfile`; jangan menaruh file uji di folder proyek.

## 9. Mengubah UI (`gui/`)

- Widget hanya dibuat/diubah di **Qt main thread**.
- Untuk memicu perubahan dari thread lain: tambahkan `pyqtSignal` di `MainWindow` (`gui/window.py`), sambungkan ke slot di `__init__`, lalu tambahkan metode tipis di `JarvisUI` (`ui.py`) yang hanya meng-`emit`. Pola yang ditiru: `show_content` / `_content_sig` / `_show_content`.
- Warna hanya dari palet `C` di `gui/theme.py` (hex) agar re-tema langsung repaint.
- Font hanya lewat `gui/style.py` (`hud_font`, `mono_font`, `px_font`) — jangan hard-code keluarga font.
- Tangkapan layar untuk dokumentasi disimpan di `docs/images/`.

## 10. Tugas latar, rutinitas, memori

- Pekerjaan panjang (riset, menulis laporan) adalah tugas **task engine** (`core/tasks/`, agen di `agents/*.md`), bukan plugin yang berjalan lama.
- Rutinitas: `core/routines/` (bawaan: briefing, check-in, news watch; plus rutinitas pengguna di `memory/routines.json`).
- Memori: `memory/long_term.json` (`memory/memory_manager.py`) dan SQLite FTS5 lintas sesi (`core/session_memory.py`).
- Proaktif: `actions/proactive.py`; pemantauan topik: `manage_monitor` / `actions/background_monitor.py`.

## 11. Pengujian

```powershell
# Tes offline pipeline audio — tanpa mikrofon, speaker, atau jaringan
.\.venv\Scripts\python.exe tests\test_audio_pipeline.py
```

- Tes harus dapat berjalan offline dan tidak memerlukan API key.
- Untuk perubahan UI: jalankan `main.py`, uji alur utama (buka jendela, kirim perintah teks, buka menu, cek log tidak berisi traceback).
- Untuk perubahan build: jalankan `build_installer.bat` lalu ikuti [Verifikasi Pasca-Build](../PETUNJUK_RILIS_DAN_INSTALASI.md#7-verifikasi-pasca-build) — pastikan `dist\LatoelNexus\_internal\config` hanya berisi `latoel.ico` dan `shortcut.ico`.

## 12. Build & rilis

| Berkas | Fungsi |
|---|---|
| `latoel_nexus.spec` | PyInstaller onedir, `console=False`, `config/` hanya `*.ico`, hiddenimports + collect_submodules |
| `installer.iss` | Inno Setup 6: per-user (`{localappdata}\Latoel Nexus`), `PrivilegesRequired=lowest`, tasks `desktopicon`/`startup` |
| `build_installer.bat` | Menjalankan PyInstaller lalu `ISCC.exe installer.iss` → `dist\installer\LatoelNexusSetup.exe` |
| `Jalankan_Latoel_Nexus.vbs` | Menjalankan dari sumber tanpa jendela konsol |

Langkah lengkap (naik versi, tag, `gh release create`, unggah aset, pembersihan riwayat Git sebelum publikasi) ada di bagian 6–9 [`../PETUNJUK_RILIS_DAN_INSTALASI.md`](../PETUNJUK_RILIS_DAN_INSTALASI.md).

## 13. Checklist sebelum pull request

- [ ] Mengikuti aturan threading di AGENTS.md (tidak ada widget Qt di `actions/`/`plugins/`).
- [ ] Plugin tidak melempar exception, mengembalikan string pendek, dan cepat (kerja lambat di thread).
- [ ] Panggilan model lewat `core.gemini` dengan fallback.
- [ ] Tidak ada API key, token, data pribadi, log, atau `.db` yang ikut ter-commit.
- [ ] Tes offline lulus dan UI diuji di layar (bila menyentuh UI).
- [ ] Dokumentasi terkait diperbarui (README/CHANGELOG/FAQ).
