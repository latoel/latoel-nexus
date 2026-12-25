# QA Checklist and Do List

Load at the **QA** stage before rendering the final MP4.

## Inspection Plan (Remotion `60 fps`)

1. Run `npx tsc --noEmit` (and `npm run lint` if configured).
2. Run `npx remotion compositions` and verify ID (`FE-<slug>`), dimensions (`1080×1920`, or chosen aspect), `60 fps`, and exact frame count matching the VO duration.
3. Render key stills (`npx remotion still FE-<slug> out/stills/<slug>-f<N>.png --frame=<N>`) at:
   - Hook settled (`~0.5–0.7 s`)
   - Several scene entries & ends of Masuk phase
   - At least 2 Keluar start frames (tuntas test: no main element still moving)
   - Transition midpoints (verify zero blank frames, clean carry/morph)
   - Camera extremes (background edges never exposed, all text strictly inside safe zone `x 72..950`, `y 220..1536`)
   - Flash climax peak
   - Representative Layer 2 character scene & Layer 3 data-filled widget
   - Final closing frame
4. Report honestly what stills were actually inspected vs not inspected. Passing TypeScript/lint is never visual verification.

## Do List (Indonesian Creative Checklist)

- Beri setiap warna gradasi halus dan setiap frame minimal satu sumber glow/cahaya ambien
- Pilih latar adegan berbeda di setiap beat dari katalog (`catalogs/backgrounds.md`), dengan animasi latar, efek berselubung, dan crossfade mulus
- Pilih objek dari banyak keluarga (`catalogs/objects.md`), bukan hanya kartu dan UI
- Variasikan tata letak teks dan pasangkan di sisi berlawanan dari objek utama
- Buat transisi dengan overlap dan carry/morph mulus tanpa jeda kosong
- Variasikan teknik teks kinetik (`catalogs/text-kinetic.md`), tidak ada yang sama berturut-turut
- Ikuti ritme voice-over: pacing, jeda, dan penekanan narasi menentukan timing visual
- Pastikan semua gerak mulus (Aturan kehalusan gerak) dan selesai tuntas sebelum animasi/keluar berikutnya (Aturan tuntas)
- Beri objek utama gerak hidup (`H-NN`) dan >= 2 micro-animations (`J-30..J-35`)
- Gunakan satu sorotan teks/UI aksen utama per frame dan satu fokus per frame
- Pakai flash sekali sebagai pemutus pola (~65–75%, maks 2 untuk video >= 75 dtk), dengan varian berbeda dari `state/video-log.md`
- Bangun sound design dari SFX (`sfx-stem.wav`) yang selektif, berpanning, sinkron dengan gerak, dan selalu di bawah voice-over
- Akhiri dengan frame penyelesaian rapi yang layak di-screenshot

## Core Visual & Timing Checklist

- [ ] Semua warna brand berasal dari `theme.ts` (sesuai `state/brand-theme.json` user) — tidak ada hex warna asing yang bocor
- [ ] Setiap warna brand punya gradasi halus (+-5%, satu hue) dan kontras teks >= 4.5:1
- [ ] Setiap frame punya minimal satu sumber glow / cahaya ambien; teks Display memakai `textFilter`
- [ ] Latar berlapis, berbeda di tiap beat, dengan crossfade mulus & overscan `1.12`
- [ ] Satu sorotan teks/UI aksen per frame; warna sekunder (`cobalt`) hanya kecil dan tidak menyentuh aksen sebagai blok datar
- [ ] Teks >= 32 px (kecuali HUD dekoratif 24 px), seluruhnya di dalam zona aman (`top 220`, `bottom 384`, `right 130`, `left 72`) bahkan di ekstrem kamera
- [ ] Hook mulai di `0.1 s` (frame 6) dan terbaca penuh `<= 0.7 s`
- [ ] Tidak ada frame mati `> 0.4 s` tanpa elemen hidup
- [ ] Jumlah beat, variasi objek (`>= 6` keluarga per 30 s), UI/kode `<= 25%`, tata letak & teknik teks tidak berulang berturut-turut
- [ ] Semua gerak mulus (tanpa lompatan, tanpa `linear` pada posisi/skala, loop tanpa kedip)
- [ ] Uji tuntas: di frame Keluar dimulai, tidak ada elemen utama yang masih bergerak; hold `>= 0.4 s`
- [ ] Voice-over asli utuh dan dominan di `<Audio>` (tidak dipotong/diubah); tidak ada musik latar otomatis
- [ ] Durasi komposisi `60 fps` sama persis dengan durasi VO asli
- [ ] Frame penutup rapi, sesuai topik/CTA, dan tidak mengulang closer di `state/video-log.md`

## SFX Stem Checks (from `plan/sfx-report.md`)

- [ ] `render-stem.mjs` berjalan tanpa error pada `plan/cue-sheet.json`
- [ ] Panjang `sfx-stem.wav` sama persis dengan panjang VO asli (`48 kHz / 16-bit stereo`)
- [ ] Peak stem `<= -3 dBFS`; nol clipping
- [ ] Dengan `--vo`: benturan dengan ucapan sudah direview; SFX otomatis turun `8–12 dB` di bawah VO
- [ ] Kepadatan sesuai tier (`rich`: `1.5–3 cues/s`, maks 3 tumpang tindih); tidak ada ambience/hum bed
- [ ] Kedua track (`VO` asli + `sfx-stem.wav`) terpasang di `Composition.tsx`

## Art Direction v2 Checks

- [ ] 3 lapisan warna jelas terlihat: Layer 1 punya cahaya ambien (`warmLamp` / `windowLight` / partikel), bukan gelap mati
- [ ] Karakter manusia solid-fill `#FFFFFF`/`#F0F6FF` (zero siluet gelap/transparan); atribut karakter utama memakai `fm.v2.brandAccent`
- [ ] Karakter lain & prop memakai warna natural ikoniknya (chat `#25D366`, error `#EF4444`, warning `#F59E0B`, kayu/kopi cokelat)
- [ ] Setiap UI di layar terisi data nyata sesuai narasi di atas `fm.v2.cardSlate` dengan border `fm.v2.brandAccent` (zero kotak wireframe kosong)
- [ ] Ide utama narasi ditampilkan sebagai adegan literal, bukan sekadar ikon tanda tanya / garis abstrak
- [ ] Visual utama mengisi `60–70%` area tengah kanvas; satu fokus per frame

## Motion v3 Checks (Default)

- [ ] Satu camera track kontinu (`<JmWorldCamera>`): tidak ada rentang > 2.3 s tanpa drift, tidak ada dua gerak berlawanan tumpang tindih, kecepatan saat Hold baca teks `<= 0.8 %/s` atau `12 px/s`, scale `<= 1.25`
- [ ] Setiap batas beat memakai carry / iris / path morph / container morph (atau hard cut bertanda): zero swap 1-frame; objek carry mempertahankan `opacity: 1`
- [ ] Mekanisme keluar bergantian; jenis transisi `>= 8` per 30 s, tidak ada yang berurutan, tidak ada jenis `> 25%`
- [ ] Durasi MOVE `32–41 f` (`530–690 ms`, tidak melebihi `dur.hero`); budget Masuk/Hold/Keluar terpenuhi
- [ ] Teks kartu/widget tampil `>= 0.25 s/kata + 0.5 s` (`2–5 kata` per kartu)
- [ ] `>= 2` micro-animations berlapis per grup objek utama (+ `H-NN`), semua memakai fractional frame
- [ ] `<JmShutterBlur>` hanya membungkus kartu solid & teks tajam (`<= 8` sampel final); latar, gambar, & gradasi lebar di luar akumulasi
- [ ] Seluruh widget `JM_COLORS` memakai warna dari tema brand aktif user (zero sisa warna asing)
- [ ] Stills setiap widget dan ekstrem kamera benar-benar diperiksa
