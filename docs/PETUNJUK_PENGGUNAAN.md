# Petunjuk Penggunaan — Latoel Nexus

Panduan sehari-hari untuk memakai asisten setelah terpasang. Untuk instalasi, lihat [`../PETUNJUK_RILIS_DAN_INSTALASI.md`](../PETUNJUK_RILIS_DAN_INSTALASI.md).

## 1. Mengenal layar utama

| Bagian | Keterangan |
|---|---|
| **Bilah atas** | Nama Latoel Nexus, status sesi (**MEMULAI** → **MENDENGARKAN** → **BERBICARA** / **SLEEPING**), jam & tanggal |
| **Tengah** | Avatar hologram / inti visual |
| **Tab kiri `TUGAS`** | Daftar tugas latar belakang (agen riset/umum) beserta tombol **BERSIH**, **RUTIN**, dan tutup (×) |
| **Tab kanan `CHAT`** | Riwayat percakapan (panel **PERCAKAPAN**) dan tombol **ALIRAN** |
| **Kolom bawah tengah** | Kolom input teks + tombol mic, stop, dan **KIRIM** |
| **Kartu kiri bawah `SISTEM`** | Status CPU/RAM dan status jembatan WhatsApp (**WA STANDBY**) |
| **Kartu kanan bawah `CPU / MEMORI`** | Grafik pemakaian CPU & memori real-time |
| **Dock bawah** | **ATUR · TAMPILAN · KEAHLIAN · PLUGIN · MEMORI · LAYAR · TENTANG · PETUNJUK** |
| **Baris paling bawah** | Mode mesin (mis. `MESIN · GEMINI LIVE`), status mikrofon (`MIK · AKTIF`), versi protokol, dan petunjuk tombol (`F4 BISUKAN · F11 PENUH · ESC STOP`) |

## 2. Pintasan keyboard

| Tombol | Fungsi |
|---|---|
| **F4** | Bisu / aktifkan mikrofon |
| **F11** | Mode layar penuh |
| **ESC** | Hentikan suara Latoel atau tutup jendela aktif |
| **Ctrl+Space** (tahan) | Tekan-untuk-bicara (push-to-talk) |

> Push-to-talk dapat dinonaktifkan di **ATUR → Audio**.

## 3. Bicara atau mengetik

- **Suara:** saat status di bilah atas **MENDENGARKAN**, bicara langsung dalam Bahasa Indonesia. Bila Latoel sedang berbicara, Anda bisa memotongnya (barge-in).
- **Teks:** ketik di kolom bawah lalu tekan **KIRIM** atau Enter. Cocok saat ramai atau mikrofon tidak dipakai.
- **Hasil** muncul di panel **PERCAKAPAN**, sedangkan ringkasan visual (kartu, daftar, laporan, kuis) tampil di panel konten.

Contoh perintah:

| Kategori | Contoh |
|---|---|
| Musik & lagu | "Putar lagu ...", "Mainkan musik santai" |
| Menu & keahlian | "Tampilkan keahlian", "Buka peta keahlian", "Buka tampilan", "Buka memori" |
| Komputer & aplikasi | "Buka Chrome", "Tutup Spotify", "Kecilkan volume", "Ambil screenshot", "Kecilkan jendela ke kiri" |
| Berkas & dokumen | "Cari file yang berisi kata 'undangan' di folder Documents", "Buatkan laporan Word dari ringkasan ini" |
| Web & riset | "Cari berita terbaru tentang ...", "Ringkas video YouTube ini", "Riset mendalam tentang ..." |
| WhatsApp | "Cek chat WhatsApp terbaru", "Cari kontak Budi", "Kirim pesan ke Budi: saya sudah sampai" |
| Pengingat & memori | "Ingatkan saya besok jam 8 pagi untuk rapat", "Ingat format laporan favorit saya ringkas" |

## 4. Menu dock bawah

### ATUR
- **Mesin & Penyedia AI** — pilih **GEMINI LIVE** (tempel API key Gemini) atau **RAKITAN SENDIRI** (model lokal/offline); atur **TUGAS LATAR**, **KODING**, dan penyimpanan API key lain (Groq, OpenRouter, DeepSeek, OpenAI, dll.).
- **Audio** — pilih mikrofon & speaker, sensitivitas, tekan-untuk-bicara.
- **WhatsApp & QR** — jalankan jembatan WhatsApp, tampilkan QR, status koneksi.
- **Pengaturan Plugin** — atur opsi tiap plugin (mis. folder simpan laporan riset, URL Google Apps Script, unggah otomatis ke Google Drive). Tekan **SIMPAN** setelah mengubah.
- **PIN** — pasang/ubah PIN layar kunci.
- **Autostart** — jalankan saat Windows mulai.

### TAMPILAN
Pilih tema warna, latar, gerak, efek cahaya, dan inti visual: **LATOEL**, **Logo**, **Giro**, **Kristal**, **Wajah**.

### KEAHLIAN
Membuka **Peta Keahlian** — **24 keahlian** di sekitar avatar dalam **3 halaman utama** (+ **Kustom** opsional bila menambah pintasan lewat **+ TAMBAH**):
- **Halaman 1 — PLUGIN (9):** Ringkas YouTube, Buat Laporan Word, Penelitian, Cek Dokumen, Google Drive, Buat Excel, Cari Isi File, Scan Dokumen, WhatsApp *(pengontrol suara `peta_keahlian` berjalan di balik layar)*.
- **Halaman 2 — HARIAN (8):** Kamera & Layar, Putar YouTube, Putar Musik, Cari di Internet, Cek Cuaca, Pengingat, Kegiatan Otomatis, Atur Komputer.
- **Halaman 3 — DEV & FILE (7):** Rapikan File, Baca Lampiran, Buka Situs Web, Atur Jendela, Bantu Buat Kode, Buat Aplikasi, Kondisi Komputer.

Gunakan panah ‹ ›, tombol **+ TAMBAH**, atau suara (*"halaman 2"*, *"berikutnya"*, *"sebelumnya"*). Untuk menyalakan/mematikan plugin, buka menu **PLUGIN**.

### PLUGIN
Aktifkan/nonaktifkan plugin lokal, kelola plugin pribadi, dan buka pengaturan plugin.

### MEMORI
Lihat, cari, atau hapus hal yang diingat asisten (fakta pribadi, preferensi, ringkasan sesi sebelumnya).

### LAYAR
Masuk/keluar mode layar penuh (**F11**).

### TENTANG
Versi aplikasi, kredit pengembang (**Latoel Diningrat** — [github.com/latoel](https://github.com/latoel)), atribusi **Mark-LVIII (MARK 58)** oleh FatihMakes — CC BY-NC 4.0, dan tautan lisensi.

### PETUNJUK
Panduan interaktif enam tab — **MULAI**, **SUARA**, **KEAHLIAN**, **WHATSAPP**, **RISET & FILE**, **KEAMANAN** — dengan tombol **BACAKAN TOPIK INI** agar Latoel membacakannya.

## 5. Setup pertama kali

1. Saat dibuka tanpa API key, jendela **MESIN & PENYEDIA AI** muncul otomatis.
2. Pilih **GEMINI LIVE**, tempel API key dari <https://aistudio.google.com/api-keys>, klik **SIMPAN & TERAPKAN**.
3. Tunggu status berubah dari **MEMULAI** menjadi **MENDENGARKAN**.
4. *(Opsional)* Pilih **RAKITAN SENDIRI** untuk pipeline lokal/offline:
   - **LLM:** endpoint kompatibel-OpenAI (mis. Ollama/llama.cpp);
   - **STT:** Whisper;
   - **TTS:** Edge, Piper, ElevenLabs, atau System.
5. *(Opsional)* Masukkan nama panggilan Anda di memori agar Latoel menyapa dengan tepat.

## 6. WhatsApp

1. Klik **ATUR → WhatsApp & QR**.
2. Jalankan `whatsapp-bridge` (atau ucapkan "Jalankan bridge WhatsApp").
3. Bila status **PERLU SCAN QR**, klik tampilkan QR (atau ucapkan "Tampilkan QR WhatsApp").
4. Di ponsel: **WhatsApp → Perangkat tertaut → Tautkan perangkat** → pindai QR.
5. Setelah tersambung, jendela QR boleh disembunyikan — bridge tetap berjalan di latar belakang.
6. Untuk memutus: WhatsApp di ponsel → **Perangkat tertaut** → hapus perangkat, atau hapus `whatsapp-bridge\store\`.

> Mengirim pesan selalu melewati banner **KONFIRMASI** yang menampilkan penerima dan isi pesan.

## 7. Tugas latar, rutinitas, dan pengingat

- **Tugas latar** — minta pekerjaan panjang (riset, ringkasan video, menulis laporan); pekerjaan berjalan di panel **TUGAS** dan hasilnya masuk ke percakapan saat siap. Tugas dapat dihentikan dengan tombol × pada barisnya.
- **Rutinitas** — buka **TUGAS → RUTIN** atau minta "buat rutinitas ..."; tersedia rutinitas bawaan (briefing pagi, check-in, news watch) dan rutinitas buatan Anda.
- **Pengingat** — "Ingatkan saya besok jam 8 pagi untuk rapat" (memakai Windows Task Scheduler).
- **Pemantauan topik** — "Pantau berita tentang ..." (cek berkala, beri kabar saat ada perkembangan).

## 8. Keahlian yang bisa diminta

| Permintaan | Keahlian |
|---|---|
| "Ringkas video YouTube ini" | `baca_youtube` / `youtube_video` |
| "Riset mendalam tentang ..." | `deep_research` |
| "Cari kata ... di dokumen saya" | `pencari_isi_dokumen` |
| "Scan folder Documents" | `pindai_dokumen` |
| "Buatkan laporan Word ..." | `buat_laporan_word` |
| "Buatkan tabel Excel ..." | `excel_writer` |
| "Telaah dokumen ini" | `document_review` |
| "Unggah file ini ke Google Drive" | `drive_link_manager` |
| "Cek WhatsApp ..." | `whatsapp` |
| "Apa yang kamu bisa?" | `peta_keahlian` |

## 9. Keamanan

- **Gerbang konfirmasi** — sebelum menjalankan tindakan sensitif (menulis/mengubah/menjalankan kode, mengirim pesan/berkas, menutup aplikasi, aksi komputer berisiko), Latoel menampilkan banner **KONFIRMASI / BATAL** dan tidak mengeksekusi sebelum Anda menyetujui. Fokus default ada di **BATAL** agar aman bila Enter tidak sengaja tertekan.
- **Layar kunci & PIN** — atur di **ATUR → PIN**. PIN disimpan sebagai hash dan tidak ditampilkan ulang; catat di tempat aman.
- **Data lokal** — API key terenkripsi di `config/api_keys.json`; memori di `memory/`; log di `%LOCALAPPDATA%\LatoelNexus\logs\`. Tidak ada telemetri.
- **Dasbor ponsel** — buka dari menu yang menampilkan kode pairing/QR; berjalan di jaringan LAN lokal (default HTTP di port 8000; HTTPS opsional di port 8001 bila diaktifkan di konfigurasi beserta sertifikatnya). Jangan buka port 8000/8001 ke internet publik.

## 10. Tips

- Ucapkan perintah singkat dan jelas; sebut nama aplikasi bila mengendalikan jendela ("tutup Spotify", bukan "tutup itu").
- Untuk tugas berat, minta dijalankan di latar belakang lalu lanjutkan percakapan lain.
- Jika jawaban salah ingat, katakan "lupakan ..." atau kelola di **MEMORI**.
- Jika mikrofon tidak menangkap suara, cek baris bawah (`MIK · AKTIF`) dan **ATUR → Audio**.
- Banyak masalah umum dibahas di [`FAQ.md`](FAQ.md).
