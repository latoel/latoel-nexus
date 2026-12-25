# Transitions, smooth protocol, flash scene

> **Art Direction v3 note (only when the brief says `Motion: v3`):** beat boundaries default to carry / iris / path morph / container morph (`catalogs/juicy.md` J-20..J-23, built on X-01 and X-13); the "morph incl. chains <= 30%" cap is replaced by "no single type > 25%" (`art-direction-v3.md` section 2). Everything else here stays.

Use: read only the selection index below, choose entries, then fetch each with `Grep pattern="^### X-14 " -A 8` on this file. Flash variants use IDs F-NN. Entry fields are in Indonesian; "Remotion:" lines are implementation hints.

## Selection index - transitions (40; ID name - parameter)
X-01 Morph (shared element) - `--spring-smooth`, 580–690 ms
X-02 Rantai morph - `--spring-crisp`
X-03 Push dengan parallax - `--spring-crisp` atau `--ease-whip`
X-04 Sheet rise - `--spring-smooth`
X-05 Type-through - 520 ms, `--ease-in` lalu `--ease-out`
X-06 Stamp pop - `--spring-bouncy`
X-07 Flip kartu - 580 ms, `--ease-glide`
X-08 Assemble - `--spring-smooth`, jeda `--stagger`
X-09 Pin dan ganti - Swap 290–400 ms
X-10 Content swap - 290–400 ms, `--ease-out`
X-11 Pecah & susun - 580–800 ms, jeda 10 ms
X-12 Zoom-through lubang - 520 ms, `--ease-in` lalu `--ease-out`
X-13 Iris bentuk objek - 520 ms, `--ease-glide`
X-14 Whip pan blur - 350 ms, `--ease-whip`
X-15 Cube putar 3D - 630 ms, `--ease-glide`
X-16 Page peel - 580 ms
X-17 Glitch slice cut - 290 ms
X-18 Domino jatuh - 690 ms, jeda 45 ms
X-19 Pixel dissolve - 580 ms
X-20 Shockwave cut - 520 ms, `--ease-out-quart`
X-21 Lights on - 690 ms
X-22 Lipat origami - 690 ms
X-23 Gulungan - 580 ms
X-24 Elevator vertikal - 580 ms, `--ease-glide`
X-25 Pintu berayun 3D - 630 ms
X-26 Wireframe terisi - 580 ms
X-27 Jatuh & tumpuk - 690 ms, gravitasi
X-28 Tetes tinta - 690 ms
X-29 Parallax berlapis - 600 ms, `--ease-camera`
X-30 Rack focus swap - 580 ms, `--ease-in-out`
X-31 Orbit swing - 690 ms, `--ease-camera`
X-32 Pull-back reveal - 690 ms, `--ease-glide`
X-33 Match cut bentuk - 520 ms, `--spring-smooth`
X-34 Gelombang cahaya - 640 ms, `--ease-in-out`
X-35 Bilah putar 3D - 690 ms, jeda 35 ms
X-36 Kaca bergeser - 640 ms, `--ease-glide`
X-37 Tilt whip vertikal - 350 ms, `--ease-whip`
X-38 Spiral zoom - 600 ms, `--ease-in` lalu `--ease-out`
X-39 Tembus lapisan - 720 ms, `--ease-in-out`
X-40 Huruf jadi portal - 600 ms, `--ease-out-quart`

## Selection index - flash variants
F-01 Banjir cairan
F-02 Ledakan radial
F-03 Layar pecah
F-04 Tirai bilah

## Composition rules (verbatim)
### Transisi

Variasikan transisi. Morph adalah salah satu pilihan, **bukan yang dominan**.

Aturan komposisi:

- Morph (termasuk rantai morph) maksimal **30%** dari semua pergantian beat.
- Pegangan: video 30 detik memakai minimal 8 jenis transisi berbeda (video 15 detik minimal 5), diskalakan sesuai durasi. Tidak ada satu jenis di atas 25% dan **tidak ada transisi yang sama dua beat berturut-turut**.
- Pilih transisi sesuai konteks: alur yang berlanjut cocok dengan morph atau rantai morph, perpindahan topik cocok dengan push, whip pan, atau elevator, kejutan cocok dengan stamp, shockwave, atau glitch, pembukaan cocok dengan lights on atau iris.

## Transition entries
### X-01 Morph (shared element)
Perlakuan: Satu elemen dari beat A berubah menjadi elemen di beat B: posisi, ukuran, radius, dan warna berinterpolasi bersamaan. Isi di dalamnya crossfade pada 30–60% progres
Parameter: `--spring-smooth`, 580–690 ms
Remotion: FLIP or one animated element; spring smooth; crossfade inner content at 30-60% progress.

### X-02 Rantai morph
Perlakuan: Beat dimulai dari elemen terakhir beat sebelumnya (titik jadi kursor, titik jadi kepala bar)
Parameter: `--spring-crisp`

### X-03 Push dengan parallax
Perlakuan: Beat baru masuk dari kanan (x +1080 → 0). Beat lama bergeser ke kiri sekitar 30% sambil meredup ke 60%
Parameter: `--spring-crisp` atau `--ease-whip`
Remotion: blur 6-14 px along motion; old layer moves ~30% and dims to 60%.

### X-04 Sheet rise
Perlakuan: Panel naik dari bawah. Lapisan di belakangnya mengecil ke skala 0.94 dan meredup (`--overlay`)
Parameter: `--spring-smooth`

### X-05 Type-through
Perlakuan: Kata raksasa membesar 1 → 6× sambil memudar, memperlihatkan beat berikutnya
Parameter: 520 ms, `--ease-in` lalu `--ease-out`

### X-06 Stamp pop
Perlakuan: Objek mendarat dengan skala 1.3 → 1 (bounce halus), boleh disertai shake kecil
Parameter: `--spring-bouncy`
Skill note (A-1): an attached small shake counts in quota group A (max 3 combined per video).

### X-07 Flip kartu
Perlakuan: Objek berputar rotateY 180° memperlihatkan sisi lain (sebelum → sesudah)
Parameter: 580 ms, `--ease-glide`
Remotion: rotateY 0 -> 180deg with backface-visibility; ease-glide, 580 ms.

### X-08 Assemble
Perlakuan: Banyak elemen kecil terbang masuk dan menyusun objek berikutnya
Parameter: `--spring-smooth`, jeda `--stagger`

### X-09 Pin dan ganti
Perlakuan: Header tetap, teksnya diganti, objek di bawahnya berjalan terus
Parameter: Swap 290–400 ms

### X-10 Content swap
Perlakuan: Teks atau angka berganti di tempat: yang lama memudar dengan blur 0 → 8 px (170 ms), yang baru masuk dari blur 8 → 0 px (290 ms) sambil naik 16 px
Parameter: 290–400 ms, `--ease-out`

### X-11 Pecah & susun
Perlakuan: Objek lama pecah jadi serpihan, serpihan terbang dan menyusun objek baru
Parameter: 580–800 ms, jeda 10 ms
Remotion: seeded shards; 10 ms stagger.

### X-12 Zoom-through lubang
Perlakuan: Maju menembus lubang atau lensa pada objek, beat baru terlihat dari baliknya
Parameter: 520 ms, `--ease-in` lalu `--ease-out`

### X-13 Iris bentuk objek
Perlakuan: Bentuk objek (lubang kunci, lensa, lingkaran) membuka atau menutup dari titik fokus
Parameter: 520 ms, `--ease-glide`
Remotion: clip-path / SVG mask scaled from the focus point.

### X-14 Whip pan blur
Perlakuan: Geser horizontal sangat cepat dengan motion blur garis, beat baru mendarat
Parameter: 350 ms, `--ease-whip`
Remotion: @remotion/motion-blur (CameraMotionBlur) or directional blur filter; verify API.

### X-15 Cube putar 3D
Perlakuan: Dua beat di sisi kubus yang berputar rotateY 90°
Parameter: 630 ms, `--ease-glide`
Remotion: perspective + rotateY 90deg faces; light blur 4 px.

### X-16 Page peel
Perlakuan: Beat lama dikupas dari sudut seperti halaman
Parameter: 580 ms

### X-17 Glitch slice cut
Perlakuan: Beat terpotong 3–5 irisan horizontal yang bergeser dengan RGB split lalu berganti
Parameter: 290 ms
Remotion: 3-5 horizontal clip-path slices with offsets from a fixed pattern + RGB split, 6-frame glitch at 60 fps.
Skill note (A-1): counts in quota group B (glitch/chromatic split, max 3 combined per video); once even with RGB split.

### X-18 Domino jatuh
Perlakuan: Deretan elemen jatuh berurutan dan menyapu layar ke beat baru
Parameter: 690 ms, jeda 45 ms

### X-19 Pixel dissolve
Perlakuan: Beat lama terurai jadi mosaik pixel yang lenyap, beat baru terurai masuk
Parameter: 580 ms
Remotion: grid of cells with seeded per-cell delay; no Math.random.

### X-20 Shockwave cut
Perlakuan: Cincin menyapu dari satu titik, di dalam cincin terisi beat baru
Parameter: 520 ms, `--ease-out-quart`
Remotion: expanding ring mask revealing the new beat; ease-out-quart 520 ms.

### X-21 Lights on
Perlakuan: Gelap, lalu lampu menyala berurutan menerangi beat baru
Parameter: 690 ms

### X-22 Lipat origami
Perlakuan: Beat lama dilipat berlapis menyusut, beat baru terbuka
Parameter: 690 ms

### X-23 Gulungan
Perlakuan: Beat lama digulung seperti perkamen, beat baru terbuka
Parameter: 580 ms

### X-24 Elevator vertikal
Perlakuan: Beat lama naik, beat baru naik dari bawah dengan parallax
Parameter: 580 ms, `--ease-glide`

### X-25 Pintu berayun 3D
Perlakuan: Beat lama berputar pada engsel seperti pintu (rotateY 100°) membuka beat baru
Parameter: 630 ms
Remotion: rotateY 100deg with transform-origin at the hinge.

### X-26 Wireframe terisi
Perlakuan: Beat baru muncul sebagai garis kerangka lalu terisi gradasi
Parameter: 580 ms

### X-27 Jatuh & tumpuk
Perlakuan: Beat lama jatuh, beat baru jatuh menumpuk dengan pantulan
Parameter: 690 ms, gravitasi

### X-28 Tetes tinta
Perlakuan: Tetes tinta menyebar dari titik, isi beat baru muncul di dalam bentuk tinta
Parameter: 690 ms

### X-29 Parallax berlapis
Perlakuan: Tiga lapisan (jauh, tengah, dekat) bergeser dengan rasio 0.3×, 1×, 1.6×. Beat lama keluar ke kiri, beat baru masuk dari kanan, lapisan mendarat berurutan
Parameter: 600 ms, `--ease-camera`

### X-30 Rack focus swap
Perlakuan: Objek lama menjadi buram (blur 0 → 10 px) sementara objek baru di belakangnya menajam (10 → 0 px)
Parameter: 580 ms, `--ease-in-out`

### X-31 Orbit swing
Perlakuan: Rig berputar rotateY sekitar 25° mengitari objek, beat baru terlihat dari sisi lain
Parameter: 690 ms, `--ease-camera`

### X-32 Pull-back reveal
Perlakuan: Kamera menjauh: beat lama mengecil menjadi satu objek di dalam beat baru yang lebih luas
Parameter: 690 ms, `--ease-glide`

### X-33 Match cut bentuk
Perlakuan: Bentuk yang sama berpindah ke objek lain (lingkaran jadi jam jadi roda), posisi dan ukuran dipertahankan, isi crossfade
Parameter: 520 ms, `--spring-smooth`

### X-34 Gelombang cahaya
Perlakuan: Sapuan cahaya `--accent` lebar menyapu diagonal, beat berganti saat puncak cahaya menutupi layar
Parameter: 640 ms, `--ease-in-out`

### X-35 Bilah putar 3D
Perlakuan: 6–8 bilah vertikal berputar rotateY 180° bergiliran, tiap sisi bilah memuat bagian beat
Parameter: 690 ms, jeda 35 ms

### X-36 Kaca bergeser
Perlakuan: Panel kaca buram (blur latar 14 px) menyapu, beat baru menajam di baliknya
Parameter: 640 ms, `--ease-glide`

### X-37 Tilt whip vertikal
Perlakuan: Geser vertikal sangat cepat dengan blur garis, beat baru mendarat
Parameter: 350 ms, `--ease-whip`

### X-38 Spiral zoom
Perlakuan: Skala 1 → 3× sambil berputar sekitar 20°, lalu beat baru dari skala 0.6 → 1 berputar balik
Parameter: 600 ms, `--ease-in` lalu `--ease-out`

### X-39 Tembus lapisan
Perlakuan: Tiga panel berlapis, kamera menembus satu per satu (panel membesar dan memudar)
Parameter: 720 ms, `--ease-in-out`

### X-40 Huruf jadi portal
Perlakuan: Huruf bulat (O atau 0) membesar menjadi lingkaran, beat baru terlihat di dalamnya
Parameter: 600 ms, `--ease-out-quart`

## Implementation note (verbatim)
Catatan implementasi morph: animasikan satu elemen yang sama (bukan dua elemen yang bergantian), atau pakai teknik FLIP
(hitung posisi dan ukuran awal serta akhir, lalu animasikan selisihnya).
Slide datar dan wipe garis lurus polos tidak dipakai sebagai transisi antar beat. Wipe hanya boleh berbentuk objek (iris bentuk objek, atau tirai bilah di adegan flash). Mask reveal untuk teks masuk tetap boleh.

> Skill note (A-3, approved clarification): rule 6 below is verbatim (4-8 frames before the motion). The calculated working default for whoosh/riser is a 100-133 ms lead (= 6-8 frames at 60 fps); cue sheets use milliseconds; exceptions are justified in the cue sheet. Quota note (A-1): Glitch slice cut (X-17) counts in quota group B; a shake attached to Stamp pop (X-06) counts in group A.

### Protokol transisi mulus

Transisi terasa tersentak bila beat lama selesai dulu, lalu ada jeda kosong, baru beat baru mulai. Setiap transisi memakai protokol ini, di atas Aturan kehalusan gerak dan Aturan tuntas.

1. **Overlap, bukan sambung.** Beat baru mulai masuk saat beat lama masih keluar. Overlap 30–40% dari durasi transisi, tidak pernah ada frame kosong atau frame latar polos. Yang boleh overlap hanya *keluar* beat lama dengan *masuk* beat baru: animasi utama beat lama sudah tuntas sebelum keluar dimulai.
2. **Tiga fase.** Out (0–35%, elemen lama keluar), Bridge (35–65%, elemen penghubung atau latar mengambil alih), In (65–100%, elemen baru mendarat). Elemen hero bergerak terus dari Out ke In tanpa berhenti.
3. **Pasangan easing.** Keluar memakai `--ease-in` dan lebih cepat (sekitar 70% durasi masuk). Masuk memakai `--ease-out` atau keluarga gerak yang sesuai. Jangan memakai easing yang sama untuk keduanya, dan jangan `linear` untuk gerak posisi.
4. **Pegangan (anchor).** Minimal satu elemen persisten melewati batas beat: latar, glow, partikel, atau satu objek yang berubah bentuk. Latar tidak berganti instan. Crossfade 700–900 ms dimulai 350 ms sebelum batas beat.
5. **Pas dengan voice-over.** Transisi mulai di jeda atau napas, atau di suku kata terakhir frasa, dan mendarat tepat saat kata pertama frasa baru. Durasi transisi maksimal 40% panjang beat (beat 1.8 detik → transisi maksimal 720 ms).
6. **SFX mendahului.** Whoosh atau riser mulai 4–8 frame sebelum gerak, hit jatuh tepat di frame mendarat.
7. **Blur gerak.** Gerak cepat (push, whip, zoom, domino) memakai motion blur 6–14 px searah gerak yang hilang saat mendarat. Perubahan skala lebih dari 2× wajib memakai blur.
8. **Gerak utama hanya lewat `transform` dan `opacity`** (posisi, skala, rotasi, opacity) supaya mulus. Blur, glow, dan warna boleh sebagai pendukung. Ruang objek dikunci supaya layout tidak melompat.
9. **Hold.** Informasi penting ditahan diam minimal 0.4 detik (lihat Aturan tuntas) sebelum Out dimulai supaya terbaca. Elemen hidup (glow, partikel) tetap bergerak selama hold.
10. **Satu hero per transisi.** Hanya satu elemen yang bergerak paling besar. Elemen lain mengikuti dengan pergeseran lebih kecil, stagger maksimal 35 ms per elemen dan total maksimal 280 ms.
11. **Kecepatan nyambung.** Kecepatan elemen hero di akhir Out sama dengan kecepatan awal In (velocity-matched), supaya gerak terasa satu tarikan, bukan dua gerak yang ditempel.

## Parameters per transition group (verbatim)
Parameter per kelompok transisi:

| Kelompok | Contoh | Out | In | Overlap | Blur |
|---|---|---|---|---|---|
| Geser | Push, elevator, whip pan, tilt whip, gulungan | 210 ms, `--ease-in` | 350 ms, `--ease-out` | 35% | Ya, 6–14 px |
| Putar 3D | Cube putar, pintu berayun, flip, bilah putar | 250 ms | 370 ms | 30% | Ringan, 4 px |
| Bentuk | Iris, zoom-through, shockwave, huruf jadi portal | 230 ms | 320 ms | 40% | Ringan |
| Urai | Pecah & susun, pixel dissolve, domino | 250 ms | 370 ms | 40% | Tidak |
| Pukulan | Stamp pop, glitch slice, jatuh & tumpuk | 140 ms | 250 ms | 20% | Tidak (glitch 6 frame) |
| Cahaya | Lights on, tetes tinta, wireframe terisi, gelombang cahaya | 230 ms | 410 ms | 50% | Tidak |
| Kamera | Orbit swing, rack focus swap, pull-back, parallax berlapis, spiral zoom, tembus lapisan | 250 ms, `--ease-camera` | 400 ms, `--ease-camera` | 40% | Ringan, 4–8 px |

## Common problems (verbatim)
Masalah umum dan perbaikannya:

| Gejala | Perbaikan |
|---|---|
| Objek muncul mendadak tanpa easing | Beri masuk 250–350 ms dengan `--ease-out` |
| Latar berganti instan | Crossfade overlap 700–900 ms |
| Teks lama masih tampak saat objek baru mendarat | Teks keluar lebih dulu 70–120 ms |
| Easing sama di dua arah | Keluar `--ease-in`, masuk `--ease-out` |
| Transisi lebih panjang dari 40% beat | Pendekkan, atau gabung dua beat |
| Jeda kosong 100–200 ms di antara beat | Tambah overlap |
| Skala berubah lebih dari 2× tanpa blur | Tambah motion blur |
| Stagger terlalu panjang | Batasi total 280 ms |
| Animasi belum selesai saat beat pindah | Perpanjang beat, kurangi isi, atau pendekkan animasi (Aturan tuntas) |
| Gerak terasa tersentak di awal atau akhir | Pakai easing in-out atau spring, mulai dan berhenti di kecepatan nol |
| Gerak cepat terlihat meloncat antar frame | Tambah motion blur atau perlambat |

## Flash scene (pattern interrupt) (verbatim)
### Adegan flash (pattern interrupt)

- Sekali per video di atas 25 detik, opsional di video yang lebih pendek. Durasi 1.7–2.3 detik, di sekitar 65–75% durasi video atau pada kata kunci/pertanyaan terkuat di narasi. Tidak memotong atau menggeser voice-over. Bila narasi masih berbicara selama flash, kata di layar sama dengan yang diucapkan.
- Ada **empat varian**. Variasikan antar video dan jangan memakai varian yang sama di dua video berurutan. Tidak ada deretan teks outline atau pola teks berulang.
- Semua varian: latar jadi `--grad-accent` penuh, satu kata atau pertanyaan kunci `--bg` (kontras 6.4), rata tengah, Display 104 px, mengunci dengan `--spring-crisp`. Isinya satu kata atau pertanyaan kunci, bukan kalimat. Semua SFX tetap di bawah voice-over.

## Flash variant entries
### F-01 Banjir cairan
Naik: Cairan `--grad-accent` naik dari bawah dalam 580 ms (`--ease-glide`), permukaan dari dua gelombang sinus (amplitudo 24 dan 14 px), puncak bergaris 3 px `--text` 60% dengan `--accent-glow`
Penuh: Kata mengunci saat cairan penuh, 6–10 gelembung solid `--text` 20% naik pelan, satu sheen 750 ms
Surut: Cairan turun 520 ms, puncak tetap bercahaya
Suara: Riser cairan, hit, whoosh turun, swell dan splash tipis

### F-02 Ledakan radial
Naik: Cincin `--accent` 6 px muncul dari titik kata kunci dan mengembang 520 ms (`--ease-out-quart`), di dalamnya `--grad-accent` mengisi layar
Penuh: 24 sinar tipis berputar pelan di belakang kata
Surut: Cincin menyusut balik ke titik 520 ms
Suara: Riser naik, boom sub, sweep balik

### F-03 Layar pecah
Naik: Retakan garis 2 px menjalar dari titik hantam 290 ms, lalu 20–30 kepingan segitiga jatuh bergravitasi 580 ms memperlihatkan `--grad-accent`
Penuh: Kata mengunci, kepingan terakhir berdenting
Surut: Kepingan baru jatuh dari atas memperlihatkan palet gelap, 520 ms
Suara: Retak kaca, hit, kepingan berdenting

### F-04 Tirai bilah
Naik: 8–10 bilah horizontal `--grad-accent` menutup bergantian dari atas dan bawah ke tengah, jeda 45 ms, 460 ms
Penuh: Kata mengunci, garis tipis antar bilah berkilau
Surut: Bilah membuka bergantian 400 ms
Suara: Ratchet bilah, hit, klak buka
