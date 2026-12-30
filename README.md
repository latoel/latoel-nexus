# Latoel Nexus

**Asisten AI pribadi untuk Windows** — mendengar, melihat layar, berbicara, dan bekerja lewat suara maupun teks dalam Bahasa Indonesia.

| | |
|---|---|
| **Versi** | v1.0 (`1.0.0`) |
| **Platform** | Windows 10/11 64-bit |
| **Bahasa** | Bahasa Indonesia |
| **Lisensi** | CC BY-NC 4.0 — **non-komersial** (karya turunan Mark-LVIII / MARK 58) |
| **Pengembang** | [Latoel Diningrat](https://github.com/latoel) (2027) |
| **GitHub** | [@latoel](https://github.com/latoel) |
| **Download** | [LatoelNexusSetup.exe (v1.0.0 — 188 MB)](https://github.com/latoel/latoel-nexus/releases/download/v1.0.0/LatoelNexusSetup.exe) |

> **Catatan lisensi:** Latoel Nexus adalah karya turunan (*derivative work*) dari **Mark-LVIII (MARK 58)** karya **FatihMakes**, dirilis di bawah **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**. Penggunaan komersial tidak diizinkan tanpa izin tertulis dari pemilik hak cipta. Rincian atribusi dan perubahan ada di [ABOUT.md](ABOUT.md); teks lisensi ada di [LICENSE](LICENSE).

<p align="center">
  <a href="#instalasi-cepat"><strong>⬇ Download &amp; Install untuk Windows (v1.0.0)</strong></a>
  &nbsp;·&nbsp;
  <a href="PETUNJUK_RILIS_DAN_INSTALASI.md">📖 Panduan Instalasi</a>
  &nbsp;·&nbsp;
  <a href="#persiapan-pertama-kali">🔑 Cara Ambil API Key Gratis</a>
</p>

![Halaman awal Latoel Nexus](<docs/images/01 Halaman Awal.png>)

---

## Daftar Isi

- [Apa itu Latoel Nexus?](#apa-itu-latoel-nexus)
- [Fitur Unggulan](#fitur-unggulan)
- [Tangkapan Layar](#tangkapan-layar)
- [Persyaratan Sistem](#persyaratan-sistem)
- [Download & Instalasi](#instalasi-cepat)
- [Persiapan Pertama Kali](#persiapan-pertama-kali)
- [Cara Menggunakan](#cara-menggunakan)
- [Daftar Keahlian (Tool & Plugin)](#daftar-keahlian-tool--plugin)
- [Struktur Proyek](#struktur-proyek)
- [Keamanan & Privasi](#keamanan--privasi)
- [Build & Rilis](#build--rilis)
- [Dokumentasi Lain](#dokumentasi-lain)
- [Lisensi & Atribusi](#lisensi--atribusi)

---

## Apa itu Latoel Nexus?

Latoel Nexus adalah aplikasi desktop Windows berbentuk *HUD* (Head-Up Display) futuristik dengan avatar hologram di tengah layar. Anda cukup berbicara dalam Bahasa Indonesia saat status di bilah atas menunjukkan **MENDENGARKAN**, atau mengetik lewat kolom input di bawah/panel CHAT. Asisten menjawab dengan suara, menjalankan tool di komputer Anda, dan melaporkan hasilnya ke layar.

Semuanya berjalan **lokal di perangkat Anda**: API key, memori, pengaturan, dan berkas tersimpan di folder aplikasi — tidak ada server akun Latoel Nexus.

Kemampuan utama:

- **Suara dua arah real-time** memakai Gemini Live API (native audio streaming), atau pipeline lokal **Rakit Sendiri** (STT Whisper, LLM kompatibel-OpenAI, TTS Edge/Piper/ElevenLabs/System).
- **Melihat & mengendalikan komputer** — membaca layar, mengambil screenshot, membuka/menutup aplikasi, mengatur jendela, volume, brightness, dan pengaturan sistem.
- **Bekerja dengan berkas & dokumen** — mencari berkas, membaca/mengolah PDF, Word, Excel, gambar, audio, video; membuat laporan Word/Excel dan memindai dokumen (OCR).
- **Riset & web** — pencarian web, riset mendalam multi-tahap, membaca dan meringkas video YouTube.
- **WhatsApp** — membaca dan mengirim pesan melalui jembatan lokal (`whatsapp-bridge`) dengan tautan kode QR.
- **Tugas latar & rutinitas** — agen latar (`researcher` / `general`), pengingat, rutinitas terjadwal, dan pemantauan topik.
- **Memori jangka panjang** — SQLite FTS5 lintas sesi + berkas memori pribadi.
- **Keamanan** — gerbang konfirmasi untuk tindakan berisiko, kunci PIN, penyimpanan kredensial terenkripsi, dan dasbor ponsel LAN lokal.

---

## Fitur Unggulan

### 🎙️ Suara & Percakapan
- Deteksi suara (VAD), barge-in (bisa memotong ucapan asisten), pemecahan kalimat untuk TTS yang responsif.
- Mode **Gemini Live** (satu koneksi untuk suara, transkrip, dan tool) atau **Rakit Sendiri** untuk model lokal/offline.
- Push-to-talk (default **Ctrl+Space**), bisa dimatikan/diubah di pengaturan.
- Wake word lokal opsional (*opt-in* dari menu pengaturan).

### 🖥️ Melihat & Mengendalikan Komputer
- `screen_process` — melihat layar atau webcam, `vision_watch` — pemantauan kamera berkelanjutan.
- `computer_control`, `window_control`, `open_app`, `computer_settings`, `game_updater` — kontrol mouse/keyboard, jendela aplikasi (berdasarkan nama aplikasi), pengaturan sistem, pembaruan game Steam/Epic.
- `browser_control` — otomasi browser (Playwright + CDP), `code_helper` & `dev_agent` — bantu menulis/memperbaiki kode dan proyek.

### 📄 Berkas, Dokumen & Data
- `file_controller`, `file_processor` — kelola berkas dan olah PDF, Word, Excel, PowerPoint, gambar, audio, video.
- Plugin: `pencari_isi_dokumen` (cari teks di dalam dokumen, termasuk OCR gambar), `pindai_dokumen`, `buat_laporan_word`, `excel_writer`, `document_review`, `drive_link_manager` (Google Drive via Apps Script).

### 🔎 Riset, Web & Video
- `web_search`, plugin `deep_research` (riset multi-tahap dengan laporan `.docx`), `baca_youtube`, `youtube_video`, `video_player`.
- `weather_report` (data MET Norway), `manage_monitor` (pantau topik harian).

### 💬 WhatsApp
- Plugin `whatsapp` + biner `whatsapp-bridge/whatsapp-bridge.exe` (Go, berbasis whatsmeow): daftar chat, cari kontak, baca pesan, kirim pesan — cukup menautkan perangkat lewat QR dari ponsel.

### 🧠 Memori & Tugas Latar
- Memori lintas sesi SQLite FTS5 (`core/session_memory.py`), `remember_fact` / `recall_memory` / `forget_memory`, `optimize_memory`.
- Agen latar `researcher` dan `general` (`agents/*.md`), `background_tasks`, `routines` (briefing, check-in, news watch, rutinitas pengguna), `reminder` (Windows Task Scheduler), `proactive`.
- Panel **TUGAS** dan **PERCAKAPAN** di sisi kiri/kanan HUD.

### 🎨 Antarmuka HUD
- Avatar hologram dan inti visual yang bisa diganti (**LATOEL**, Logo, Giro, Kristal, Wajah), palet warna, latar, dan gerak.
- **Peta Keahlian** interaktif di sekitar avatar, panel **Tentang**, **Petunjuk Penggunaan** interaktif yang bisa dibacakan, layar kunci dengan **PIN**, tema terang/gelap.
- Mode layar penuh (F11), mode tablet/dock sentuh, dan dasbor ponsel LAN lokal (default HTTP port 8000; HTTPS opsional port 8001 dengan sertifikat di `config/certs/`).

---

## Tangkapan Layar

| Peta Keahlian | Tugas & Percakapan |
|---|---|
| ![Peta Keahlian](<docs/images/02 Peta Keahlian 1.png>) | ![Tugas & Percakapan](<docs/images/05 Tugas & Percakapan.png>) |

| Peta Keahlian (2) | Peta Keahlian (3) |
|---|---|
| ![Peta Keahlian 2](<docs/images/03 Peta Keahlian 2.png>) | ![Peta Keahlian 3](<docs/images/04 Peta Keahlian 3.png>) |

| Petunjuk Penggunaan | Mesin & Penyedia AI |
|---|---|
| ![Petunjuk Penggunaan](<docs/images/06 Petunjuk Penggunaan.png>) | ![Mesin & Penyedia AI](<docs/images/Instalasi/06.png>) |

Langkah instalasi bergambar ada di [`docs/images/Instalasi/`](docs/images/Instalasi/) dan seluruh tangkapan layar di [`docs/images/`](docs/images/).

---

## Persyaratan Sistem

| Komponen | Kebutuhan |
|---|---|
| **Sistem operasi** | Windows 10/11 64-bit (installer resmi hanya untuk Windows) |
| **Ruang disk** | ±640 MB untuk instalasi terpasang; installer ±207 MB |
| **Audio** | Mikrofon dan speaker/headset |
| **Internet** | Dibutuhkan untuk mode **Gemini Live** dan fitur web |
| **API key** | Google Gemini API key (gratis di [Google AI Studio](https://aistudio.google.com/api-keys)); opsional mode **Rakit Sendiri** untuk pipeline lokal/offline |
| **Kamera** | Opsional — untuk `screen_process` (webcam) dan `vision_watch` |
| **Menjalankan dari sumber** | Python 3.11–3.13 (64-bit) + `pip` |

---

## Instalasi Cepat

### A. Installer Windows (disarankan untuk pengguna)

1. Unduh **`LatoelNexusSetup.exe`** dari halaman **[Releases](https://github.com/latoel/latoel-nexus/releases)** repositori ini.
2. Jalankan installer, lalu ikuti langkahnya:
   - Pilih folder tujuan (default: `C:\Users\<Nama>\AppData\Local\Latoel Nexus`, tanpa hak admin).
   - Centang **Buat shortcut di Desktop** dan/atau **Jalankan otomatis saat Windows mulai** (opsional).
   - Klik **Install**, tunggu selesai, lalu **Finish**.
3. Saat pertama kali dibuka, jendela **MESIN & PENYEDIA AI** akan muncul → tempel API key Gemini → klik **SIMPAN & TERAPKAN** → tunggu status berubah menjadi **MENDENGARKAN**.

Panduan lengkap dengan tangkapan layar: **[PETUNJUK_RILIS_DAN_INSTALASI.md](PETUNJUK_RILIS_DAN_INSTALASI.md)**.

### B. Dari kode sumber (pengembang)

```powershell
git clone https://github.com/latoel/latoel-nexus.git
cd

py -3.12 -m venv .venv
.\.venv\Scripts\python.exe setup.py      # pasang dependensi + browser Playwright
.\.venv\Scripts\python.exe main.py       # jalankan aplikasi
```

Atau klik dua kali **`Jalankan_Latoel_Nexus.vbs`** untuk menjalankan tanpa jendela konsol.

> `setup.py` memasang dependensi sesuai OS, mengunduh browser Playwright (opsional — tanpa itu otomasi browser tidak jalan), dan memeriksa aset avatar. Jika `pywin32` belum terdaftar, ikuti petunjuk perbaikan yang dicetak di akhir.

---

## Persiapan Pertama Kali

1. **Dapatkan API key Gemini** di [Google AI Studio](https://aistudio.google.com/api-keys).
2. Buka aplikasi → jendela **MESIN & PENYEDIA AI** muncul otomatis bila key belum diisi:
   - Pilih **GEMINI LIVE**, tempel API key, klik **SIMPAN & TERAPKAN**.
   - Kunci disimpan terenkripsi (DPAPI di Windows) di `config/api_keys.json` — tidak pernah ditulis ke log atau paket rilis.
3. Tunggu status di bilah atas berubah dari **MEMULAI** menjadi **MENDENGARKAN**.
4. *(Opsional)* Pilih **RAKITAN SENDIRI** di jendela yang sama untuk memakai model lokal/offline:
   `llm_openai` (endpoint kompatibel-OpenAI), `stt_whisper`, dan TTS `edge` / `piper` / `elevenlabs` / `system`.
5. *(Opsional)* Hubungkan WhatsApp: **ATUR → WhatsApp & QR** → jalankan bridge → tampilkan QR → pindai dari **WhatsApp → Perangkat tertaut** di ponsel.
6. *(Opsional)* Aktifkan wake word, PIN layar kunci, atau autostart dari menu **ATUR**.

---

## Cara Menggunakan

### Pintasan Keyboard

| Tombol | Fungsi |
|---|---|
| **F4** | Bisu / aktifkan mikrofon |
| **F11** | Mode layar penuh |
| **ESC** | Hentikan suara Latoel atau tutup jendela aktif |
| **Ctrl+Space** (tahan) | Tekan-untuk-bicara (push-to-talk) |

### Dock Bawah

| Tombol | Fungsi |
|---|---|
| **ATUR** | Mesin & AI, Audio, WhatsApp & QR, Pengaturan Plugin, PIN, Autostart |
| **TAMPILAN** | Tema warna & inti visual (LATOEL, Logo, Giro, Kristal, Wajah) |
| **KEAHLIAN** | Peta keahlian di sekitar avatar |
| **PLUGIN** | Aktifkan/nonaktifkan atau kelola plugin lokal |
| **MEMORI** | Lihat atau hapus memori yang diingat asisten |
| **LAYAR** | Layar penuh (F11) |
| **TENTANG** | Versi, kredit pengembang, dan privasi lokal |
| **PETUNJUK** | Panduan interaktif yang dapat dibacakan |

### Contoh Perintah

- **Komputer:** "Buka Chrome", "Tutup Spotify", "Kecilkan volume", "Ambil screenshot", "Kecilkan jendela ke kiri".
- **Berkas & dokumen:** "Cari file yang berisi kata 'undangan' di folder Documents", "Buatkan laporan Word dari ringkasan ini", "Buatkan spreadsheet pengeluaran mingguan".
- **Web & riset:** "Cari berita terbaru tentang ...", "Ringkas video YouTube ini", "Riset mendalam tentang ...".
- **WhatsApp:** "Cek chat WhatsApp terbaru", "Cari kontak Budi", "Kirim pesan ke Budi: saya sudah sampai".
- **Pengingat & memori:** "Ingatkan saya besok jam 8 pagi untuk rapat", "Ingat format laporan favorit saya ringkas".
- **Keahlian:** "Apa saja keahlianmu?", "Tampilkan peta keahlian".

> Tindakan sensitif (menulis/menjalankan kode, mengirim pesan, menutup aplikasi) selalu memunculkan banner **KONFIRMASI / BATAL** dan tidak dieksekusi sebelum Anda menyetujuinya.

Petunjuk penggunaan lengkap: **[docs/PETUNJUK_PENGGUNAAN.md](docs/PETUNJUK_PENGGUNAAN.md)**.

---

## Daftar Keahlian (Tool & Plugin)

### Tool inti (dideklarasikan di `main.py`)

| Tool | Kegunaan |
|---|---|
| `system_status` | Status CPU, RAM, baterai, GPU, dan kesehatan sistem |
| `screen_process` | Melihat layar atau webcam (mengambil screenshot/analisis visual) |
| `close_camera` | Menutup kamera yang sedang aktif |
| `manage_monitor` | Memantau topik harian dan memberi kabar saat ada perkembangan |
| `vision_watch` | Pemantauan kamera berkelanjutan |
| `remember_fact`, `recall_memory`, `forget_memory`, `optimize_memory`, `save_memory` | Memori jangka panjang pribadi |
| `undo` | Membatalkan tindakan terakhir yang bisa dibatalkan |
| `tablet_mode` | Mode dock/tablet layar sentuh |
| `shutdown_latoel` | Mengakhiri sesi Latoel Nexus |

### Aksi (`actions/` — otomatis dimuat sebagai tool)

`background_tasks` (agen `researcher` / `general`), `background_monitor`, `browser_control`, `code_helper`, `computer_control`, `computer_settings`, `desktop`, `dev_agent`, `file_controller`, `file_processor`, `game_updater`, `open_app`, `proactive`, `reminder`, `routines`, `screen_processor`, `send_message`, `system_monitor`, `video_player`, `weather_report`, `web_search`, `window_control`, `youtube_video`, `nexus_ui`.

### Plugin (`plugins/` — aktif otomatis)

| Plugin | Kegunaan |
|---|---|
| `baca_youtube` | Membaca & meringkas video YouTube dari URL/ID (transkrip atau analisis audio-visual) |
| `buat_laporan_word` | Membuat dokumen Word (`.docx`) laporan resmi lengkap dengan kop, ringkasan, dan poin isi |
| `deep_research` | Riset mendalam multi-tahap di latar belakang, menghasilkan laporan terstruktur `.docx` |
| `document_review` | Menelaah isi dokumen di layar: inti, komitmen, dan poin penting sebelum disetujui |
| `drive_link_manager` | Unggah berkas/folder ke Google Drive (Apps Script) dan cari berkas di dalamnya |
| `excel_writer` | Membuat berkas Excel `.xlsx` dari deskripsi (header, data, total, grafik) |
| `pencari_isi_dokumen` | Mencari kata kunci di dalam dokumen PDF/Word/Excel/TXT/gambar (OCR + cache) |
| `peta_keahlian` | Membuka/menutup/berpindah halaman Peta Keahlian di sekitar avatar |
| `pindai_dokumen` | Memindai folder lokal dan menampilkan daftar berkas dokumen beserta ukurannya |
| `whatsapp` | Baca/kirim pesan WhatsApp pribadi via `whatsapp-bridge` lokal |

Helper & template: `plugins/_template.py` (contoh pembuatan plugin baru). `plugins/xlsx.full.min.js` (SheetJS, Apache-2.0) dipakai untuk fitur ekspor Excel.
`user_plugins/` disediakan untuk plugin pribadi Anda — isi folder ini tidak ikut ke repositori.

> **Catatan:** modul pipeline konten Dikdaya/Studio Motion Grafis (`dikdaya_folder_konten`, `dikdaya_naskah_berita`, `naskah_srikandi`, `studio_motion_grafis`) dan bahan referensi `references/studio-motion-grafis/` **tidak disertakan** di repositori ini.

---

## Struktur Proyek

```text
Latoel Nexsus/
├── main.py                  # Loop sesi suara (asyncio) + deklarasi tool inti
├── ui.py                    # JarvisUI — jembatan thread-safe ke GUI
├── setup.py                 # Pemasang dependensi (Windows/macOS/Linux)
├── Jalankan_Latoel_Nexus.vbs
├── requirements.txt
├── gui/                     # Jendela utama (MainWindow), HUD, overlay, tema, widget
├── core/                    # Inti: gemini, paths, logging, memori, tugas, rutinitas, safety
│   ├── tasks/               # Task engine & agen latar (researcher, general)
│   └── routines/            # Rutinitas terjadwal
├── actions/                 # Aksi/tool yang dimuat otomatis
├── plugins/                 # Plugin lokal (aktif otomatis)
├── agents/                  # Definisi agen latar (*.md)
├── providers/               # Pipeline STT/LLM/TTS alternatif (Rakit Sendiri)
├── dashboard/               # Dasbor ponsel LAN lokal (FastAPI)
├── models/                  # Model ONNX wajah & tangan (SFace, YuNet, MediaPipe)
├── assets/                  # Ikon, logo, avatar hologram
├── config/                  # Pengaturan runtime (api_keys.json tidak ikut repo)
├── memory/                  # Memori & pengaturan (runtime, tidak ikut repo)
├── locales/                 # Teks antarmuka (id/en)
├── docs/                    # Dokumentasi & tangkapan layar
├── tests/                   # Tes offline pipeline audio
├── tools/                   # Skrip bantu pengembang
├── whatsapp-bridge/         # Biner jembatan WhatsApp (Go)
├── installer.iss            # Skrip Inno Setup 6
├── latoel_nexus.spec        # Spesifikasi PyInstaller
├── build_installer.bat      # Build installer Windows sekali klik
├── ABOUT.md                 # Lisensi, atribusi & pernyataan perubahan
├── PETUNJUK_RILIS_DAN_INSTALASI.md
├── README.md
├── CHANGELOG.md · SECURITY.md · CONTRIBUTING.md
└── LICENSE
```

---

## Keamanan & Privasi

- **Data lokal** — API key (terenkripsi DPAPI/AES-GCM), memori, pengaturan, dan berkas pengguna disimpan di folder aplikasi (`config/`, `memory/`). Tidak ada telemetri atau akun cloud Latoel Nexus.
- **Gerbang konfirmasi** — tindakan berisiko memerlukan persetujuan eksplisit di layar (fokus default pada **BATAL**).
- **Berkas sensitif tidak ikut repo/rilis** — `config/api_keys.json`, `config/certs/`, sesi WhatsApp, `.env`, `*.log`, `*.db`, dan cadangan dikecualikan lewat `.gitignore`, `latoel_nexus.spec` (hanya `*.ico` dari `config/`), dan `installer.iss`.
- **Dasbor ponsel** — berjalan di jaringan LAN lokal (default HTTP di port 8000; HTTPS opsional di port 8001 bila `dashboard_https: true` dan sertifikat tersedia di `config/certs/`), dilengkapi header keamanan HTTP (`CSP`, `nosniff`, `X-Frame-Options: DENY`), kode pairing/token (TTL 12 jam), rate-limit login, serta enkripsi AES-256-GCM saat berada dalam konteks aman (HTTPS).
- **Layar kunci & PIN** — melindungi akses ke asisten di komputer bersama.

Melaporkan celah keamanan: lihat **[SECURITY.md](SECURITY.md)**.

---

## Build & Rilis

Prasyarat build: `.venv` dengan Python 3.11+ (diuji dengan 3.15.2), `pyinstaller`, dan **Inno Setup 6** terpasang.

```bat
build_installer.bat
```

Langkah yang dijalankan skrip:
1. `python -m PyInstaller latoel_nexus.spec --noconfirm --clean` → `dist\LatoelNexus\LatoelNexus.exe` + `_internal\`
2. `ISCC.exe installer.iss` → `dist\installer\LatoelNexusSetup.exe`

Detail prasyarat, checklist rilis, instalasi senyap, dan langkah unggah ke GitHub ada di **[PETUNJUK_RILIS_DAN_INSTALASI.md](PETUNJUK_RILIS_DAN_INSTALASI.md)**. Perubahan tiap versi dicatat di **[CHANGELOG.md](CHANGELOG.md)**.

---

## Dokumentasi Lain

| Berkas | Isi |
|---|---|
| [PETUNJUK_RILIS_DAN_INSTALASI.md](PETUNJUK_RILIS_DAN_INSTALASI.md) | Instalasi installer Windows (bergambar), instalasi dari sumber, build, rilis & unggah GitHub, pemecahan masalah |
| [docs/PETUNJUK_PENGGUNAAN.md](docs/PETUNJUK_PENGGUNAAN.md) | Panduan pemakaian sehari-hari: pintasan, menu, perintah, WhatsApp, keamanan |
| [docs/FAQ.md](docs/FAQ.md) | Pertanyaan umum & pemecahan masalah |
| [docs/PANDUAN_PENGEMBANG.md](docs/PANDUAN_PENGEMBANG.md) | Arsitektur, alur kerja, cara menambah plugin/tool, pengujian |
| [ABOUT.md](ABOUT.md) | Lisensi, atribusi, pernyataan perubahan dari Mark-LVIII, komponen pihak ketiga |
| [CHANGELOG.md](CHANGELOG.md) | Riwayat versi |
| [SECURITY.md](SECURITY.md) | Kebijakan keamanan & pelaporan celah |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Panduan kontribusi |
| [docs/README_MARK_LVIII_UPSTREAM.md](docs/README_MARK_LVIII_UPSTREAM.md) | README asli upstream Mark-LVIII (arsip) |
| [AGENTS.md](AGENTS.md) | Aturan teknis untuk agen/kontributor yang mengubah kode |
| [LICENSE](LICENSE) | Teks lisensi CC BY-NC 4.0 (berkas asli Mark-LVIII) |

---

## Lisensi & Atribusi

Latoel Nexus dilisensikan di bawah **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)** — boleh digunakan, disalin, dibagikan, dan dimodifikasi **hanya untuk kepentingan non-komersial**, dengan atribusi yang layak. Penggunaan komersial membutuhkan izin tertulis dari pemilik hak cipta.

Atribusi yang dicantumkan saat membagikan salinan:

> Latoel Nexus — dibuat berdasarkan Mark-LVIII (MARK 58) oleh FatihMakes (<https://github.com/FatihMakes/Mark-LVIII>), lisensi CC BY-NC 4.0. Dimodifikasi oleh Latoel Diningrat. Karya ini dilisensikan di bawah CC BY-NC 4.0 (<https://creativecommons.org/licenses/by-nc/4.0/>). Hanya untuk penggunaan non-komersial.

Sertakan berkas `LICENSE` dan `ABOUT.md` bersama aplikasi. Komponen pihak ketiga (model bawaan, SheetJS, whatsmeow, pustaka Python) mengikuti lisensi masing-masing — lihat [ABOUT.md](ABOUT.md).

---

**Pengembang:** Latoel Diningrat (2027) · [GitHub @latoel](https://github.com/latoel) · **Berdasarkan karya:** FatihMakes — [Mark-LVIII](https://github.com/FatihMakes/Mark-LVIII)
