# Panduan Kontribusi — Latoel Nexus

Terima kasih atas minat Anda membantu Latoel Nexus. Sebelum berkontribusi, pahami dulu sifat proyek ini.

## Dasar lisensi & asal-usul

- Latoel Nexus adalah **karya turunan** dari **Mark-LVIII (MARK 58)** karya FatihMakes, berlisensi **CC BY-NC 4.0**.
- Semua kontribusi dianggap diberikan di bawah lisensi yang sama: **CC BY-NC 4.0 — hanya untuk penggunaan non-komersial**.
- Jangan menambahkan komponen, aset, atau kode yang lisensinya tidak kompatibel dengan CC BY-NC 4.0 atau yang melarang penggunaan non-komersial.
- Jangan menambahkan logo, kop, atau data milik instansi/lembaga tertentu ke bagian inti/netral aplikasi; gunakan konfigurasi/profil terpisah.

## Aturan wajib sebelum mengubah kode

Baca **[AGENTS.md](AGENTS.md)** terlebih dahulu. Ringkasnya:

1. **Threading** — `main.py` menjalankan sesi suara di thread asyncio; jendela (`gui/`) hidup di **Qt main thread**. Kode di `actions/` dan `plugins/` berjalan di **worker thread** dan **tidak boleh** membuat/menyentuh widget Qt (`QWidget`, `QDialog`, `QThread`, `QApplication`, dsb.). Gunakan metode thread-safe pada `player` (`write_log`, `show_content`, `show_quiz`, `show_review`, `show_video`).
2. **Tool/plugin** — jangan memulai program GUI terpisah lewat subprocess.
3. **Memanggil model** — selalu lewat `core.gemini` (`gemini.text`, `gemini.as_json`), tangani kemungkinan `None`/gagal dengan fallback.
4. **Plugin** — satu berkas `plugins/<nama>.py` dengan `PLUGIN` dict dan `run(parameters, player=None, session_memory=None) -> str`; **tidak boleh melempar exception**; kembalikan string pendek; kerja lambat di `threading.Thread`. Plugin baru aktif otomatis — jangan mengedit `config/api_keys.json` untuk mengaktifkannya.
5. **Aksi** — satu berkas `actions/<nama>.py` dengan dict `TOOL` (`name`, `description`, `parameters`, `handler`) yang ditemukan otomatis oleh `core/action_loader.py`.
6. **Konfigurasi** — `config/api_keys.json` hanya diubah lewat `memory/config_manager.py`, tidak pernah ditulis langsung.
7. **Utilitas** — gunakan pustaka yang sudah ada di `requirements.txt`; jangan menambah dependensi besar tanpa alasan kuat.
8. **Jendela** — perubahan UI hanya di thread Qt; sinyal baru di `MainWindow` (`gui/window.py`) + metode tipis di `JarvisUI` (`ui.py`); warna dari palet `C` di `gui/theme.py`; font dari `gui/style.py`.

## Menyiapkan lingkungan pengembangan

```powershell
git clone https://github.com/latoel/Latoel-Nexus.git "Latoel Nexsus"
cd "Latoel Nexsus"

py -3.12 -m venv .venv
.\.venv\Scripts\python.exe setup.py
.\.venv\Scripts\python.exe main.py
```

## Pengujian

- Tes offline pipeline audio (tanpa mikrofon/speaker/jaringan):
  ```powershell
  .\.venv\Scripts\python.exe tests\test_audio_pipeline.py
  ```
- Untuk perubahan UI: jalankan aplikasi dan uji alur utama di layar (buat jendela, kirim perintah teks, cek log di `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log`).
- Untuk perubahan build: jalankan `build_installer.bat` dan ikuti [Verifikasi Pasca-Build](PETUNJUK_RILIS_DAN_INSTALASI.md#7-verifikasi-pasca-build).

## Format commit & pull request

- Commit kecil dan fokus; jelaskan **mengapa** perubahan dibuat, bukan hanya apa.
- Jangan campur perubahan dokumentasi/format dengan perubahan perilaku bila bisa dipisah.
- PR harus menyertakan: ringkasan perubahan, cara pengujian, dan dampak ke pengguna.
- Jangan pernah menyertakan di commit/PR: API key, token, `.env`, `config/api_keys.json`, data memori pengguna, sesi WhatsApp, log, atau dokumen pribadi. Lihat [`SECURITY.md`](SECURITY.md).

## Melaporkan bug & usulan fitur

- Gunakan **Issues** repositori dengan menyertakan versi, langkah reproduksi, hasil yang diharapkan vs. aktual, dan potongan log yang relevan (sensor data pribadi).
- Untuk celah keamanan, ikuti [`SECURITY.md`](SECURITY.md) — jangan buka issue publik.

Terima kasih telah berkontribusi! 🙏
