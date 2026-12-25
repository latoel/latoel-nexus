# Template Prompt untuk Update di Proyek AMI

Perbarui/jalankan alur pengolahan naskah dan manifest video di proyek AMI berdasarkan bahan berita **Dinas Pendidikan dan Kebudayaan (Dinas Dikdaya) Kabupaten Probolinggo** berikut ini.

### Aturan Utama Narasi & Output
1. **Gaya Bahasa & Hook:** Awali Babak 1 (`pembuka`) dengan **hook** yang relevan, hangat, dan langsung menangkap perhatian audiens sejak detik pertama, namun tetap menjaga ketepatan data serta identitas resmi Dinas Dikdaya Kabupaten Probolinggo. Hindari gaya birokratis/berita standar yang kaku.
2. **Fokus Berbasis Outcome:** Arahkan alur narasi dari sekadar aktivitas/kegiatan menuju **hasil nyata, manfaat langsung bagi warga/peserta didik/guru/satuan pendidikan, serta dampak jangka panjang** bagi mutu pendidikan dan kebudayaan di Kabupaten Probolinggo.
3. **Struktur 5 Babak:** Susun alur menjadi 5 babak berurutan:
   - `id: 1` (`pembuka`): Hook + outcome utama program/capaian.
   - `id: 2` (`konten`): Rincian teknis/nominal/mekanisme/sasaran utama + ketepatan sasaran.
   - `id: 3` (`konten`): Landasan kebijakan/standar/skema/arah penguatan sistem & kompetensi.
   - `id: 4` (`konten`): Dampak langsung yang dirasakan di lapangan / perubahan perilaku / manfaat nyata.
   - `id: 5` (`penutup`): Outcome jangka panjang bagi generasi/masyarakat Probolinggo + ajakan berbagi informasi.
4. **Aturan Teks Layar & Poin Kunci:**
   - `judul_layar`: Ringkas, tegas, maksimal 3–6 kata.
   - `teks_layar`: 2 baris punchy (`\n`) untuk headline visual di layar.
   - `poin_kunci`: 3 butir ringkas per babak yang menonjolkan fakta inti dan outcome.
5. **Sinkronisasi File:** Perbarui sekaligus hasilkan file-file berikut sesuai isi narasi terbaru:
   - `vo-tts-dot.txt`: Narasi per babak dipisahkan satu baris kosong, siap dibacakan TTS.
   - `subtitle-eyd.txt`: Pemenggalan kalimat rapi sesuai kaidah EYD/bahasa baku yang enak dibaca di layar.
   - `timestamps.json`: Estimasi linimasa per babak (`fps: 30`, `mulai_detik`, `durasi_detik`, `selesai_detik`, `mulai_frame`, `selesai_frame`, `total_durasi_detik`) dengan catatan bahwa timing final mengikuti durasi audio TTS aktual saat render.
   - `remotion_manifest.json`: Pertahankan struktur skema, path aset/logo, `tema_warna`, `tanggal`, `lokasi`, `profil`, dan flag `tanpa_foto` / `foto_index` yang sesuai dengan folder liputan aktif, lalu perbarui `judul_utama`, `ringkasan_outcome`, `gaya_narasi`, dan seluruh array `babak`.

### Bahan Berita Sumber
[TEMPELKAN DRAFT LAPORAN KEGIATAN / SIARAN PERS / CATATAN BERITA DI SINI]

### Parameter Opsional (Sesuaikan Bila Perlu)
- Tanggal liputan (`YYYYMMDD`): [ISI TANGGAL, misal: 20261216]
- Lokasi utama: [ISI LOKASI, misal: Kabupaten Probolinggo]
- Tema warna (`dark_studio` / `emerald_bounce` / `studio_motion` / `sage_cream` / `royal_lavender`): [ISI TEMA]
- Mode visual / foto (`ada_foto: true/false`, mapping `foto_index` / `tanpa_foto` / `varian`): [ISI JIKA PERLU]