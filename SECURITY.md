# Kebijakan Keamanan — Latoel Nexus

## Versi yang didukung

| Versi | Didukung |
|---|---|
| 1.0.x | ✅ |
| < 1.0 | ❌ |

## Melaporkan celah keamanan

**Jangan membuka celah keamanan sebagai issue publik.**

- Gunakan fitur **Private vulnerability reporting** di tab **Security** repositori GitHub ini, atau hubungi pengembang melalui **[github.com/latoel](https://github.com/latoel)**.
- Sertakan: versi aplikasi, langkah reproduksi, dampak yang mungkin, dan bagian kode yang terlibat.
- Jangan sertakan API key asli, token, isi pesan WhatsApp pribadi, atau data pribadi lain dalam laporan — gunakan contoh yang sudah disamarkan.
- Kami akan mengonfirmasi laporan dan memberi tahu saat perbaikan dirilis. Mohon beri waktu sebelum mempublikasikan detailnya.

## Model keamanan

Latoel Nexus dirancang **lokal di perangkat pengguna**:

- **Kredensial API** — disimpan di `config/api_keys.json` dalam bentuk terenkripsi (DPAPI di Windows melalui `core/secretstore.py`; AES-GCM untuk data lintas platform). Kunci tidak ditulis ke log dan tidak pernah dibundel ke paket rilis.
- **Data pengguna** — memori, pengaturan, log, dan sesi WhatsApp tersimpan di folder aplikasi (`config/`, `memory/`, `whatsapp-bridge/store/`) dan tidak dikirim ke server Latoel Nexus (tidak ada server seperti itu).
- **Gerbang konfirmasi** — tindakan sensitif (menulis/menjalankan kode, mengirim pesan/berkas, menutup aplikasi, aksi berisiko) menampilkan banner **KONFIRMASI / BATAL**; fokus default ada di **BATAL**.
- **Layar kunci & PIN** — PIN disimpan sebagai hash (PBKDF2) dan mengunci input/aplikasi sampai dimasukkan.
- **Dasbor ponsel** — berjalan di jaringan LAN lokal (default HTTP di port 8000; HTTPS opsional di port 8001 bila `dashboard_https: true` dan sertifikat tersedia di `config/certs/`). Dilindungi header keamanan (`CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`), kode pairing/token (TTL 12 jam), rate-limit login (6/5 menit), serta enkripsi AES-256-GCM saat berada dalam konteks aman (HTTPS). Jangan buka port 8000/8001 ke internet publik.
- **Kebersihan paket** — `latoel_nexus.spec` hanya menyertakan `*.ico` dari `config/`; `installer.iss` mengecualikan log, cadangan, `__pycache__`, dan `whatsapp-bridge\store`; `.gitignore` mengecualikan berkas rahasia dan data pribadi.

## Kebersihan rahasia untuk kontributor

Jangan pernah meng-commit:

- `config/api_keys.json`, `config/certs/`, `config/whatsapp_web/`, `.env`, `.env.*`
- `whatsapp-bridge/store/`, `*.db`, `memory/long_term.json`, `memory/routines.json`
- `*.log`, `*.bak*`, `*.broken-*`, `_backup_fresh_reset/`, `_backup_modul_dinas/`
- `*.code-workspace` atau berkas IDE lain yang memuat kunci API
- Dokumen pribadi (`Documents/`), tangkapan layar pribadi, atau data pelanggan

**.gitignore tidak melindungi berkas yang sudah ter-track.** Bila berkas rahasia sudah pernah di-commit:

1. **Cabut/rotasi** kunci atau token tersebut di penyedianya — menganggapnya bocor.
2. Hapus dari indeks: `git rm --cached <berkas>`.
3. Bersihkan riwayat (mis. riwayat baru via `git checkout --orphan`, atau `git filter-repo`) sebelum mendorong ke repositori publik.
4. Periksa ulang dengan `git ls-files`.

Langkah lengkap pembersihan repo sebelum unggah ke GitHub ada di [`PETUNJUK_RILIS_DAN_INSTALASI.md`](PETUNJUK_RILIS_DAN_INSTALASI.md) bagian 9.

## Batasan yang diketahui

- **Installer belum ditandatangani** — Windows SmartScreen dapat menampilkan peringatan. Verifikasi checksum SHA-256 yang diumumkan di halaman rilis.
- **Kunci API pihak ketiga** — kebocoran kunci di sisi pengguna adalah tanggung jawab pengguna; cabut segera di Google AI Studio atau penyedia lain.
- **Plugin pihak ketiga** — plugin yang Anda pasang sendiri (di `plugins/` atau `user_plugins/`) berjalan dengan hak akses aplikasi; hanya pasang plugin dari sumber yang Anda percayai.
- **Dasbor ponsel** — hanya untuk jaringan lokal yang tepercaya; jangan meneruskan port 8000/8001 ke internet publik.
- **Lisensi** — PyQt6 (GPL-3.0) dan komponen pihak ketiga lain memiliki lisensinya sendiri; lihat [`ABOUT.md`](ABOUT.md).
- **Lingkup di luar kebijakan ini** — akses fisik ke komputer, rekayasa sosial, dan penyalahgunaan layanan pihak ketiga (Google, WhatsApp, dsb.).
