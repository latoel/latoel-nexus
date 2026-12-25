# FAQ & Pemecahan Masalah — Latoel Nexus

Pertanyaan yang paling sering muncul saat memasang dan memakai Latoel Nexus. Untuk langkah instalasi lihat [`../PETUNJUK_RILIS_DAN_INSTALASI.md`](../PETUNJUK_RILIS_DAN_INSTALASI.md); untuk pemakaian harian lihat [`PETUNJUK_PENGGUNAAN.md`](PETUNJUK_PENGGUNAAN.md).

## Umum

**Apa itu Latoel Nexus?**
Asisten AI pribadi untuk Windows 10/11 64-bit dengan antarmuka dan suara Bahasa Indonesia: mendengarkan lewat mikrofon, melihat layar, mengendalikan komputer, mencari di web, mengelola berkas, dan menjalankan tugas latar belakang. Lihat [`../ABOUT.md`](../ABOUT.md).

**Apakah gratis? Boleh dipakai untuk bisnis?**
Aplikasi ini gratis, tetapi berlisensi **CC BY-NC 4.0** — **hanya untuk penggunaan non-komersial** dan wajib mencantumkan atribusi kepada Mark-LVIII (MARK 58) karya FatihMakes. Untuk penggunaan komersial, Anda perlu izin dari pemegang hak. Lihat [`../LICENSE`](../LICENSE).

**Apakah data saya dikirim ke server Latoel Nexus?**
Tidak ada server Latoel Nexus. Pengaturan, memori, dan sesi tersimpan lokal di folder aplikasi. Yang keluar dari komputer Anda hanya permintaan ke penyedia AI yang Anda pilih (mis. Google Gemini) dan layanan yang Anda minta (web, WhatsApp, Google Drive).

**Apakah butuh API key?**
Untuk mode default **GEMINI LIVE**, ya — API key Google Gemini (gratis di <https://aistudio.google.com/apikey>). Tanpa key, mode **RAKITAN SENDIRI** memungkinkan pipeline lokal (LLM kompatibel-OpenAI, STT Whisper, TTS Edge/Piper/System).

**Apa bedanya "Rakit Sendiri" dengan Gemini Live?**
Gemini Live memakai satu koneksi real-time ke Google (paling sederhana, kualitas suara terbaik). Rakit Sendiri merangkai komponen terpisah (LLM + STT + TTS) untuk kebutuhan lokal/offline atau penyedia lain.

**Apakah bisa jalan di macOS/Linux?**
Target rilis resmi hanya Windows 10/11 64-bit.

## Instalasi

**Windows SmartScreen memblokir installer. Apakah aman?**
Installer belum ditandatangani secara digital, jadi SmartScreen menampilkan peringatan. Pilih **More info → Run anyway** dan cocokkan SHA-256 dengan yang diumumkan di halaman **Releases**.

**Apakah perlu hak admin?**
Tidak. Installer terpasang per pengguna di `%LOCALAPPDATA%\Latoel Nexus`.

**Di mana data aplikasi disimpan?**
- Program & aset: `%LOCALAPPDATA%\Latoel Nexus\`
- Pengaturan & API key terenkripsi: `config\`
- Memori & rutinitas: `memory\`
- Log: `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log`
- Sesi WhatsApp: `whatsapp-bridge\store\`

**Bagaimana menjalankan dari kode sumber?**
`py -3.12 -m venv .venv` → `.\.venv\Scripts\python.exe setup.py` → `.\.venv\Scripts\python.exe main.py` (atau `Jalankan_Latoel_Nexus.vbs`). Lihat bagian 5 di [`../PETUNJUK_RILIS_DAN_INSTALASI.md`](../PETUNJUK_RILIS_DAN_INSTALASI.md).

**`setup.py` bilang Python saya terlalu baru.**
`setup.py` mendukung Python 3.11–3.13. Python lebih baru hanya memberi **peringatan** dan tetap lanjut, tetapi bila ada wheel yang belum tersedia, gunakan Python 3.12 atau 3.13.

## Pemakaian

**Status di bilah atas tetap "MEMULAI".**
Biasanya API key salah/belum ada atau tidak ada koneksi. Buka **ATUR → Mesin & Penyedia AI**, tempel ulang API key, klik **SIMPAN & TERAPKAN**. Periksa juga log aplikasi.

**Latoel tidak mendengar suara saya.**
1. Cek baris bawah: harus `MIK · AKTIF`.
2. Tekan **F4** (bisu/aktifkan).
3. Buka **ATUR → Audio** dan pilih mikrofon yang benar.
4. Pastikan tidak ada aplikasi lain yang memakai mikrofon eksklusif.

**Tidak ada suara jawaban.**
Cek volume Windows dan pilihan speaker di **ATUR → Audio**. Pada mode Rakit Sendiri, coba TTS `system` atau `edge`.

**Mengetik lebih nyaman daripada bicara.**
Ketik di kolom bawah lalu **KIRIM** (atau Enter). Semua perintah juga bisa ditulis.

**Apa fungsi tombol F4, F11, ESC, Ctrl+Space?**
**F4** bisu/aktifkan mikrofon; **F11** layar penuh; **ESC** hentikan suara/tutup jendela aktif; tahan **Ctrl+Space** untuk push-to-talk.

**Latoel kadang memulai percakapan sendiri. Bisakah dimatikan?**
Itu fitur **proaktif** bawaan (pemeriksaan berkala saat sesi aktif, dengan jeda minimal ±20 menit). Saat ini belum ada sakelar khusus di antarmuka; bisukan mikrofon dengan **F4** atau akhiri sesi dengan **ESC** bila ingin tenang.

## Fitur

**Kenapa WhatsApp tidak menerima pesan?**
1. **ATUR → WhatsApp & QR → Jalankan bridge**.
2. Tunggu status **PERLU SCAN QR**, tampilkan QR, lalu pindai dari ponsel: **WhatsApp → Perangkat tertaut → Tautkan perangkat**.
3. Setelah tersambung, biarkan bridge berjalan di latar belakang.
4. Bila tetap gagal, tutup bridge lalu hapus `whatsapp-bridge\store\` untuk menautkan ulang.

**Apakah Latoel bisa mengirim pesan tanpa persetujuan saya?**
Tidak. Mengirim pesan/berkas memunculkan banner **KONFIRMASI / BATAL** (fokus default pada **BATAL**).

**Bot / dasbor ponsel tidak bisa dibuka.**
Dasbor berjalan HTTPS di port **8001** (port **8000** hanya mengalihkan) dengan sertifikat self-signed di jaringan lokal. Pastikan ponsel di Wi-Fi yang sama, buka `https://<IP-komputer>:8001`, terima peringatan sertifikat, dan masukkan kode pairing. Jangan meneruskan port ini ke internet.

**Kuis / laporan / panel konten tidak muncul.**
Panel konten tampil di tab kanan (**PERCAKAPAN**). Bila tetap kosong, cek log untuk traceback.

**Riset mendalam, ringkasan YouTube, atau otomasi browser gagal.**
Untuk otomasi browser pastikan Playwright sudah memasang browser:

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium firefox
```

Pada versi installer, browser Playwright tersedia di dalam paket; bila tetap gagal, periksa koneksi internet dan log.

**Apakah modul Dikdaya / Studio Motion Grafis ada di sini?**
Tidak. Modul pipeline konten instansi dipisahkan dari repositori ini (lihat [`../ABOUT.md`](../ABOUT.md) bagian "Pernyataan perubahan"). Yang tersisa hanya profil netral di `config/studio_motion_profiles/` dan bahan referensi di `references/studio-motion-grafis/`.

## Memori & data

**Bagaimana menghapus sesuatu yang diingat Latoel?**
Buka **MEMORI** dari dock lalu hapus butirnya, atau ucapkan "lupakan ...". Untuk menghapus seluruh memori, hentikan aplikasi lalu hapus berkas di folder `memory\` (setelah membuka cadangan bila perlu).

**Bagaimana memindahkan pengaturan ke komputer lain?**
Salin `config\` dan `memory\` dari komputer lama ke folder aplikasi di komputer baru. Catatan: di Windows API key dienkripsi dengan DPAPI milik akun pengguna, jadi key mungkin perlu dimasukkan ulang di komputer baru.

**Bagaimana melakukan reset total?**
Tutup aplikasi, cadangkan lalu hapus `config\api_keys.json`, `memory\` (kecuali yang ingin dipertahankan), dan `whatsapp-bridge\store\`. Saat dibuka lagi aplikasi kembali ke layar **MESIN & PENYEDIA AI**.

## Masalah lain

**Aplikasi tidak mau dibuka / muncul error "sudah berjalan".**
Latoel Nexus memakai kunci single-instance. Tutup proses `LatoelNexus.exe` yang masih tersisa lewat Task Manager, lalu jalankan ulang.

**Aplikasi terasa berat / CPU tinggi.**
Tutup panel grafik atau matikan gerak/efek di **TAMPILAN**, hentikan tugas latar yang tidak perlu, dan hindari mode **LIVE** saat GPU lemah.

**Bagaimana melaporkan bug?**
Buka **Issues** di repositori GitHub dengan menyertakan versi, langkah reproduksi, dan potongan log `%LOCALAPPDATA%\LatoelNexus\logs\latoel_nexus.log` yang relevan (sensor API key/data pribadi). Untuk celah keamanan, ikuti [`../SECURITY.md`](../SECURITY.md).
