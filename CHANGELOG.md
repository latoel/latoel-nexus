# Changelog — Latoel Nexus

Semua perubahan penting pada Latoel Nexus dicatat di berkas ini.
Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/); versi mengikuti [Semantic Versioning](https://semver.org/lang/id/).

## [1.0.0] — 2027-01

Rilis awal Latoel Nexus sebagai karya turunan **Mark-LVIII (MARK 58)** karya FatihMakes (CC BY-NC 4.0).

### Ditambahkan

- **Identitas Latoel Nexus** — nama, ikon (`config/latoel.ico`, `config/shortcut.ico`, `assets/window_icon.ico`), antarmuka dan panduan berbahasa Indonesia.
- **Antarmuka HUD baru** (`gui/skill_map.py`, `gui/control_hub.py`, `gui/reactor.py`, `gui/metrics.py`):
  - halaman awal dengan avatar hologram di tengah, bilah status (`MENDENGARKAN` / `BERBICARA` / `MEMULAI`), jam dan tanggal;
  - **Peta Keahlian** interaktif di sekitar avatar dengan paginasi;
  - panel samping **TUGAS** dan **PERCAKAPAN**;
  - kartu status **SISTEM** dan grafik **CPU / MEMORI**;
  - dock bawah: **ATUR**, **TAMPILAN**, **KEAHLIAN**, **PLUGIN**, **MEMORI**, **LAYAR**, **TENTANG**, **PETUNJUK**.
- **Overlay Tentang & Petunjuk Penggunaan** (`gui/overlays.py`) — enam tab panduan (**Mulai, Suara, Keahlian, WhatsApp, Riset & File, Keamanan**) yang dapat dibacakan; pembukaan & pengenalan otomatis sekali setelah setup API key pertama; kredit pengembang (GitHub & TikTok), atribusi CC BY-NC 4.0, dan catatan privasi lokal DPAPI.
- **Plugin lokal** (`plugins/`): `baca_youtube`, `buat_laporan_word`, `deep_research`, `document_review`, `drive_link_manager`, `excel_writer`, `pencari_isi_dokumen`, `peta_keahlian`, `pindai_dokumen`, `whatsapp`, serta `_template.py`.
- **Aksi/tool** (`actions/`) yang dimuat otomatis lewat `core/action_loader.py` (`TOOL` dict, `BLOCKING`/`NON_BLOCKING`, `WHEN_IDLE`/`SILENT`/`INTERRUPT`), termasuk `nexus_ui`, `system_monitor`, `proactive`, dan `background_monitor`.
- **Pipeline suara "Rakit Sendiri"** (`providers/`): LLM kompatibel-OpenAI (`llm_openai`), STT Whisper (`stt_whisper`), TTS `edge`, `piper`, `elevenlabs`, `system`, serta `engine_pipeline`.
- **Tata letak & tema** — inti visual LATOEL / Logo / Giro / Kristal / Wajah, palet warna, dan mode layar penuh (F11).
- **Logging & crash hook** (`core/logging_setup.py`) ke `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log` — penting untuk build `console=False`.
- **Paket rilis Windows**: `latoel_nexus.spec` (PyInstaller onedir), `installer.iss` (Inno Setup 6, per-user, tanpa admin), `build_installer.bat`, `Jalankan_Latoel_Nexus.vbs`.
- **Dokumentasi**: `README.md`, `ABOUT.md`, `PETUNJUK_RILIS_DAN_INSTALASI.md`, `docs/PETUNJUK_PENGGUNAAN.md`, `docs/FAQ.md`, `docs/PANDUAN_PENGEMBANG.md`, `docs/images/` (tangkapan layar), `CHANGELOG.md`, `SECURITY.md`, `CONTRIBUTING.md`.
- **Sinkronisasi Peta Keahlian per halaman** (`gui/skill_map.py`, `gui/window.py`, `ui.py`, `plugins/peta_keahlian.py`) — penjelasan suara AI selalu mengikuti daftar aktual di layar (**Plugin 9**, **Harian 8**, **Dev & File 7**, serta **Kustom** opsional).
- **Tes offline pipeline audio** (`tests/test_audio_pipeline.py`) — tanpa mikrofon, speaker, atau jaringan.

### Diubah

- Lokalisasi prompt sistem, locale (`locales/id.json`, `locales/en.json`), dan teks antarmuka ke Bahasa Indonesia.
- `main.py`, `ui.py`, `gui/*`, `core/*`, `providers/*`, `memory/*`, `actions/*` disesuaikan dari upstream Mark-LVIII — lihat [`ABOUT.md`](ABOUT.md) bagian "Pernyataan perubahan".
- `latoel_nexus.spec`: allowlist `config/` hanya `*.ico`; aset lain lewat daftar `DATA_DIRS`.
- `installer.iss`: mengecualikan `*.log`, `*.tmp`, `*.bak`, `*.bak_*`, `*.broken-*`, `__pycache__`, dan `whatsapp-bridge\store`.
- `.gitignore`: menambah data pengguna, cadangan, keluaran runtime, dan berkas sensitif.

### Dipisahkan / dihapus dari repositori

- `actions/flight_finder.py` dihapus dari repositori dan tidak lagi dimuat sebagai tool.
- `config/jarvis.ico` diganti ikon Latoel Nexus.
- Modul pipeline konten Dikdaya/Studio Motion Grafis (`dikdaya_folder_konten`, `dikdaya_naskah_berita`, `naskah_srikandi`, `studio_motion_grafis`) serta folder `references/studio-motion-grafis/` dipisahkan dari repositori.
- Berkas pribadi dan laporan audit internal dikeluarkan dari repositori.

### Diperbaiki (Pra-Rilis v1.0.0)

- **Pemutaran YouTube di layar HUD** (`actions/youtube_video.py`, `latoel_nexus.spec`): aksi `play` kini didelegasikan ke `actions.video_player` mode `display`, default region trending diubah ke `ID`, serta `PyQt6.QtMultimedia`, `PyQt6.QtMultimediaWidgets`, dan `yt_dlp` ditambahkan ke spesifikasi build PyInstaller.
- **QR WhatsApp Bridge langsung tampil** (`core/bridge_manager.py`): menambahkan timer auto-flush 0,35 detik agar gambar QR segera ditampilkan tanpa menunggu baris log berikutnya.
- **Panduan API Key Gemini sekali tampil** (`gui/providers_panel.py`): menambahkan kartu petunjuk singkat berisi link `Google AI Studio` (`api-keys`) yang otomatis hanya tampil pada pembukaan pertama.
- **Kontras tombol SAWERAN** (`gui/overlays.py`): warna tombol diubah menjadi emas/amber kontras tinggi agar mudah terlihat di samping tombol `TUTUP`.
- **Tata letak scroll PETUNJUK** (`gui/overlays.py`): tinggi area teks dibuat fleksibel (`QSizePolicy.Expanding`) agar tidak menabrak baris tombol bawah.
- **Menu Pilih Folder** (`gui/widgets.py`): menghapus kata `koding` dari label pilihan folder.
- **Fallback branding** (`core/edition.py`): memperbarui fallback nama aplikasi dan versi ke `Latoel Nexus`.
- **Dokumentasi**: menyelaraskan link API key, jumlah tab **PETUNJUK** (6 tab), dan keterangan port dasbor ponsel di `docs/`.

### Catatan

- Installer Windows belum ditandatangani secara digital (SmartScreen dapat menampilkan peringatan).
- Platform resmi rilis: Windows 10/11 64-bit.
- `whatsapp-bridge/whatsapp-bridge.exe` (±35,8 MB) disertakan sebagai biner siap pakai; kode sumber jembatan tidak berada di repositori ini.

[1.0.0]: https://github.com/latoel/latoel-nexus/releases/tag/v1.0.0
