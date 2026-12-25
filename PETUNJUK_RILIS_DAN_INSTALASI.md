# Petunjuk Rilis & Instalasi — Latoel Nexus

Dokumen ini memandu **pengguna akhir** memasang Latoel Nexus di Windows, dan **pengembang** membangun, memverifikasi, serta merilis installer ke GitHub.

| | |
|---|---|
| Produk | Latoel Nexus |
| Versi dokumen | 1.0 (sesuai aplikasi `1.0.0`) |
| Platform rilis | Windows 10/11 64-bit |
| Paket rilis | `LatoelNexusSetup.exe` (Inno Setup 6, per-user, tanpa admin) |
| Lisensi | CC BY-NC 4.0 — hanya non-komersial (lihat [`ABOUT.md`](ABOUT.md)) |
| Repositori | <https://github.com/latoel/Latoel-Nexus> · Profil: <https://github.com/latoel> |

## Daftar Isi

1. [Ringkasan Rilis](#1-ringkasan-rilis)
2. [Persyaratan](#2-persyaratan)
3. [Instalasi Installer Windows (Pengguna)](#3-instalasi-installer-windows-pengguna)
4. [Persiapan Pertama Kali](#4-persiapan-pertama-kali)
5. [Instalasi dari Kode Sumber](#5-instalasi-dari-kode-sumber)
6. [Build Installer (Pengembang)](#6-build-installer-pengembang)
7. [Verifikasi Pasca-Build](#7-verifikasi-pasca-build)
8. [Checklist Rilis & Publikasi](#8-checklist-rilis--publikasi)
9. [Unggah ke GitHub Pertama Kali (Wajib Dibaca)](#9-unggah-ke-github-pertama-kali-wajib-dibaca)
10. [Pemecahan Masalah](#10-pemecahan-masalah)
11. [Uninstal & Data Pengguna](#11-uninstal--data-pengguna)

---

## 1. Ringkasan Rilis

Setiap rilis Latoel Nexus terdiri dari:

| Artefak | Lokasi | Keterangan |
|---|---|---|
| Installer Windows | `dist\installer\LatoelNexusSetup.exe` | ±207 MB; **diunggah ke GitHub Releases**, bukan ke repositori |
| Aplikasi hasil build | `dist\LatoelNexus\LatoelNexus.exe` + `_internal\` | Onedir PyInstaller; hanya sumber untuk installer |
| Catatan rilis | `CHANGELOG.md` | Riwayat perubahan tiap versi |
| Dokumen wajib | `LICENSE`, `ABOUT.md`, `README.md` | Wajib disertakan/ditautkan saat membagikan |

**Yang tidak pernah dibundel/diunggah:**

- `config/api_keys.json`, `config/certs/`, `config/whatsapp_bridge.log`, `.env*`
- `config/whatsapp_web/`, `whatsapp-bridge/store/` (sesi WhatsApp pribadi)
- `memory/*.db`, `memory/long_term.json`, `memory/routines.json`, `config/project_briefs/`
- `*.log`, `*.tmp`, `*.bak`, `*.bak_*`, `*.broken-*`, `__pycache__/`
- `dist/`, `build/`, `.venv/`, `_backup_fresh_reset/`, `_backup_modul_dinas/`

Pengecualian ini dijaga di tiga lapis: `.gitignore` (repositori), `latoel_nexus.spec` (hanya `config/*.ico` yang masuk paket), dan `installer.iss` (excludes saat menyalin).

## 2. Persyaratan

### Pengguna (installer)

| Komponen | Kebutuhan |
|---|---|
| Sistem operasi | Windows 10 atau 11, 64-bit |
| Ruang disk | ±640,9 MB ruang kosong (ukuran terpasang) |
| Hak akses | Tidak perlu admin — terpasang per pengguna di `%LOCALAPPDATA%\Latoel Nexus` |
| Audio | Mikrofon + speaker/headset |
| Internet | Untuk mode Gemini Live, riset web, dan pembaruan online |
| API key | Google Gemini API key (gratis di <https://aistudio.google.com/apikey>) — atau mode **Rakit Sendiri** untuk pipeline lokal/offline |

### Pengembang (dari sumber / build)

| Komponen | Kebutuhan |
|---|---|
| Python | 3.11–3.13 (direkomendasikan; `setup.py` memberi peringatan bila lebih baru). Build 1.0.0 berhasil juga di Python 3.15.2 |
| Dependensi | `requirements.txt` (dipasang oleh `setup.py`) |
| PyInstaller | `python -m pip install pyinstaller` (hanya untuk build) |
| Inno Setup | **Inno Setup 6** — `ISCC.exe` (hanya untuk build installer) |
| Node.js | Tidak diperlukan untuk aplikasi inti |

## 3. Instalasi Installer Windows (Pengguna)

1. **Unduh** `LatoelNexusSetup.exe` dari halaman **[Releases](https://github.com/latoel/Latoel-Nexus/releases)** repositori.
2. **Jalankan installer.** Jika Windows SmartScreen menampilkan peringatan (installer belum ditandatangani secara digital), pilih **More info → Run anyway**.
3. **Pilih lokasi instalasi.** Default: `C:\Users\<Nama>\AppData\Local\Latoel Nexus`. Lokasi ini sengaja per-pengguna agar `config\`, `memory\`, dan aset bisa ditulis tanpa hak admin. Klik **Next**.

   ![Pilih folder instalasi](docs/images/Instalasi/01.png)

4. **Pilih tugas tambahan** (opsional):
   - **Buat shortcut di Desktop** — aktif secara default.
   - **Jalankan otomatis saat Windows mulai** — tidak aktif secara default.

   ![Tugas tambahan](docs/images/Instalasi/02.png)

5. **Siap dipasang.** Periksa ringkasan, lalu klik **Install**.

   ![Siap dipasang](docs/images/Instalasi/03.png)

6. **Tunggu proses ekstraksi** selesai (beberapa saat, tergantung disk).

   ![Proses instalasi](docs/images/Instalasi/04.png)

7. **Selesai.** Biarkan **Jalankan Latoel Nexus sekarang** tercentang bila ingin langsung membuka aplikasi, lalu klik **Finish**.

   ![Instalasi selesai](docs/images/Instalasi/05.png)

### Instalasi senyap (opsional, untuk admin/IT)

Inno Setup mendukung mode senyap:

```bat
LatoelNexusSetup.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
```

Contoh dengan opsi shortcut & autostart:

```bat
LatoelNexusSetup.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /TASKS="desktopicon,startup"
```

Lokasi tetap bisa diatur dengan `/DIR="D:\Aplikasi\Latoel Nexus"`.

### Apa yang terpasang

```text
%LOCALAPPDATA%\Latoel Nexus\
├── LatoelNexus.exe
├── _internal\              # dependensi Python, model, plugin, locale
├── assets\                 # ikon, logo, avatar hologram
├── config\                 # pengaturan runtime (api_keys.json dibuat saat dipakai)
├── memory\                 # memori & rutinitas (runtime)
├── user_plugins\           # tempat plugin pribadi Anda
└── whatsapp-bridge\        # jembatan WhatsApp (store\ dibuat saat ditautkan)
```

Log runtime: `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log` (rotating).

## 4. Persiapan Pertama Kali

1. Saat pertama dibuka tanpa API key, jendela **MESIN & PENYEDIA AI** muncul otomatis:

   ![Mesin & Penyedia AI](docs/images/Instalasi/06.png)

2. Pilih **GEMINI LIVE** (disarankan), tempel API key Gemini Anda, lalu klik **SIMPAN & TERAPKAN**.
   - Dapatkan key gratis di <https://aistudio.google.com/apikey>.
   - Key disimpan terenkripsi (DPAPI di Windows) di `config\api_keys.json`; tidak pernah ditulis ke log.
3. Tunggu status di bilah atas berubah dari **MEMULAI** → **MENDENGARKAN**. Setelah itu Anda bisa langsung bicara dalam Bahasa Indonesia.
4. *(Opsional)* Pilih **RAKITAN SENDIRI** untuk memakai model lokal/offline (LLM kompatibel-OpenAI, STT Whisper, TTS Edge/Piper/ElevenLabs/System).
5. *(Opsional)* Hubungkan WhatsApp lewat **ATUR → WhatsApp & QR**.
6. *(Opsional)* Atur **Tampilan**, **Peta Keahlian**, **Plugin**, **Memori**, **PIN**, dan **Autostart** dari dock bawah.

Panduan pemakaian lengkap: [`docs/PETUNJUK_PENGGUNAAN.md`](docs/PETUNJUK_PENGGUNAAN.md).

## 5. Instalasi dari Kode Sumber

Untuk pengguna teknis yang ingin menjalankan langsung dari repositori (tanpa installer):

```powershell
git clone https://github.com/latoel/Latoel-Nexus.git "Latoel Nexsus"
cd "Latoel Nexsus"

py -3.12 -m venv .venv
.\.venv\Scripts\python.exe setup.py     # pasang dependensi + browser Playwright
.\.venv\Scripts\python.exe main.py      # jalankan
```

Atau jalankan `Jalankan_Latoel_Nexus.vbs` (memakai `.venv\Scripts\pythonw.exe` bila ada; fallback ke `pythonw` di PATH).

Catatan `setup.py`:

- Memeriksa versi Python (minimal 3.11; peringatan bila lebih baru dari 3.13 — tetap lanjut).
- Memasang `requirements.txt` (penanda `sys_platform` memfilter paket khusus OS).
- Mengunduh browser Playwright `chromium` + `firefox`; bila gagal, hanya otomasi browser yang tidak tersedia.
- Menyarankan perbaikan `pywin32` bila registrasinya bermasalah.
- Tidak memasang wake word lokal (opsional, aktif dari dalam aplikasi).

Dari kode sumber, data (`config/`, `memory/`) berada di folder proyek — pastikan tidak ikut di-commit (sudah ada di `.gitignore`).

## 6. Build Installer (Pengembang)

### Prasyarat

- `.venv\Scripts\python.exe` sudah berisi dependensi aplikasi **dan** `pyinstaller`.
- **Inno Setup 6** terpasang (`ISCC.exe` di `Program Files (x86)\Inno Setup 6`, `Program Files`, `%LOCALAPPDATA%\Programs\Inno Setup 6`, atau PATH).
- Berkas `whatsapp-bridge/whatsapp-bridge.exe` tersedia (disertakan di repositori; 35,8 MB).

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
```

### Build sekali klik

```bat
build_installer.bat
```

Skrip tersebut menjalankan dua tahap:

1. **PyInstaller**
   ```bat
   .venv\Scripts\python.exe -m PyInstaller latoel_nexus.spec --noconfirm --clean
   ```
   Menghasilkan `dist\LatoelNexus\LatoelNexus.exe` + `dist\LatoelNexus\_internal\`.
   Spec: mode onedir, `console=False`, ikon `assets\window_icon.ico`, data `dashboard/static`, `locales`, `models`, `plugins`, `skills`, `references`, `assets`, serta **hanya berkas `*.ico` dari `config/`**.

2. **Inno Setup**
   ```bat
   ISCC.exe installer.iss
   ```
   Menghasilkan `dist\installer\LatoelNexusSetup.exe`.

### Detail konfigurasi installer (`installer.iss`)

| Pengaturan | Nilai |
|---|---|
| `MyAppVersion` | `1.0.0` |
| Direktori default | `{localappdata}\Latoel Nexus` |
| `PrivilegesRequired` | `lowest` (tanpa admin) |
| Arsitektur | 64-bit (`x64compatible`) |
| Kompresi | `lzma2` + solid compression |
| Task | `desktopicon` (default aktif), `startup` (default nonaktif) |
| Excludes | `*.log,*.tmp,*.bak,*.bak_*,*.broken-*,__pycache__\*,whatsapp-bridge\store\*` |

Keluaran `dist\` **tidak boleh di-commit** (sudah di `.gitignore`); unggah installer sebagai **GitHub Release asset**.

## 7. Verifikasi Pasca-Build

Jalankan sebelum merilis:

1. **Pastikan paket tidak membawa data sensitif:**

   ```powershell
   Get-ChildItem -Recurse dist\LatoelNexus\_internal\config
   # harus hanya berisi: latoel.ico, shortcut.ico

   Get-ChildItem -Recurse dist\LatoelNexus -Include api_keys.json,*.db,*.log,long_term.json,routines.json
   # harus kosong
   ```

2. **Uji bersih:** salin `dist\LatoelNexus` ke folder baru (atau pasang `LatoelNexusSetup.exe` sebagai pengguna baru) lalu jalankan.
   - Aplikasi terbuka, jendela **MESIN & PENYEDIA AI** muncul (bila belum ada key).
   - Isi API key → **SIMPAN & TERAPKAN** → status berubah ke **MENDENGARKAN**.
   - Uji **F4** (bisu/aktif), **F11** (layar penuh), **ESC** (hentikan suara), **Ctrl+Space** (push-to-talk).
   - Cek `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log` tidak berisi traceback.
   - Uji satu tool inti (mis. "apa status sistem?") dan satu plugin (mis. "tampilkan peta keahlian").
3. **Uji hasil installer:** ukuran wajar (±640 MB terpasang), shortcut & uninstaller dibuat, tidak ada berkas pribadi di `{app}\config` selain yang dibuat saat dipakai.
4. **Catat checksum** untuk halaman rilis:

   ```powershell
   Get-FileHash dist\installer\LatoelNexusSetup.exe -Algorithm SHA256
   ```

## 8. Checklist Rilis & Publikasi

### Sebelum build

- [ ] Naikkan versi di semua tempat:
  - `installer.iss` → `#define MyAppVersion "x.y.z"`
  - `gui/theme.py` → `APP_VERSION = "vX.Y"`
  - `gui/overlays.py` → `AboutOverlay._VERSION` (dialog Tentang)
  - `CHANGELOG.md` → tambah bagian versi baru
- [ ] Uji cepat dari sumber: `python main.py`; jalankan tes offline:
  ```powershell
  .\.venv\Scripts\python.exe tests\test_audio_pipeline.py
  ```
- [ ] Pastikan `git status` hanya berisi perubahan yang memang akan dirilis (tidak ada `api_keys.json`, `memory/`, `_backup_*`, `dist/`).

### Build & verifikasi

- [ ] Jalankan `build_installer.bat` sampai selesai tanpa error.
- [ ] Lakukan [Verifikasi Pasca-Build](#7-verifikasi-pasca-build).
- [ ] Hitung SHA-256 installer.

### Terbitkan rilis GitHub

1. Commit perubahan dan beri tag (contoh):
   ```bat
   git add -A
   git commit -m "Latoel Nexus v1.0.0"
   git tag -a v1.0.0 -m "Latoel Nexus v1.0.0"
   git push origin main --follow-tags
   ```
2. Buat rilis dan unggah installer sebagai aset (jangan commit `dist/`):
   ```bat
   gh release create v1.0.0 dist\installer\LatoelNexusSetup.exe ^
     --title "Latoel Nexus v1.0.0" ^
     --notes-file CHANGELOG.md
   ```
   Atau lewat GitHub web: **Releases → Draft a new release** → pilih tag `v1.0.0` → lampirkan `LatoelNexusSetup.exe` (+ berkas `.sha256`) → tulis catatan rilis dari `CHANGELOG.md` → **Publish release**.
3. Di deskripsi rilis, sertakan:
   - tautan `LICENSE` dan `ABOUT.md` (atribusi CC BY-NC 4.0),
   - daftar perubahan utama,
   - catatan bahwa aplikasi hanya untuk **penggunaan non-komersial**,
   - checksum SHA-256 installer.

## 9. Unggah ke GitHub Pertama Kali (Wajib Dibaca)

> **Peringatan keamanan:** commit baseline (`ec1830e Baseline Latoel Nexus v1.0`) masih menyimpan:
> - **`VSCODEProyek.code-workspace` berisi API key `qwen-code.apiKey`** — kunci ini **wajib dianggap bocor**: cabut/rotasi di penyedianya sebelum repo dipublikasikan;
> - `config/api_keys.json` (key Gemini terenkripsi DPAPI, tetap data pribadi),
> - `memory/routines.json`, `cloud_state/weather_cache.json` (lokasi pribadi),
> - `memory/ami_long_term.db-shm` / `-wal`, `Documents/LatoelNexus/*.docx`, dan laporan `AUDIT_*.md`.
>
> File-file itu sudah dihapus di *working tree*, tetapi **masih ada di riwayat Git**. Karena repositori ini baru memiliki satu commit, cara paling bersih adalah memulai riwayat baru dari working tree yang sudah bersih.

### Langkah aman (riwayat bersih)

1. **Cadangkan** folder `.git` lama (opsional, di luar repo) dan pastikan semua berkas yang ingin dipertahankan ada di working tree.
2. Hapus jejak berkas sensitif yang masih ter-track dari indeks:
   ```bat
   git rm --cached config/api_keys.json memory/routines.json cloud_state/weather_cache.json ^
     memory/ami_long_term.db-shm memory/ami_long_term.db-wal ^
     backup/actions/flight_finder.py
   ```
   (Berkas `Documents/`, `AUDIT_*.md`, dan `VSCODEProyek.code-workspace` sudah berstatus terhapus — pastikan ikut di-stage dengan `git add -A`.)
3. Buat riwayat baru tanpa commit lama:
   ```bat
   git checkout --orphan rilis-bersih
   git add -A
   git status                          :: periksa daftar berkas sebelum commit
   git commit -m "Latoel Nexus v1.0.0"
   git branch -D master
   git branch -m main
   ```
4. Buang objek lama agar tidak ikut terbawa:
   ```bat
   git reflog expire --expire=now --all
   git gc --prune=now --aggressive
   ```
5. Periksa ulang tidak ada berkas sensitif:
   ```bat
   git ls-files | findstr /i "api_keys .env token secret .db .docx code-workspace AUDIT"
   ```
   (Hasil yang wajar: `core/secretstore.py`, `models/*`, tidak ada `config/api_keys.json`.)
6. Buat repositori baru di GitHub (kosong, tanpa README/LICENSE), lalu:
   ```bat
   git remote add origin https://github.com/latoel/Latoel-Nexus.git
   git push -u origin main
   ```
   *(Sesuaikan nama repositori bila berbeda; profil GitHub: <https://github.com/latoel>.)*
7. **Cabut/rotasi** API key `qwen-code` yang pernah tersimpan di `VSCODEProyek.code-workspace`, meskipun riwayat lama sudah dibuang.
8. Buat **Release** `v1.0.0` dan unggah `LatoelNexusSetup.exe` + checksum (lihat [bagian 8](#8-checklist-rilis--publikasi)).

### Pengaturan repositori yang disarankan

- **Description:** `Asisten AI pribadi untuk Windows berbahasa Indonesia — turunan Mark-LVIII (CC BY-NC 4.0).`
- **Topics:** `ai-assistant`, `windows`, `python`, `pyqt6`, `gemini`, `voice-assistant`, `indonesian`, `latoel-nexus`
- **Issues:** aktif. **Wiki:** opsional (dokumentasi sudah di `docs/`).
- **About → License:** `CC BY-NC 4.0` (dikenali dari `LICENSE`).
- **Security:** aktifkan *Private vulnerability reporting* (lihat `SECURITY.md`).
- Jangan mencentang "Add .gitignore/License" saat membuat repo — keduanya sudah ada.

### Catatan tentang `whatsapp-bridge.exe` (35,8 MB)

Biner ini ter-track di repositori. GitHub menerima berkas < 100 MB, tetapi repositori akan besar. Pilihan:

- biarkan (paling sederhana), atau
- pindahkan ke **Git LFS**, atau
- hapus dari repo dan unggah sebagai aset Release terpisah — namun `installer.iss` dan build dari sumber memerlukannya di `whatsapp-bridge\whatsapp-bridge.exe`.

## 10. Pemecahan Masalah

| Gejala | Penyebab umum | Solusi |
|---|---|---|
| `Python .venv tidak ditemukan` saat build | `.venv` belum dibuat | Buat venv lalu `pip install -r requirements.txt` + `pip install pyinstaller` |
| `Build PyInstaller gagal` | PyInstaller belum ada / dependensi kurang | `.\.venv\Scripts\python.exe -m pip install pyinstaller` lalu ulangi |
| `Lokasi ISCC.exe ... tidak ditemukan` | Inno Setup 6 belum terpasang | Pasang Inno Setup 6 atau jalankan `ISCC.exe installer.iss` manual |
| `setup.py` menolak Python | Versi < 3.11 | Pasang Python 3.11–3.13 dan jalankan `py -3.12 setup.py` |
| Peringatan Python > 3.13 | Hanya peringatan | Tetap lanjut; bila ada wheel yang belum tersedia, pakai 3.13 |
| Otomasi browser tidak jalan | Browser Playwright gagal diunduh | `.\.venv\Scripts\python.exe -m playwright install chromium firefox` |
| Aplikasi tidak mendengar | Mikrofon belum dipilih / dibisukan | **F4**, atau **ATUR → Audio** untuk memilih perangkat |
| Status tetap **MEMULAI** | API key salah/tidak ada / internet mati | **ATUR → Mesin & AI**, tempel ulang key, cek koneksi |
| SmartScreen memblokir installer | Installer belum ditandatangani | **More info → Run anyway** (verifikasi checksum rilis) |
| Tidak ada suara jawaban | Speaker/volume / TTS | Cek **ATUR → Audio**; coba mode Rakit Sendiri dan pilih TTS `system`/`edge` |
| WhatsApp tidak terhubung | Belum scan QR / bridge belum jalan | **ATUR → WhatsApp & QR** → jalankan bridge → tampilkan & pindai QR |
| Aplikasi gagal dibuka setelah update | Sisa proses lama | Tutup lewat Task Manager; jalankan ulang (aplikasi memakai kunci single-instance) |
| Perlu laporan bug | — | Sertakan isi `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log` (tanpa data sensitif) |

## 11. Uninstal & Data Pengguna

1. Buka **Settings → Apps → Installed apps → Latoel Nexus → Uninstall**, atau jalankan `unins000.exe` di folder instalasi.
2. Uninstaller menghapus program, tetapi **data pengguna bisa tersisa** agar tidak hilang:
   - `%LOCALAPPDATA%\Latoel Nexus\config\` — pengaturan & API key terenkripsi
   - `%LOCALAPPDATA%\Latoel Nexus\memory\` — memori & rutinitas
   - `%LOCALAPPDATA%\LatoelNexus\logs\` — log
   - `whatsapp-bridge\store\` — sesi WhatsApp
3. **Cadangkan** folder tersebut bila ingin memindahkan pengaturan, lalu hapus manual bila tidak diperlukan.
4. Untuk mencabut akses WhatsApp: buka WhatsApp di ponsel → **Perangkat tertaut** → hapus perangkat Latoel Nexus.

---

**Dokumen terkait:** [README.md](README.md) · [ABOUT.md](ABOUT.md) · [LICENSE](LICENSE) · [CHANGELOG.md](CHANGELOG.md) · [SECURITY.md](SECURITY.md) · [docs/PETUNJUK_PENGGUNAAN.md](docs/PETUNJUK_PENGGUNAAN.md) · [docs/FAQ.md](docs/FAQ.md) · [docs/PANDUAN_PENGEMBANG.md](docs/PANDUAN_PENGEMBANG.md)
