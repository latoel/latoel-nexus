# Backgrounds and effects

Use: read only the selection indexes below, choose entries, then fetch each with `Grep pattern="^### B-12 " -A 8` on this file. Effects use IDs E-NN. Entry fields are in Indonesian; "Remotion:" lines are implementation hints for Remotion 4.

## Selection index - scene backgrounds (57; ID name - cocok untuk)
B-01 Aurora mesh - Hook, momen luas dan megah
B-02 Kontur topografi - Topik data, alur, perjalanan
B-03 Hujan data - Kode, teknologi, proses otomatis
B-04 Gelombang sinus berlapis - Suara, ritme, aliran
B-05 Halftone berdenyut - Energi, benturan
B-06 Bintang parallax - Penutup, ajakan, skala besar
B-07 Blueprint garis ukur - Struktur, aturan, rencana
B-08 Lantai isometrik - Ruang, kantor, bangunan
B-09 Sorot lampu menyapu - Fokus, penyelidikan, pengungkapan
B-10 Scanline + film grain - Masalah, error, nuansa lama
B-11 Bokeh melayang - Suasana hangat, hasil baik
B-12 Sinar radial - Penekanan, kejutan, hasil
B-13 Mosaik sel - Sistem, jaringan, struktur
B-14 Dot grid kertas - Catatan, daftar, hal manual
B-15 Metaball cair - Perubahan wujud, cairan
B-16 Flow field - Alur, pergerakan, pencarian
B-17 Terowongan garis - Kecepatan, menembus, transisi
B-18 Orbit konsentris - Fokus, sistem, siklus (cincin dan HUD lama)
B-19 Riak air - Dampak, notifikasi
B-20 Kabut cahaya - Peralihan suasana, hangat
B-21 Grid halus - Beat teknis (grafik, diagram)
B-22 Partikel - Aksen umum
B-23 Garis laser grid - Teknologi, presisi
B-24 Plasma gelombang - Energi, kreasi
B-25 Facet low-poly - Struktur, bentuk
B-26 Kata raksasa buram - Penekanan tema
B-27 Kota malam isometrik - Skala, pertumbuhan
B-28 Jaringan node - Koneksi, sistem
B-29 Terrain wireframe - Perjalanan, eksplorasi
B-30 Kertas sobek berlapis - Proses manual, catatan
B-31 Kaca embun - Lapisan, nuansa lembut
B-32 Hologram scanline - Teknologi masa depan
B-33 Arus data horizontal - Kecepatan, transfer
B-34 Sirkuit menyala - Hardware, kode
B-35 Aurora tirai vertikal - Hook, kekaguman
B-36 Gigi raksasa berputar - Mesin, proses
B-37 Spektrum suara - Semua video, sinkron VO
B-38 Lampu panggung - Pengungkapan, hasil
B-39 Horizon bercahaya - Penutup, harapan
B-40 Lorong perspektif - Perjalanan, transisi
B-41 Hujan di kaca - Suasana murung, masalah
B-42 Jaring segi enam - Sistem, struktur
B-43 Debu cahaya (god rays) - Hangat, pengungkapan
B-44 Lautan titik bergelombang - Aliran, skala besar
B-45 Prisma cahaya - Ide, pengungkapan
B-46 Kabut volumetrik berlapis - Misteri, tenang
B-47 Tirai lampu untai - Hangat, akrab
B-48 Jendela kota menyala - Kota, banyak orang
B-49 Papan kapur diagram - Belajar, penjelasan
B-50 Pita cahaya meliuk - Perayaan, lembut
B-51 Lava gradasi - Tenang, kreatif
B-52 Rel dan bantalan mengalir - Proses bertahap, perjalanan
B-53 Hujan meteor tipis - Kejutan, malam
B-54 Lipatan origami raksasa - Struktur, kerapian
B-55 Sapuan radar - Pencarian, deteksi
B-56 Pilar cahaya - Panggung, harapan
B-57 Papan LED titik - Retro digital, pesan

## Selection index - effects (36; ID name - cocok untuk)
E-01 Shockwave ring - Hit, benturan, reveal
E-02 Chromatic split - Glitch, error, kejut
E-03 Light leak - Peralihan, hasil bagus
E-04 Lens flare cyan - Momen kilau, kunci terbuka
E-05 Film grain - Nuansa lama, masalah
E-06 Speed streak - Whip pan, benda melesat
E-07 Echo / trail - Gerak cepat
E-08 Glow pulse - Kata kunci, objek hidup
E-09 Ripple distort - Cairan, getaran suara
E-10 Particle burst - Muncul, selesai, sukses
E-11 Motion blur streak - Whip, push, jatuh
E-12 Bloom sweep - Reveal, objek bercahaya
E-13 Vignette pulse - Tekanan, hit
E-14 Micro shake - Hit besar, benturan
E-15 Rain droplets lens - Suasana murung, masalah
E-16 God rays - Pengungkapan, harapan
E-17 Scanline roll - Nuansa retro, error
E-18 VHS tracking - Glitch, kenangan
E-19 Halation - Objek bercahaya
E-20 Displacement wobble - Cairan, kejut
E-21 Speed lines - Dorongan, lari
E-22 Pixel confetti - Sukses, perayaan
E-23 Sparkle bintang - Kualitas, hasil bagus
E-24 Time ramp - Momen kunci
E-25 Freeze + ripple - Kata kunci, pukulan
E-26 Paper grain - Nuansa manual
E-27 Anamorphic streak - Momen kilau, hasil bagus
E-28 Heat haze - Panas, mesin, api
E-29 Edge light trace - Objek hero, aktif
E-30 Smoke wisp - Suasana, selesai
E-31 Dust motes - Hangat, ruang
E-32 Glass refraction - Jernih, kualitas
E-33 Focus bloom pulse - Kata kunci
E-34 Light prism sweep - Reveal, peralihan
E-35 Ink bleed - Masalah yang meluas
E-36 Frost crystallize - Membeku, macet

## Base layer and catalog notes (verbatim)
Latar tidak pernah polos dan tidak boleh itu-itu saja. Latar tersusun dari tiga bagian di belakang semua konten:

1. **Dasar (selalu ada):** `--grad-bg` + vignette `--bg-deep` sekitar 40% di tepi, ditambah cahaya radial `--glow-bg` di tengah (540, 760), radius 700 px, yang "bernapas" (opacity 0.8 ↔ 1.0, siklus 4 detik).
2. **Latar adegan (satu per beat):** dipilih dari katalog di bawah dan **berganti di setiap beat**.
3. **Aksen (0–2):** partikel atau efek dari tabel Efek.

Semua memakai `--text`, `--accent`, atau `--cobalt` dengan opacity rendah, dan semuanya bergerak.

## Scene background entries
### B-01 Aurora mesh
Tampilan: Gradien mesh `--accent` dan `--cobalt` 10–14% yang meliuk
Animasi latar: Titik kontrol bergeser pelan, siklus 8 detik
Cocok untuk: Hook, momen luas dan megah

### B-02 Kontur topografi
Tampilan: Garis kontur 1 px `--text` 8%
Animasi latar: Garis menggeliat perlahan, naik 12 px/detik
Cocok untuk: Topik data, alur, perjalanan

### B-03 Hujan data
Tampilan: Kolom simbol/angka mono `--accent` 10%
Animasi latar: Jatuh 60–120 px/detik, kecepatan tiap kolom berbeda
Cocok untuk: Kode, teknologi, proses otomatis
Remotion: column glyphs and speeds from random(`col-${i}`); y = (frame * speed + offset) % height. No Math.random.

### B-04 Gelombang sinus berlapis
Tampilan: 3–5 gelombang `--accent` 8–14%
Animasi latar: Bergeser berlawanan arah, amplitudo 20–60 px
Cocok untuk: Suara, ritme, aliran

### B-05 Halftone berdenyut
Tampilan: Titik 6–14 px tersusun radial
Animasi latar: Ukuran titik berdenyut keluar dari pusat
Cocok untuk: Energi, benturan

### B-06 Bintang parallax
Tampilan: Bintang tiga kedalaman + meteor jarang
Animasi latar: Bintang bergeser 5/12/25 px/detik, meteor tiap 3–4 detik
Cocok untuk: Penutup, ajakan, skala besar

### B-07 Blueprint garis ukur
Tampilan: Garis dimensi, siku, tanda silang `--line` 15%
Animasi latar: Garis digambar (draw-on) bergantian
Cocok untuk: Struktur, aturan, rencana

### B-08 Lantai isometrik
Tampilan: Grid perspektif dari titik hilang (540, 1180)
Animasi latar: Bergerak maju 40 px/detik
Cocok untuk: Ruang, kantor, bangunan
Remotion: CSS 3D transform + perspective (vanishing point 540,1180) or Three driven by useCurrentFrame; forward motion 40 px/s = frame-based offset.

### B-09 Sorot lampu menyapu
Tampilan: Kerucut cahaya `--text` 10% dari atas
Animasi latar: Menyapu kiri-kanan, siklus 5 detik
Cocok untuk: Fokus, penyelidikan, pengungkapan

### B-10 Scanline + film grain
Tampilan: Garis horizontal 2 px 5% + grain halus
Animasi latar: Scanline turun lambat, grain berkedip 12 fps
Cocok untuk: Masalah, error, nuansa lama
Remotion: grain flickers at 12 fps: seed = Math.floor(frame / (fps / 12)) -> random(); draw grain as SVG feTurbulence (seed attribute) or canvas.

### B-11 Bokeh melayang
Tampilan: 8–14 lingkaran blur 20–80 px `--accent` 10%
Animasi latar: Melayang naik dengan arah berbeda
Cocok untuk: Suasana hangat, hasil baik
Remotion: seeded circles with blur filter; floating = frame-based drift per circle.

### B-12 Sinar radial
Tampilan: 24–36 sinar `--accent` 8% dari satu titik
Animasi latar: Berputar 3°/detik
Cocok untuk: Penekanan, kejutan, hasil

### B-13 Mosaik sel
Tampilan: Pola sel (voronoi) garis 1 px 10%
Animasi latar: Sel bergeser dan membelah pelan
Cocok untuk: Sistem, jaringan, struktur

### B-14 Dot grid kertas
Tampilan: Titik 3 px tiap 48 px `--text` 12% + coretan garis tangan
Animasi latar: Titik berdenyut berurutan
Cocok untuk: Catatan, daftar, hal manual

### B-15 Metaball cair
Tampilan: Blob `--cobalt` dan `--accent` 12%
Animasi latar: Menyatu dan terpisah, siklus 6 detik
Cocok untuk: Perubahan wujud, cairan
Remotion: SVG goo filter (blur + colour matrix) or canvas; blob centres are sin/cos functions of frame (6 s cycle).

### B-16 Flow field
Tampilan: Garis arus `--accent` 8% mengikuti medan
Animasi latar: Mengalir pelan, partikel menyusuri arus
Cocok untuk: Alur, pergerakan, pencarian
Remotion: noise-based field evaluated as function of (x, y, frame/fps); particles integrate deterministically from a seeded start.

### B-17 Terowongan garis
Tampilan: Garis radial menuju titik tengah
Animasi latar: Garis melaju keluar, makin cepat 1.5×
Cocok untuk: Kecepatan, menembus, transisi

### B-18 Orbit konsentris
Tampilan: Cincin 2 px `--accent` 20% + titik mengorbit
Animasi latar: Cincin berputar berlawanan arah
Cocok untuk: Fokus, sistem, siklus (cincin dan HUD lama)

### B-19 Riak air
Tampilan: Cincin memancar dari titik acak
Animasi latar: Riak melebar dan memudar tiap 1.2 detik
Cocok untuk: Dampak, notifikasi

### B-20 Kabut cahaya
Tampilan: Haze lembut + light leak `--accent` 8%
Animasi latar: Leak menyapu miring, siklus 6 detik
Cocok untuk: Peralihan suasana, hangat

### B-21 Grid halus
Tampilan: Grid 72 px, garis 1 px `--border` 60%
Animasi latar: Bergeser 20 px/detik
Cocok untuk: Beat teknis (grafik, diagram)

### B-22 Partikel
Tampilan: 20–40 titik 2–6 px, 2–3 di antaranya buram
Animasi latar: Naik 8–20 px/detik
Cocok untuk: Aksen umum
Remotion: positions = f(frame, random(`p-${i}`)); precompute in useMemo; 2-3 particles blurred.

### B-23 Garis laser grid
Tampilan: Garis cahaya tipis `--accent` 20% saling silang membentuk jaring
Animasi latar: Garis menyapu bergantian, titik temu berkilau
Cocok untuk: Teknologi, presisi
Remotion: sweeping lines positioned by frame; intersection sparkles computed from line positions.

### B-24 Plasma gelombang
Tampilan: Medan warna `--accent` dan `--cobalt` 10% bergelombang
Animasi latar: Mengalir, siklus 6 detik
Cocok untuk: Energi, kreasi

### B-25 Facet low-poly
Tampilan: Mesh segitiga bergradasi
Animasi latar: Titik mesh bergerak halus, facet berkilau bergiliran
Cocok untuk: Struktur, bentuk
Remotion: precomputed triangle mesh (useMemo, seeded); vertices drift with sin(frame).

### B-26 Kata raksasa buram
Tampilan: Satu kata kunci raksasa `--text` 4% dengan blur 24 px di belakang
Animasi latar: Bergeser pelan, parallax terhadap objek
Cocok untuk: Penekanan tema

### B-27 Kota malam isometrik
Tampilan: Blok gedung dengan jendela kecil menyala
Animasi latar: Jendela menyala acak, titik cahaya kendaraan lewat
Cocok untuk: Skala, pertumbuhan
Remotion: windows lit by random(`win-${i}`) thresholds against frame; vehicles = frame-based paths.

### B-28 Jaringan node
Tampilan: Titik dan garis penghubung seperti konstelasi
Animasi latar: Titik berpindah, garis menyambung dan putus
Cocok untuk: Koneksi, sistem

### B-29 Terrain wireframe
Tampilan: Pegunungan wireframe `--accent` 12%
Animasi latar: Bergulir maju 30 px/detik
Cocok untuk: Perjalanan, eksplorasi
Remotion: Three/SVG wireframe scrolled by frame; check whether @remotion/three is installed before relying on it.

### B-30 Kertas sobek berlapis
Tampilan: Lapisan kertas bergerigi bergradasi gelap
Animasi latar: Lapisan bergeser berlawanan, tepi bergetar halus
Cocok untuk: Proses manual, catatan

### B-31 Kaca embun
Tampilan: Panel kaca buram bergeser, bokeh di baliknya
Animasi latar: Panel meluncur bergantian
Cocok untuk: Lapisan, nuansa lembut

### B-32 Hologram scanline
Tampilan: Garis horizontal bercahaya dengan kilau
Animasi latar: Kilau naik, jitter 2 px tiap 0.5 detik
Cocok untuk: Teknologi masa depan

### B-33 Arus data horizontal
Tampilan: Garis cahaya melesat kiri-kanan
Animasi latar: Panjang dan kecepatan berbeda tiap garis
Cocok untuk: Kecepatan, transfer

### B-34 Sirkuit menyala
Tampilan: Jalur PCB 1 px dengan pulsa cahaya
Animasi latar: Pulsa menyusuri jalur, simpul berkedip
Cocok untuk: Hardware, kode

### B-35 Aurora tirai vertikal
Tampilan: Tirai cahaya vertikal `--accent` dan `--cobalt`
Animasi latar: Tirai bergoyang pelan
Cocok untuk: Hook, kekaguman

### B-36 Gigi raksasa berputar
Tampilan: Siluet roda gigi besar 6% di belakang
Animasi latar: Berputar berlawanan arah, lambat
Cocok untuk: Mesin, proses

### B-37 Spektrum suara
Tampilan: Batang equalizer besar 8% di dasar atau belakang
Animasi latar: Tinggi batang mengikuti amplitudo voice-over
Cocok untuk: Semua video, sinkron VO
Remotion: needs per-frame VO amplitude: see remotion-markup audio-visualization.md and check package.json first; if the package is missing propose it (never install). Fallback: pulses on measured word onsets, marked estimated.

### B-38 Lampu panggung
Tampilan: 3–4 sorot menyilang
Animasi latar: Sorot menyapu bergantian
Cocok untuk: Pengungkapan, hasil

### B-39 Horizon bercahaya
Tampilan: Busur horizon dengan glow di bawahnya
Animasi latar: Glow naik-turun, bintang bermunculan
Cocok untuk: Penutup, harapan

### B-40 Lorong perspektif
Tampilan: Dinding dan lantai menuju titik hilang
Animasi latar: Lorong maju, panel cahaya lewat
Cocok untuk: Perjalanan, transisi
Remotion: CSS 3D tunnel or Three; panels move with frame-based z.

### B-41 Hujan di kaca
Tampilan: Tetes air meluncur di kaca gelap
Animasi latar: Tetes turun dengan kecepatan berbeda
Cocok untuk: Suasana murung, masalah
Remotion: seeded droplets with different fall speeds; trails as frame-based line segments.

### B-42 Jaring segi enam
Tampilan: Honeycomb garis 1 px
Animasi latar: Sel menyala bergiliran seperti gelombang
Cocok untuk: Sistem, struktur

### B-43 Debu cahaya (god rays)
Tampilan: Berkas cahaya diagonal dan debu melayang
Animasi latar: Berkas bergeser, debu melayang pelan
Cocok untuk: Hangat, pengungkapan
Remotion: diagonal gradient beams with frame-based offset + seeded dust particles.

### B-44 Lautan titik bergelombang
Tampilan: Titik-titik membentuk permukaan gelombang 3D
Animasi latar: Gelombang merambat pelan, siklus 10 detik
Cocok untuk: Aliran, skala besar

### B-45 Prisma cahaya
Tampilan: Pita cahaya `--accent` tipis membiaskan melintas
Animasi latar: Berkas bergeser pelan, siklus 14 detik
Cocok untuk: Ide, pengungkapan

### B-46 Kabut volumetrik berlapis
Tampilan: Tiga lapis kabut biru gelap
Animasi latar: Tiap lapis bergeser dengan kecepatan berbeda
Cocok untuk: Misteri, tenang

### B-47 Tirai lampu untai
Tampilan: Untaian lampu kecil bergantung
Animasi latar: Lampu menyala bergantian dengan fade halus
Cocok untuk: Hangat, akrab

### B-48 Jendela kota menyala
Tampilan: Fasad gedung malam dengan jendela
Animasi latar: Jendela menyala dan padam bergantian, fade 400 ms
Cocok untuk: Kota, banyak orang

### B-49 Papan kapur diagram
Tampilan: Garis kapur tipis berupa coretan diagram
Animasi latar: Garis digambar pelan terus-menerus lalu memudar
Cocok untuk: Belajar, penjelasan

### B-50 Pita cahaya meliuk
Tampilan: Pita lebar bergradasi `--accent`
Animasi latar: Pita bergerak sinus, siklus 9 detik
Cocok untuk: Perayaan, lembut

### B-51 Lava gradasi
Tampilan: Gumpalan gradasi besar `--cobalt` dan `--accent`
Animasi latar: Gumpalan naik dan turun, siklus 12 detik
Cocok untuk: Tenang, kreatif

### B-52 Rel dan bantalan mengalir
Tampilan: Dua garis rel dan bantalan dalam perspektif
Animasi latar: Bantalan lewat menuju penonton, 80 px/detik
Cocok untuk: Proses bertahap, perjalanan

### B-53 Hujan meteor tipis
Tampilan: Garis diagonal tipis bercahaya
Animasi latar: Satu meteor tiap 2–3 detik, fade masuk dan keluar
Cocok untuk: Kejutan, malam

### B-54 Lipatan origami raksasa
Tampilan: Facet lipatan kertas besar
Animasi latar: Lipatan bergeser pelan, siklus 10 detik
Cocok untuk: Struktur, kerapian

### B-55 Sapuan radar
Tampilan: Lingkaran radar dengan garis sapu
Animasi latar: Sapuan berputar, siklus 4 detik
Cocok untuk: Pencarian, deteksi

### B-56 Pilar cahaya
Tampilan: Pilar vertikal cahaya tipis
Animasi latar: Pilar bergeser dan memudar bergantian
Cocok untuk: Panggung, harapan

### B-57 Papan LED titik
Tampilan: Matriks titik LED menampilkan pola
Animasi latar: Pola bergulir pelan ke satu arah
Cocok untuk: Retro digital, pesan

## Effect entries (overlay accents)

### E-01 Shockwave ring
Perlakuan: Cincin tipis melebar 460 ms dari titik hantam
Cocok untuk: Hit, benturan, reveal

### E-02 Chromatic split
Perlakuan: Pisah kanal RGB 2–4 px selama 6–12 frame
Cocok untuk: Glitch, error, kejut
Remotion: three stacked copies (R/G/B channel via mix-blend-mode or SVG feColorMatrix) offset 2-4 px over 6-12 frames (60 fps) with an attack/release envelope; deterministic offsets.
Skill note (A-1): counts in quota group B (glitch/chromatic split, max 3 combined per video).

### E-03 Light leak
Perlakuan: Sapuan cahaya miring `--accent` 15%, 690 ms
Cocok untuk: Peralihan, hasil bagus
Remotion: see remotion-markup light-leaks.md.

### E-04 Lens flare cyan
Perlakuan: Titik cahaya dengan garis melintang
Cocok untuk: Momen kilau, kunci terbuka

### E-05 Film grain
Perlakuan: Grain 4–6%
Cocok untuk: Nuansa lama, masalah
Remotion: same 12 fps seeded-flicker approach as the grain background; 4-6% opacity.

### E-06 Speed streak
Perlakuan: Garis kecepatan di arah gerak
Cocok untuk: Whip pan, benda melesat

### E-07 Echo / trail
Perlakuan: Jejak 3–4 salinan pudar di belakang objek
Cocok untuk: Gerak cepat
Remotion: @remotion/motion-blur is installed (Trail); verify API with remotion-docs.

### E-08 Glow pulse
Perlakuan: Glow berdenyut 1.0 ↔ 1.3
Cocok untuk: Kata kunci, objek hidup

### E-09 Ripple distort
Perlakuan: Distorsi gelombang pada area kecil
Cocok untuk: Cairan, getaran suara
Remotion: SVG feDisplacementMap / feTurbulence with frame-driven baseFrequency or scale.

### E-10 Particle burst
Perlakuan: 12–24 partikel menyebar dan memudar
Cocok untuk: Muncul, selesai, sukses
Remotion: 12-24 seeded particles: position = origin + v * easeOut(t), opacity fades.

### E-11 Motion blur streak
Perlakuan: Garis blur searah gerak pada objek cepat
Cocok untuk: Whip, push, jatuh
Remotion: @remotion/motion-blur is installed (CameraMotionBlur / Trail); verify API with remotion-docs; or directional blur filter.

### E-12 Bloom sweep
Perlakuan: Cahaya mekar menyapu objek
Cocok untuk: Reveal, objek bercahaya

### E-13 Vignette pulse
Perlakuan: Tepi menggelap berdenyut 1 siklus
Cocok untuk: Tekanan, hit

### E-14 Micro shake
Perlakuan: Layar bergetar 2–4 px selama 8–12 frame
Cocok untuk: Hit besar, benturan
Remotion: deterministic offset: amp * sin(t * k) with decay, 2-4 px over 8-12 frames (60 fps) with an envelope; quota group A applies (see the skill note above).
Skill note (A-1): counts in quota group A (shake, max 3 combined per video).

### E-15 Rain droplets lens
Perlakuan: Tetes air bergulir di lensa
Cocok untuk: Suasana murung, masalah

### E-16 God rays
Perlakuan: Berkas cahaya menembus dari sudut
Cocok untuk: Pengungkapan, harapan

### E-17 Scanline roll
Perlakuan: Pita scanline naik perlahan
Cocok untuk: Nuansa retro, error

### E-18 VHS tracking
Perlakuan: Pita distorsi horizontal lewat 230 ms
Cocok untuk: Glitch, kenangan

### E-19 Halation
Perlakuan: Glow `--accent` di tepi terang
Cocok untuk: Objek bercahaya

### E-20 Displacement wobble
Perlakuan: Distorsi gelombang pada objek 350 ms
Cocok untuk: Cairan, kejut
Remotion: same SVG displacement approach, 350 ms.

### E-21 Speed lines
Perlakuan: Garis kecepatan radial atau horizontal
Cocok untuk: Dorongan, lari

### E-22 Pixel confetti
Perlakuan: Konfeti persegi `--accent` dan `--cobalt` jatuh
Cocok untuk: Sukses, perayaan
Remotion: seeded squares with gravity as a function of frame.

### E-23 Sparkle bintang
Perlakuan: Kilau 4 titik berkedip di tepi objek
Cocok untuk: Kualitas, hasil bagus

### E-24 Time ramp
Perlakuan: Gerak melambat 30% lalu kembali normal
Cocok untuk: Momen kunci
Remotion: remap the visual clock only; VO and its timing are never altered.

### E-25 Freeze + ripple
Perlakuan: Frame beku 8–12 frame, riak menyebar
Cocok untuk: Kata kunci, pukulan
Remotion: hold the animation time value for 8-12 frames (clamp), then ripple.

### E-26 Paper grain
Perlakuan: Tekstur kertas 3%
Cocok untuk: Nuansa manual

### E-27 Anamorphic streak
Perlakuan: Garis cahaya horizontal tipis memanjang dari titik terang
Parameter: Melebar 520 ms lalu memudar
Cocok untuk: Momen kilau, hasil bagus

### E-28 Heat haze
Perlakuan: Distorsi gelombang halus di atas objek panas
Parameter: Kontinu, fade masuk dan keluar 350 ms
Cocok untuk: Panas, mesin, api

### E-29 Edge light trace
Perlakuan: Cahaya berlari mengelilingi tepi objek
Parameter: Satu putaran 1000 ms
Cocok untuk: Objek hero, aktif

### E-30 Smoke wisp
Perlakuan: Kepulan tipis naik dan memudar
Parameter: 2 detik
Cocok untuk: Suasana, selesai

### E-31 Dust motes
Perlakuan: Debu cahaya kecil melayang di tiga kedalaman
Parameter: Kontinu
Cocok untuk: Hangat, ruang

### E-32 Glass refraction
Perlakuan: Lensa kaca membiaskan latar di belakang objek
Parameter: Lensa bergeser pelan 1.2 detik
Cocok untuk: Jernih, kualitas

### E-33 Focus bloom pulse
Perlakuan: Mekar lembut berdenyut satu kali pada kata kunci
Parameter: 690 ms
Cocok untuk: Kata kunci

### E-34 Light prism sweep
Perlakuan: Sapuan prisma `--accent` melintasi objek
Parameter: 800 ms
Cocok untuk: Reveal, peralihan

### E-35 Ink bleed
Perlakuan: Noda tinta menyebar pelan dari tepi
Parameter: 920 ms
Cocok untuk: Masalah yang meluas

### E-36 Frost crystallize
Perlakuan: Kristal es merambat dari tepi kaca
Parameter: 1000 ms
Cocok untuk: Membeku, macet

## Rules (verbatim)
### Aturan

- **Latar adegan berbeda di setiap beat.** Tidak boleh sama dengan beat sebelumnya. Video 30 detik memakai minimal 8 latar berbeda (video 15 detik minimal 5), dan satu latar tidak dipakai lebih dari 2 kali.
- **Latar selalu bergerak** (animasi latar), dengan kecepatan 20–40% dari kecepatan konten. Arah geraknya berganti antar latar: naik, turun, menyamping, radial, berputar.
- **Loop latar tanpa sambungan.** Animasi latar berupa loop sempurna (nilai dan kecepatan akhir sama dengan awal), partikel masuk dan keluar lewat fade, tidak ada kedip di titik ulang.
- **Overscan untuk kamera.** Latar dibuat sekitar 12% lebih besar dari kanvas supaya kamera bergerak (push, pan, orbit) tidak pernah menampakkan tepi latar.
- **Pergantian harus mulus.** Latar yang masuk dan keluar di-crossfade (opacity dan skala 0.96 ↔ 1) dengan `--ease-glide`, 700–900 ms, mulai 350 ms sebelum beat berganti dan selesai 450 ms sesudahnya. Latar boleh ikut ditarik oleh transisi (misalnya meledak bersama Shockwave cut).
- Bergantian antara dominasi `--accent` dan `--cobalt` tiap 2–3 beat supaya warna tidak monoton.
- Efek maksimal 3 per beat dan tidak boleh sama dua beat berturut-turut. Setiap efek punya selubung: naik minimal 8 frame dan turun minimal 12 frame (60 fps), tidak menyala atau mati mendadak.
- Latar punya tiga kedalaman: jauh (lambat), tengah, dekat (cepat, memberi parallax), supaya terasa seperti ruang, bukan bidang datar.
- Latar boleh bereaksi terhadap voice-over: berdenyut pada kata kunci, bergetar saat hit, dan spektrum suara mengikuti amplitudo narasi.
- Total opacity latar ≤ 25%, jadi teks selalu paling terang. Latar tidak pernah memotong atau menutupi teks. Adegan flash dikecualikan.
