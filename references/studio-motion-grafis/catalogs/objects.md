# Object kit

> **Art Direction v3 note (only when the brief says `Motion: v3`):** Apple/iOS-style widgets are bank entries J-01..J-11 in `catalogs/juicy.md` (Layer 3 UI on `#1E293B`, data-filled, script-adaptive); they count toward O-07 UI beats <= 25% and the "not the same family in consecutive beats" rule.

> **Art Direction v2 override (`art-direction-v2.md`):** entries below keep their meaning, motion and timing, but the look changes: humans/characters (O-02, siluet orang, bos dan pekerja) are solid-fill white (`#FFFFFF`/`#F0F6FF`) with colour attributes (staff `#38BDF8`, others `#FACC15`/`#F87171`/`#A16207`), never dark or transparent silhouettes; everyday/real-world props (O-15, O-23 etc.) use their true colours (WhatsApp `#25D366`, wood/coffee/cardboard brown + cream, problem `#EF4444`/`#F59E0B`); UI and screens (O-07, O-08) are data-filled (`#1E293B` card, `#38BDF8` border, real strings) - "wireframe terisi" means the shape fills with solid colour, not outline only. Prefer the literal scene over a symbolic icon.

Use: read only the selection index below, choose entries, then fetch each with `Grep pattern="^### O-18 " -A 8` on this file. Entry fields are in Indonesian; "Remotion:" lines are implementation hints.

## Selection index (23; ID family - cocok untuk)
O-01 Fisik dan mekanik - Proses, beban, pilihan, pengaman, penyederhanaan
O-02 Karakter dan ilustrasi - Peran, emosi, reaksi, cerita
O-03 Diagram dan seni data - Struktur, hierarki, proses, perbandingan, angka
O-04 Tipografi sebagai objek - Penekanan, larangan, pertanyaan, hitungan
O-05 Abstrak dan partikel - Perubahan wujud, suara, energi, konsep
O-06 Ruang dan isometrik - Sistem berlapis, bangunan, ruang kerja
O-07 UI dan layar - Hanya bila narasi membahas UI atau produk digital
O-08 Kode dan terminal - Hanya bila narasi menyebut kode atau command
O-09 Flash - Pemutus pola (bagian 8)
O-10 CTA - Penutup dan ajakan
O-11 Diorama dunia mini - Konsep besar dibuat kecil dan mudah dibaca
O-12 Alat dan perkakas - Membangun, memperbaiki, merancang
O-13 Kendaraan dan mesin - Perjalanan, kecepatan, proses
O-14 Alam dan organik - Pertumbuhan, emosi, perubahan
O-15 Benda sehari-hari - Relatable, humor, cerita
O-16 Retro dan analog - Nuansa, sinyal, suara
O-17 Ruang dan arsitektur - Pilihan, masuk-keluar, perjalanan
O-18 Sains dan laboratorium - Eksperimen, riset, sebab-akibat, ukuran
O-19 Permainan dan olahraga - Strategi, tantangan, kompetisi, level, hasil
O-20 Kertas dan kerajinan - Cara manual, rancangan, catatan, sentuhan personal
O-21 Musik dan studio - Suara, ritme, produksi, nada
O-22 Peta dan navigasi - Arah, perjalanan, tujuan, tersesat
O-23 Makanan dan dapur - Proses meracik, bahan, takaran, menunggu matang

## Intro (verbatim)
### Kit objek: keluarga objek

Pilih objek yang **bermakna dan sesuai dengan isi voice-over di beat itu** (lihat bagian 0.4). Jangan terpaku pada kartu, UI, atau layout bento. Bentuk objek berupa vektor sederhana (garis 2–3 px, isian gradasi, glow) yang mengikuti palet.
Objek, metafora, atau bentuk abstrak di luar daftar boleh dipakai bila narasi menuntutnya.

## Family entries
### O-01 Fisik dan mekanik
Contoh objek: Roda gigi, pegas, magnet, gembok dan kunci, jam pasir, bandul, timbangan, tuas dan saklar, bohlam, kompas, kaca pembesar, capit, palang gerbang, rem tangan, kotak paket, stempel, pita bookmark, penjepit, gunting, balon, puzzle
Cocok untuk: Proses, beban, pilihan, pengaman, penyederhanaan
Gerak khas: Mekanik, gravitasi, ayun, magnet

### O-02 Karakter dan ilustrasi
Contoh objek: Karakter pixel, robot kecil, mata raksasa, tangan dan jempol, siluet orang, maskot, bos dan pekerja
Cocok untuk: Peran, emosi, reaksi, cerita
Gerak khas: Spring, elastis, langkah pixel

### O-03 Diagram dan seni data
Contoh objek: Pohon organisasi, labirin dan jalur, radar, gauge melingkar, donut, diagram Venn, rel dan stasiun, corong penyaring, konstelasi, peta jalur, kurva easing, grafik garis dan bar
Cocok untuk: Struktur, hierarki, proses, perbandingan, angka
Gerak khas: Draw-on, tumbuh, titik data mengalir

### O-04 Tipografi sebagai objek
Contoh objek: Huruf atau angka raksasa, tanda tanya dan seru, stempel kata, tangga huruf, kata dicoret, prasasti, papan neon
Cocok untuk: Penekanan, larangan, pertanyaan, hitungan
Gerak khas: Gravitasi, stamp, flicker

### O-05 Abstrak dan partikel
Contoh objek: Metaball, gelombang suara, orbit, mosaik pixel, kapsul cahaya, tetes cat, keyframe berlian, skeleton shimmer, benang cahaya
Cocok untuk: Perubahan wujud, suara, energi, konsep
Gerak khas: Cairan, partikel, gelombang stagger

### O-06 Ruang dan isometrik
Contoh objek: Layer terpisah (exploded view), denah kantor isometrik, menara blok, panggung dan podium, laci, etalase, terowongan
Cocok untuk: Sistem berlapis, bangunan, ruang kerja
Gerak khas: Inersia, wireframe terisi, perakitan
Remotion: CSS 3D or Three; if Three, check @remotion/three in package.json first.

### O-07 UI dan layar
Contoh objek: Tombol, input, tab, kartu, mockup, dashboard, balon chat
Cocok untuk: Hanya bila narasi membahas UI atau produk digital
Gerak khas: Spring halus, ripple
Remotion: max 25% of beats overall (style-bible section 9).

### O-08 Kode dan terminal
Contoh objek: Baris perintah, blok kode, frontmatter
Cocok untuk: Hanya bila narasi menyebut kode atau command
Gerak khas: Typewriter, scramble
Remotion: max 25% of beats overall (style-bible section 9).

### O-09 Flash
Contoh objek: Banjir cairan, ledakan radial, layar pecah, tirai bilah
Cocok untuk: Pemutus pola (bagian 8)
Gerak khas: Lihat bagian 8

### O-10 CTA
Contoh objek: Stempel SAVE, pita bookmark, tombol fisik besar, segel lilin, pin peta, tiket sobek, tombol FOLLOW neon, wordmark
Cocok untuk: Penutup dan ajakan
Gerak khas: Stamp, jatuh, neon

### O-11 Diorama dunia mini
Contoh objek: Kota mini, pulau melayang, ruang kerja mini, taman, panggung teater, akuarium
Cocok untuk: Konsep besar dibuat kecil dan mudah dibaca
Gerak khas: Parallax tiga lapis

### O-12 Alat dan perkakas
Contoh objek: Palu, obeng, penggaris, jangka, gergaji, kuas, spidol, pensil, penghapus
Cocok untuk: Membangun, memperbaiki, merancang
Gerak khas: Mekanik, ayun

### O-13 Kendaraan dan mesin
Contoh objek: Kereta, pesawat kertas, roket kecil, kapal, mobil mini, drone, konveyor
Cocok untuk: Perjalanan, kecepatan, proses
Gerak khas: Inersia, ayun

### O-14 Alam dan organik
Contoh objek: Tanaman tumbuh, awan, petir, hujan, api kecil, kupu-kupu, air, batu
Cocok untuk: Pertumbuhan, emosi, perubahan
Gerak khas: Cairan, tumbuh

### O-15 Benda sehari-hari
Contoh objek: Kopi, buku, kunci, kalender, jam, lampu meja, headphone, kacamata
Cocok untuk: Relatable, humor, cerita
Gerak khas: Gravitasi, ayun

### O-16 Retro dan analog
Contoh objek: Kaset, radio, TV tabung, knob mixer, papan flap, mesin ketik, gramofon, polaroid
Cocok untuk: Nuansa, sinyal, suara
Gerak khas: Mekanik, ratchet

### O-17 Ruang dan arsitektur
Contoh objek: Pintu, tangga, jendela, lorong, lift, jembatan, gerbang
Cocok untuk: Pilihan, masuk-keluar, perjalanan
Gerak khas: Inersia, pintu berayun

### O-18 Sains dan laboratorium
Contoh objek: Atom, tabung reaksi, mikroskop, DNA heliks, planet dan satelit, magnet U, termometer, kristal, labu Erlenmeyer
Cocok untuk: Eksperimen, riset, sebab-akibat, ukuran
Gerak khas: Cairan, orbit, tumbuh

### O-19 Permainan dan olahraga
Contoh objek: Dadu, papan catur, joystick, bidak, bola, gawang, trofi, kartu remi, medali, roda roulette, papan skor
Cocok untuk: Strategi, tantangan, kompetisi, level, hasil
Gerak khas: Gravitasi, pantul, ratchet

### O-20 Kertas dan kerajinan
Contoh objek: Origami, post-it, benang jahit, pita, klip, gunting kertas, sobekan koran, lipatan peta, stiker
Cocok untuk: Cara manual, rancangan, catatan, sentuhan personal
Gerak khas: Lipat, tempel, ayun

### O-21 Musik dan studio
Contoh objek: Equalizer, piringan vinyl, mikrofon, fader mixer, not balok, speaker, metronom, kabel jack
Cocok untuk: Suara, ritme, produksi, nada
Gerak khas: Gelombang stagger, ayun, denyut

### O-22 Peta dan navigasi
Contoh objek: Peta lipat, pin lokasi, rute putus-putus, rambu jalan, titik GPS, menara pandang, kompas peta
Cocok untuk: Arah, perjalanan, tujuan, tersesat
Gerak khas: Draw-on, inersia, aliran jalur

### O-23 Makanan dan dapur
Contoh objek: Mangkuk adonan, kompor, timer dapur, pisau dan talenan, panci mendidih, roti panggang, kartu resep, timbangan dapur
Cocok untuk: Proses meracik, bahan, takaran, menunggu matang
Gerak khas: Cairan, mekanik, gravitasi

## Pairings and variation rules (verbatim)
Contoh pasangan makna-objek: beban berlebih → tukang memikul balok; AI lupa → gelas meluap; pilihan banyak → rak buku dan capit; aturan terkunci → gembok dan kunci; proses bertahap → kereta di rel; sebelum/sesudah → slider, lampu mati-nyala, kertas kusut vs rapi, atau pintu berayun.

Aturan variasi:

- Objek tidak boleh sama dua beat berturut-turut, dan **keluarga objek tidak boleh sama dua beat berturut-turut** (adegan flash di antaranya boleh).
- Jumlah keluarga mengikuti durasi voice-over. Pegangan: video 30 detik memakai minimal 6 keluarga berbeda, video 15 detik minimal 5.
- **UI dan kode maksimal 25% dari beat.** Kartu atau panel maksimal 1 dari 4 beat. Layout bento (grid kotak 2×2, trio kartu statistik) hanya bila narasi membahasnya dan maksimal sekali per video.
- Terminal atau blok kode tidak dipakai di beat berturut-turut dan tidak dipakai sebagai objek hook kecuali narasi memang tentang kode.
- Setiap objek "hidup": minimal satu gerak hidup dari tabel Gerak hidup (bagian 8) bekerja terus selama beat, dimulai setelah gerak masuknya tuntas dan dengan amplitudo kecil.
- Komposisi tiga lapis: objek depan (besar, cepat, kadang buram), objek utama (tajam, fokus), dan lapis belakang (kecil, lambat). Tiap beat minimal punya objek utama dan satu lapis pendukung.
- Objek berinteraksi dengan teks: teks ditimpa objek, kata menempel pada objek, atau objek membuka kata. Teks dan objek tidak berdiri terpisah.
- Skala dramatis boleh dipakai: close-up raksasa melawan diorama mini.
- CTA tidak harus kartu. Variasikan objek CTA antar video.
- Ikon aplikasi boleh memakai logo asli bila topiknya membahas aplikasi itu. Selain itu pakai kotak ikon generik.
