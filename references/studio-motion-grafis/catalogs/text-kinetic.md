# Kinetic text techniques and text layouts

Use: read only the selection index below, choose entries, then fetch each with `Grep pattern="^### T-03 " -A 8` on this file. Layouts use IDs L-NN. Entry fields are in Indonesian; "Remotion:" lines are implementation hints.

## Selection index - techniques (49; ID name - parameter)
T-01 Split-line reveal - 350 ms, jeda 80 ms antar baris
T-02 Cascade huruf - Jeda 30–45 ms per huruf, maks. 12 huruf per baris
T-03 Slam kata - `--spring-crisp`, jeda 90–140 ms antar kata, hit pada kata kunci
T-04 Typewriter - `steps()`, 40–55 ms per karakter
T-05 Scramble/decode - 460–690 ms
T-06 Odometer - 350–520 ms, `--ease-out-quart`
T-07 Morph bobot/lebar - 400 ms
T-08 Tracking pull - 400 ms, `--ease-out`
T-09 Teks pada jalur - 580 ms, maksimal satu per video
T-10 Sapuan sorotan - 290–460 ms
T-11 Stack dan dorong - `--spring-smooth`
T-12 Getar penekanan - Lihat aturan shake
T-13 Huruf jatuh & memantul - 690 ms, jeda 45 ms per huruf
T-14 Fly-in perspektif 3D - 580 ms, `--ease-out`
T-15 Wave per huruf - Jeda 45 ms, 800 ms
T-16 Tinta mengungkap - 580 ms
T-17 Partikel menyusun huruf - 690–920 ms
T-18 Glitch decode RGB - 290–460 ms
T-19 Split-flap board - 45–70 ms per flap
T-20 Neon flicker - 400 ms
T-21 Stroke draw-on lalu fill - 580 ms
T-22 Pita teks melingkar - 690 ms, maks. 2 per video
T-23 Elastic stretch - 460 ms
T-24 Spotlight reveal - 580 ms
T-25 Magnet tarik huruf - 400–580 ms, `--ease-in`
T-26 Pecah lalu susun - 580–800 ms
T-27 Flip huruf 3D - 350 ms, jeda 45 ms
T-28 Karaoke word highlight - Transisi 90–170 ms, maksimal 5 kata per halaman
T-29 Word pop sinkron - Skala 0.7 → 1.05 → 1, 250 ms, `--spring-crisp`
T-30 Squash & stretch - Skala Y 0.8 dan 1.2, 350 ms
T-31 Teks melengkung - 580 ms
T-32 Strike-through lalu ganti - Coret 230 ms, ganti 290 ms
T-33 Marker underline - Draw-on 350–520 ms
T-34 Cut-out collage - 140 ms per kata
T-35 Shuffle deck - 580 ms
T-36 Counter ticker - 690 ms, `--ease-out-quart`
T-37 Zoom punch-in - 140 ms, dua kali
T-38 Teks tumpah - 690 ms, gravitasi
T-39 Rain letters - 690 ms, jeda 20 ms
T-40 Stiker tempel - 290 ms, rotasi ±5°
T-41 Teks di balik objek - 580 ms
T-42 Pincer join - 520 ms, `--ease-out`
T-43 Depth stack - 580 ms, `--ease-in-out`
T-44 Baris geser berlawanan - 690 ms, `--ease-glide`
T-45 Tumbuh dari titik - 580 ms, `--ease-out-quart`
T-46 Scan reveal - 640 ms, `--ease-in-out`
T-47 Kata menyusut jadi ikon - 520 ms, `--spring-smooth`
T-48 Huruf menggelinding - 690 ms, `--ease-out`
T-49 Teleprompter - 800 ms per baris, `--ease-in-out`

## Selection index - layouts (15; ID name - cocok untuk)
L-01 Pojok besar - Hook, pernyataan
L-02 Diagonal miring - Energi, perubahan
L-03 Tangga skala - Prioritas, urutan
L-04 Split kiri-kanan - Perbandingan, pilihan
L-05 Tepi vertikal - Label, tema pendamping
L-06 Bleed terpotong - Dampak, skala
L-07 Menempel objek - Penjelasan objek
L-08 Mengelilingi objek - Fokus pada satu objek
L-09 Zig-zag - Daftar, ritme
L-10 Kolase kata - Daftar ide, keriuhan
L-11 Di balik objek - Kedalaman, kejutan
L-12 Lantai perspektif - Ruang, struktur
L-13 Apit atas-bawah - Sebab-akibat
L-14 Caption karaoke - Pendamping di setiap video
L-15 Tengah klasik - Hanya adegan flash dan penutup

### Teks kinetik

Teks adalah tokoh utama. Setiap beat memakai satu teknik teks kinetik sebagai teknik utama.

## Technique entries
### T-01 Split-line reveal
Perlakuan: Per baris: mask, naik 48 px, blur 10 → 0 px
Parameter: 350 ms, jeda 80 ms antar baris

### T-02 Cascade huruf
Perlakuan: Tiap huruf naik atau skala 0.6 → 1 berurutan
Parameter: Jeda 30–45 ms per huruf, maks. 12 huruf per baris

### T-03 Slam kata
Perlakuan: Kata masuk dari skala 1.4 → 1 dan mengunci
Parameter: `--spring-crisp`, jeda 90–140 ms antar kata, hit pada kata kunci

### T-04 Typewriter
Perlakuan: Karakter muncul berurutan, kursor berkedip bercahaya
Parameter: `steps()`, 40–55 ms per karakter
Remotion: visible = text.slice(0, Math.floor((frame - start) / framesPerChar)); cursor blink = Math.floor(frame / (fps / 2)) % 2.

### T-05 Scramble/decode
Perlakuan: Karakter acak (mono) berubah jadi teks akhir
Parameter: 460–690 ms
Remotion: char = pool[Math.floor(random(`${i}-${Math.floor(frame / (fps / 15))}`) * pool.length)] until the settle frame, then the real char (scramble rate is time-based, not per frame).

### T-06 Odometer
Perlakuan: Digit atau kata menggulung vertikal
Parameter: 350–520 ms, `--ease-out-quart`
Remotion: translateY of a digit/word strip by interpolate with ease-out-quart.

### T-07 Morph bobot/lebar
Perlakuan: Sumbu Archivo dianimasikan (wght 300 → 900 atau wdth 100 → 110) untuk penekanan
Parameter: 400 ms
Remotion: fontVariationSettings (wght/wdth) via interpolate; the Archivo width axis is unverified through @remotion/google-fonts - test visually.

### T-08 Tracking pull
Perlakuan: Letter-spacing 0.2em → -0.01em sambil memudar masuk
Parameter: 400 ms, `--ease-out`

### T-09 Teks pada jalur
Perlakuan: Teks mengikuti kurva lalu meluruskan diri
Parameter: 580 ms, maksimal satu per video
Remotion: SVG textPath with startOffset/curvature interpolated; max one per video.

### T-10 Sapuan sorotan
Perlakuan: Chip cyan menyapu di belakang kata, atau garis bawah digambar
Parameter: 290–460 ms

### T-11 Stack dan dorong
Perlakuan: Baris baru mendorong baris lama naik
Parameter: `--spring-smooth`

### T-12 Getar penekanan
Perlakuan: Kata bergetar sesuai konteks
Parameter: Lihat aturan shake
Skill note (A-1): counts in quota group A (shake, max 3 combined per video).

### T-13 Huruf jatuh & memantul
Perlakuan: Huruf jatuh dari atas, memantul 1–2 kali (gravitasi), lalu diam
Parameter: 690 ms, jeda 45 ms per huruf

### T-14 Fly-in perspektif 3D
Perlakuan: Huruf terbang dari kedalaman (translateZ −800 → 0) sambil blur turun
Parameter: 580 ms, `--ease-out`
Remotion: perspective on the parent; translateZ -800 -> 0 per letter with stagger; blur 12 px max.

### T-15 Wave per huruf
Perlakuan: Offset sinus naik-turun 12–20 px per huruf, 2 siklus lalu diam
Parameter: Jeda 45 ms, 800 ms

### T-16 Tinta mengungkap
Perlakuan: Mask organik seperti tinta menyebar dari satu titik mengungkap teks
Parameter: 580 ms

### T-17 Partikel menyusun huruf
Perlakuan: Titik-titik menyatu membentuk huruf, glow muncul di akhir
Parameter: 690–920 ms
Remotion: sample glyph points once (canvas/SVG, see remotion-markup measuring-text.md); particles interpolate from seeded start to target; verify approach.

### T-18 Glitch decode RGB
Perlakuan: Teks terpisah kanal RGB 2–4 px, irisan bergeser lalu menyatu
Parameter: 290–460 ms
Remotion: three offset text copies + clip-path slices; offsets from a fixed frame pattern, not random.
Skill note (A-1): counts in quota group B (glitch/chromatic split, max 3 combined per video).

### T-19 Split-flap board
Perlakuan: Papan flap berputar per karakter sampai kata akhir
Parameter: 45–70 ms per flap
Remotion: per-character flap sequence quantised with Math.floor; 45-70 ms per flap.

### T-20 Neon flicker
Perlakuan: Teks menyala berkedip 3 kali lalu stabil, glow bertambah
Parameter: 400 ms
Remotion: flicker pattern from a fixed list of frames (3 flickers) then stable; glow intensity ramps.

### T-21 Stroke draw-on lalu fill
Perlakuan: Kontur huruf 2 px digambar lalu terisi gradasi. Outline hanya selama proses, hasil akhirnya solid
Parameter: 580 ms
Remotion: SVG path strokeDashoffset (or @remotion/paths if installed - check); fill fades in at the end; outline only during the process.

### T-22 Pita teks melingkar
Perlakuan: Teks mengikuti jalur melingkar sekali putar lalu meluruskan
Parameter: 690 ms, maks. 2 per video

### T-23 Elastic stretch
Perlakuan: Teks direntang horizontal 1.3× lalu kembali dengan satu osilasi
Parameter: 460 ms

### T-24 Spotlight reveal
Perlakuan: Lampu sorot menyapu, huruf terlihat saat tersorot
Parameter: 580 ms

### T-25 Magnet tarik huruf
Perlakuan: Huruf tersebar tertarik ke posisi kata lalu snap
Parameter: 400–580 ms, `--ease-in`

### T-26 Pecah lalu susun
Perlakuan: Kata pecah jadi kepingan lalu tersusun kembali
Parameter: 580–800 ms

### T-27 Flip huruf 3D
Perlakuan: Tiap huruf berputar rotateX 180° bergantian
Parameter: 350 ms, jeda 45 ms
Remotion: rotateX 0 -> 180deg per letter with 45 ms stagger; backface-visibility handled.

### T-28 Karaoke word highlight
Perlakuan: Kalimat tampil sebagai caption, kata yang diucapkan menyala `--accent` bergantian, kata sebelumnya meredup
Parameter: Transisi 90–170 ms, maksimal 5 kata per halaman
Remotion: highlight the word whose measured onset <= current time (timeline.ts); max 5 words per page. Caption exception (C-5): only selected short phrases, marked in the storyboard and approved at Gate B; never the full transcript.

### T-29 Word pop sinkron
Perlakuan: Tiap kata muncul pop tepat saat diucapkan
Parameter: Skala 0.7 → 1.05 → 1, 250 ms, `--spring-crisp`
Remotion: start each pop at the measured word onset; 0.7 -> 1.05 -> 1 over 250 ms with spring crisp.

### T-30 Squash & stretch
Perlakuan: Huruf memadat saat jatuh dan meregang saat naik
Parameter: Skala Y 0.8 dan 1.2, 350 ms

### T-31 Teks melengkung
Perlakuan: Kata melengkung membentuk busur lalu meluruskan dengan pantulan
Parameter: 580 ms

### T-32 Strike-through lalu ganti
Perlakuan: Kata lama dicoret, kata baru menimpa
Parameter: Coret 230 ms, ganti 290 ms

### T-33 Marker underline
Perlakuan: Garis bawah, lingkaran, atau panah ala tangan digambar di sekitar kata
Parameter: Draw-on 350–520 ms
Remotion: SVG path draw-on (strokeDashoffset) 350-520 ms.

### T-34 Cut-out collage
Perlakuan: Kata muncul seperti guntingan huruf, miring ±6° dengan font beda, satu per satu
Parameter: 140 ms per kata

### T-35 Shuffle deck
Perlakuan: Kartu kata dikocok lalu kata terpilih naik ke depan
Parameter: 580 ms

### T-36 Counter ticker
Perlakuan: Angka berlari cepat lalu melambat ke nilai akhir
Parameter: 690 ms, `--ease-out-quart`
Remotion: interpolate value with ease-out-quart; render Math.round.

### T-37 Zoom punch-in
Perlakuan: Kata membesar mendadak 1 → 1.15 di tiap penekanan
Parameter: 140 ms, dua kali

### T-38 Teks tumpah
Perlakuan: Kata jatuh dari objek, huruf bertebaran lalu berkumpul
Parameter: 690 ms, gravitasi

### T-39 Rain letters
Perlakuan: Huruf menetes dari atas membentuk kata
Parameter: 690 ms, jeda 20 ms
Remotion: letters fall with 20 ms stagger; seeded x jitter if any.

### T-40 Stiker tempel
Perlakuan: Kata distempel sebagai stiker miring lalu bergoyang sekali
Parameter: 290 ms, rotasi ±5°

### T-41 Teks di balik objek
Perlakuan: Kata berada di belakang objek besar, objek bergerak membuka kata
Parameter: 580 ms

### T-42 Pincer join
Perlakuan: Dua kata masuk dari kiri dan kanan, bertemu, lalu menyatu di tengah
Parameter: 520 ms, `--ease-out`

### T-43 Depth stack
Perlakuan: Tiga salinan teks berlapis dengan skala dan blur berbeda bergeser sebagai parallax lalu menyatu
Parameter: 580 ms, `--ease-in-out`

### T-44 Baris geser berlawanan
Perlakuan: Baris-baris bergeser berlawanan arah pelan lalu mengunci sejajar
Parameter: 690 ms, `--ease-glide`

### T-45 Tumbuh dari titik
Perlakuan: Titik `--accent` membesar menjadi huruf pertama, lalu kata memanjang ke samping
Parameter: 580 ms, `--ease-out-quart`

### T-46 Scan reveal
Perlakuan: Garis pindai vertikal melintas, teks terlihat di belakang garis
Parameter: 640 ms, `--ease-in-out`

### T-47 Kata menyusut jadi ikon
Perlakuan: Kata mengecil dan berpindah menjadi ikon penanda kecil di pojok
Parameter: 520 ms, `--spring-smooth`

### T-48 Huruf menggelinding
Perlakuan: Huruf menggelinding masuk dari samping sambil berputar, berhenti di barisnya dengan satu pantulan kecil
Parameter: 690 ms, `--ease-out`

### T-49 Teleprompter
Perlakuan: Baris naik pelan, baris aktif terang dan baris lain redup, tepi atas dan bawah memudar
Parameter: 800 ms per baris, `--ease-in-out`

## Technique rules (verbatim)
Aturan teks kinetik:

- Pegangan: video 30 detik memakai minimal 8 teknik berbeda (15 detik minimal 5), diskalakan sesuai durasi. Tidak ada teknik yang sama dua beat berturut-turut.
- Kata kunci selalu diperlakukan beda dari kata pendukung (ukuran lebih besar, gradasi `--grad-accent`, atau animasi lebih tegas).
- Pada beat pendek (di bawah 1.8 detik) tampilkan maksimal 3 kata.
- Pilih teknik sesuai isi: typewriter dan scramble untuk hal teknis, slam untuk pernyataan tegas, cascade untuk kata pembuka, odometer untuk angka.
- Maksimal 6 kata beranimasi per baris. Animasi tidak boleh menghambat keterbacaan.
- Teks kinetik mengikuti kata atau frasa yang benar-benar diucapkan. Setiap blok teks tampil minimal 0.7 detik + 0.23 detik per kata (untuk blok sampai 6 kata), dihitung sejak animasi masuknya tuntas. Bila voice-over berjalan lebih cepat dari itu, kurangi kata yang ditampilkan, jangan mempercepat audio.
- Kata kunci diselaraskan dengan kata yang diucapkan, lalu dengan efek suara bila ada (bagian 9).

## Text layout (positioning) - intro (verbatim)
### Tata letak teks (positioning)

Teks tidak selalu di tengah. Setiap beat memilih satu tata letak dari katalog, lalu menyesuaikannya dengan posisi objek utama supaya komposisinya seimbang: teks dan objek saling mengisi ruang, bukan menumpuk.

Zona di kanvas 1080 × 1920: atas 220 px dan bawah 360 px dikosongkan dari teks penting (area antarmuka platform), margin kiri-kanan 72 px. Tiga zona kerja: **Atas** (y 220–760), **Tengah** (760–1260), **Bawah** (1260–1560). Titik kuat: sepertiga atas (y ≈ 640) dan sepertiga bawah (y ≈ 1280).

## Layout entries
### L-01 Pojok besar
Penempatan: Kata utama sangat besar (160 px) di kiri-atas, subteks 40 px di kanan-bawah, objek mengisi diagonal sebaliknya
Cocok untuk: Hook, pernyataan

### L-02 Diagonal miring
Penempatan: Baris miring −6° sampai −10°, sejajar arah gerak objek
Cocok untuk: Energi, perubahan

### L-03 Tangga skala
Penempatan: Tiga baris dengan skala 100/70/45% bertumpuk rata kiri
Cocok untuk: Prioritas, urutan

### L-04 Split kiri-kanan
Penempatan: Kata kiri dan kanan memisah, objek di tengah
Cocok untuk: Perbandingan, pilihan

### L-05 Tepi vertikal
Penempatan: Teks diputar 90° di tepi kiri atau kanan, objek di tengah
Cocok untuk: Label, tema pendamping
Remotion: conflict C-3: vertical text is banned in section 4; allowed only as a decorative label layout.

### L-06 Bleed terpotong
Penempatan: Kata raksasa terpotong tepi layar, kata kecil tajam menimpa
Cocok untuk: Dampak, skala

### L-07 Menempel objek
Penempatan: Label menempel dan mengikuti objek (tag, bendera, balon, pita)
Cocok untuk: Penjelasan objek

### L-08 Mengelilingi objek
Penempatan: Teks melingkar atau berbaris mengelilingi satu objek
Cocok untuk: Fokus pada satu objek

### L-09 Zig-zag
Penempatan: Baris bergantian rata kiri dan kanan
Cocok untuk: Daftar, ritme

### L-10 Kolase kata
Penempatan: Kata dengan ukuran dan bobot berbeda saling menyusun
Cocok untuk: Daftar ide, keriuhan

### L-11 Di balik objek
Penempatan: Teks di belakang objek besar yang menutup sebagian
Cocok untuk: Kedalaman, kejutan

### L-12 Lantai perspektif
Penempatan: Teks rebah di lantai isometrik atau berdiri sebagai papan 3D
Cocok untuk: Ruang, struktur

### L-13 Apit atas-bawah
Penempatan: Satu kata di atas objek, satu kata di bawah
Cocok untuk: Sebab-akibat

### L-14 Caption karaoke
Penempatan: Caption kecil (48 px) di zona bawah dengan highlight per kata, sebagai lapisan kedua
Cocok untuk: Pendamping di setiap video

### L-15 Tengah klasik
Penempatan: Rata tengah
Cocok untuk: Hanya adegan flash dan penutup

## Layout rules (verbatim)
Aturan penempatan:

- Tidak ada dua beat berturut-turut dengan tata letak yang sama. Tengah klasik maksimal 15% dari beat (di luar flash).
- Teks dan objek utama menempati sisi berlawanan. Bila objek di bawah, teks di atas, dan sebaliknya.
- Tiga level ukuran per frame: besar (140–180 px), sedang (72–96 px), kecil (40–48 px), dengan rasio minimal 1.6× antar level, supaya hierarki jelas.
- Minimal satu "break the grid" per video: teks keluar zona (bleed) atau diagonal ekstrem.
- Teks ikut bergerak sebagai bagian komposisi (bergeser 24–60 px, berputar ±3°) selama beat, bukan diam.
- Di brief, kolom teknik ditulis dengan format "teknik · tata letak".
