# Tentang Latoel Nexus

**Latoel Nexus** adalah asisten AI pribadi untuk Windows yang dioperasikan dengan suara dan teks dalam Bahasa Indonesia: mendengar, melihat layar, mengendalikan komputer, mengelola berkas, dan menjalankan tugas-tugas lokal.

| | |
|---|---|
| Nama | Latoel Nexus |
| Versi | 1.0 (`1.0.0`) |
| Platform | Windows 10/11 (64-bit) |
| Bahasa utama | Bahasa Indonesia |
| Pengembang | Latoel Diningrat (2027) |
| Sifat | Karya turunan (*derivative work*) dari Mark-LVIII (MARK 58) |
| Lisensi | CC BY-NC 4.0 — **hanya non-komersial** |

## Dasar & lisensi

- Program ini merupakan **karya turunan** dari **Mark-LVIII (MARK 58) — "JARVIS"** karya **FatihMakes**.
  - Sumber asli: <https://github.com/FatihMakes/Mark-LVIII>
  - Lisensi asli: **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**
  - Berkas lisensi asli dipertahankan apa adanya di [`LICENSE`](LICENSE) (judul berkas: `MARK 58 — JARVIS`, Copyright (c) 2026 FatihMakes).
- Latoel Nexus dilisensikan di bawah **CC BY-NC 4.0**: boleh digunakan, disalin, dibagikan, dan dimodifikasi **hanya untuk kepentingan non-komersial**, dengan atribusi yang layak.
- **Penggunaan komersial tidak diizinkan** tanpa izin tertulis terpisah dari pemilik hak cipta (CC BY-NC 4.0 Pasal 6(c)). Permintaan lisensi komersial untuk karya asli dapat disampaikan kepada FatihMakes melalui GitHub.
- Hak cipta modifikasi: © 2027 Latoel Diningrat. Hak cipta karya asli: © 2026 FatihMakes.
- Latoel Nexus adalah proyek turunan yang dimodifikasi secara independen dan **bukan produk resmi** FatihMakes atau Mark-LVIII.
- Teks lisensi lengkap: <https://creativecommons.org/licenses/by-nc/4.0/>

## Atribusi yang dicantumkan saat membagikan salinan

Jika Anda membagikan salinan Latoel Nexus (gratis, untuk keperluan non-komersial), tulis atau tampilkan:

> Latoel Nexus — dibuat berdasarkan Mark-LVIII (MARK 58) oleh FatihMakes (<https://github.com/FatihMakes/Mark-LVIII>), lisensi CC BY-NC 4.0. Dimodifikasi oleh Latoel Diningrat. Karya ini dilisensikan di bawah CC BY-NC 4.0 (<https://creativecommons.org/licenses/by-nc/4.0/>). Hanya untuk penggunaan non-komersial.

Sertakan berkas `LICENSE` dan `ABOUT.md` ini bersama aplikasi.

## Pernyataan perubahan

Sesuai Pasal 3(a)(1)(B) CC BY-NC 4.0, Latoel Nexus menyatakan bahwa Mark-LVIII (MARK 58) telah dimodifikasi. Perubahan utama:

### 1. Bahasa dan identitas
- Antarmuka, prompt sistem, panduan dalam aplikasi, dan berkas konfigurasi dilokalisasi ke Bahasa Indonesia (`locales/`, `core/prompt.txt`, `gui/`).
- Nama asisten, ikon, dan identitas visual disesuaikan menjadi "Latoel Nexus" (`assets/`, `config/*.ico`, `gui/theme.py`).

### 2. Plugin lokal (baru/disesuaikan)
- `plugins/baca_youtube.py` — pembaca dan peringkas video YouTube (latar belakang; transkrip atau analisis audio-visual).
- `plugins/buat_laporan_word.py` — pembuat dokumen Word (`.docx`) laporan resmi.
- `plugins/deep_research.py` — riset mendalam multi-tahap beserta laporan `.docx`.
- `plugins/document_review.py` — telaah isi dokumen di layar.
- `plugins/drive_link_manager.py` — pengelola unggahan/berkas Google Drive (Apps Script).
- `plugins/excel_writer.py` — pembuat berkas Excel (`.xlsx`) dari deskripsi.
- `plugins/pencari_isi_dokumen.py` — pencarian isi dokumen lokal (termasuk OCR gambar).
- `plugins/peta_keahlian.py` — kontrol "Peta Keahlian" interaktif di layar utama.
- `plugins/pindai_dokumen.py` — pemindai daftar dokumen di folder lokal.
- `plugins/whatsapp.py` — integrasi WhatsApp melalui jembatan lokal `whatsapp-bridge`.

**Modul yang dipisahkan dari repositori:** pipeline konten Dikdaya/Studio Motion Grafis (`dikdaya_folder_konten.py`, `dikdaya_naskah_berita.py`, `naskah_srikandi.py`, `studio_motion_grafis.py`), referensi `references/studio-motion-grafis/`, dan contoh profil khusus dinas **tidak disertakan** dalam repositori ini.

### 3. Keamanan dan konfigurasi
- Proteksi kredensial API memakai DPAPI/AES-GCM melalui `core/secretstore.py` dan `memory/config_manager.py`.
- `latoel_nexus.spec` memakai allowlist aset `config/` (hanya `*.ico`); `api_keys.json`, `.env`, log, sertifikat, dan berkas cadangan `*.broken-*` tidak dibundel ke paket rilis.
- `installer.iss` mengecualikan `*.log`, `*.tmp`, `*.bak`, `*.bak_*`, `*.broken-*`, `__pycache__`, dan `whatsapp-bridge\store`.
- `.gitignore` diperluas untuk berkas sensitif, data pengguna, cadangan, dan keluaran runtime.
- Gerbang konfirmasi layar (`core/confirm.py`, `core/inputlock.py`) untuk tindakan berisiko.

### 4. Komponen inti yang disesuaikan
- Berkas upstream yang diubah antara lain: `main.py`, `ui.py`, `gui/` (window, hud, overlays, look, theme, widgets, providers_panel, lock_screen, style, skill_map, control_hub, metrics, reactor), `core/` (prompt.txt, gemini, plugin_loader, avatar, avatar_mesh, briefing, cloud, routines, tasks, paths, logging_setup, dan modul inti lain), `dashboard/server.py` dan `dashboard/static/`, `actions/` (antara lain background_monitor, background_tasks, browser_control, dev_agent, file_controller, reminder, screen_processor, web_search), `memory/config_manager.py`, `memory/memory_manager.py`, `providers/` (llm_openai, registry, tts_edge), `agents/general.md`, `AGENTS.md`, dan `requirements.txt`.
- Satu berkas aksi upstream (`actions/flight_finder.py`) sudah tidak disertakan dan tidak lagi dimuat sebagai tool.
- Berkas upstream `config/jarvis.ico` diganti ikon Latoel Nexus (`config/latoel.ico`, `config/shortcut.ico`).

### 5. Paket rilis Windows
- `latoel_nexus.spec` (PyInstaller, onedir), `installer.iss` (Inno Setup 6, per-user tanpa admin), dan `build_installer.bat` — menghasilkan `dist\installer\LatoelNexusSetup.exe` dengan versi `1.0.0`.
- Log runtime & crash hook diarahkan ke `%LOCALAPPDATA%\LatoelNexus\logs\` (`core/logging_setup.py`).

### 6. Dokumentasi, referensi, dan pengujian
- `README.md`, `PETUNJUK_RILIS_DAN_INSTALASI.md`, `docs/` (petunjuk penggunaan, FAQ, panduan pengembang, tangkapan layar), `CHANGELOG.md`, `SECURITY.md`, `CONTRIBUTING.md`.
- `tools/` (skrip bantu pengembang dan avatar), `tests/test_audio_pipeline.py` (tes offline pipeline audio), `assets/`.
- README upstream diarsipkan sebagai `docs/README_MARK_LVIII_UPSTREAM.md`.

## Komponen pihak ketiga

- **Mark-LVIII (MARK 58)** — © 2026 FatihMakes — CC BY-NC 4.0 (dasar dari proyek ini).
- **Model bawaan** di `models/`:
  - SFace (`face_recognition_sface_2021dec_int8.onnx`) — Apache 2.0 (lihat `models/face/LICENSE-SFace-Apache-2.0.txt`).
  - YuNet (`face_detection_yunet_2023mar.onnx`) — MIT (lihat `models/face/LICENSE-YuNet-MIT.txt`).
  - Hand/Palm Detection MediaPipe (`.onnx`) — Apache 2.0 (lihat `models/hands/LICENSE-Apache-2.0.txt`).
- **SheetJS Community Edition** (`plugins/xlsx.full.min.js`) — © 2013–present SheetJS — Apache 2.0.
- **CryptoJS** (`dashboard/static/crypto-js.min.js`) — MIT.
- **whatsapp-bridge** (`whatsapp-bridge/whatsapp-bridge.exe`, biner Go) — dibangun dengan pustaka **whatsmeow** (`go.mau.fi/whatsmeow`, MPL-2.0), `go.mau.fi/libsignal` (GPL-3.0), `github.com/rs/zerolog` (MIT), dan `github.com/mattn/go-sqlite3` (MIT). **Catatan kepatuhan penting:** biner ini disertakan tanpa kode sumber di repositori ini. Jika aplikasi didistribusikan ulang secara publik, penyedia distribusi wajib memastikan pemenuhan kewajiban GPL-3.0/MPL-2.0 (menyediakan kode sumber atau penawaran tertulis kode sumber untuk komponen GPL/MPL terkait) atau memisahkan biner sebagai unduhan/build opsional pengguna. Selain itu, penggunaan klien WhatsApp tidak resmi tunduk pada Ketentuan Layanan (ToS) WhatsApp; gunakan atas risiko masing-masing.
- **Pustaka Python** sesuai `requirements.txt` (antara lain Google GenAI SDK, PyQt6, faster-whisper, edge-tts, openpyxl, python-docx, Pillow, Playwright, FastAPI, Uvicorn, cryptography). Masing-masing mengikuti lisensi pustakanya sendiri. **Catatan kepatuhan PyQt6:** PyQt6 berlisensi **GPL-3.0** (atau lisensi komersial Riverbank Computing). Distribusi biner tertutup atau berbenturan dengan syarat CC BY-NC 4.0 harus ditinjau terlebih dahulu secara hukum (misalnya dengan menyediakan kode sumber lengkap untuk komponen GPL-3.0 sesuai lisensinya atau memakai lisensi komersial PyQt6).

Komponen pihak ketiga tetap tunduk pada lisensi masing-masing; lisensi tersebut berlaku terpisah dari CC BY-NC 4.0.

## Teks singkat untuk dialog "About" di aplikasi

```text
Latoel Nexus 1.0
Asisten AI pribadi untuk Windows — Bahasa Indonesia.

Berdasarkan Mark-LVIII (MARK 58) © 2026 FatihMakes — CC BY-NC 4.0
https://github.com/FatihMakes/Mark-LVIII
Dimodifikasi & dikembangkan oleh Latoel Diningrat (2027).

Hanya untuk penggunaan pribadi / non-komersial.
Lisensi lengkap: lihat berkas LICENSE.
```

## Dukung pengembangan (opsional)

Latoel Nexus gratis (non-komersial) dan semua fiturnya terbuka. Suka proyek ini? Traktir kopi secara sukarela di :

- **BRI** `0073 0101 8664 538` a.n. **Milatul Khoir**

Terima kasih dukungannya!

## Kontak & laporan

- **Pengembang Latoel Nexus:** Latoel Diningrat (2027) — GitHub: [github.com/latoel](https://github.com/latoel) · TikTok: [@latoeldiningrat](https://www.tiktok.com/@latoeldiningrat). Pertanyaan, laporan bug, atau permintaan izin dapat disampaikan melalui **menu Issues** di repositori ini.
- **Penulis asli Mark-LVIII:** FatihMakes — <https://github.com/FatihMakes>
- **Laporan keamanan:** lihat [`SECURITY.md`](SECURITY.md) — jangan buka celah keamanan sebagai issue publik.
