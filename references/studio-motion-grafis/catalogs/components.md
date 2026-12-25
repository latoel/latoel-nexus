# Base components

> **Art Direction v2 override:** components that show app/UI content (cards, stat cards, code blocks, CTA card, badges) must be filled with concrete simulated data (names, numbers, status badges) on `fm.v2.cardSlate` with `fm.v2.brandAccent` border/glow; empty boxes and dashed-only placeholders are not allowed on screen. See `art-direction-v2.md` section 5.

Load only when a beat uses a pill, card, chip, badge, stat card, meter, progress bar, code block, CTA card or wordmark. Verbatim.

## 6. Komponen visual dan kit objek

### Komponen dasar

Komponen ini adalah satu pilihan di antara banyak objek. Pakai kartu, badge, dan blok kode hanya bila narasi memang membahas UI atau butuh wadah, bukan sebagai bahasa visual default.

**Pill label (penanda seri)**
- Latar `--grad-surface`, border 2 px dengan warna seri, radius penuh, padding 14 × 28 px, teks Label 32 px `--text`
- Warna border menurut seri: AI dalam 15 detik `--line`, Sebelum sesudah `--accent`, Statis → hidup `--cobalt`

**Kartu**
- Latar `--grad-surface`, border 2 px `--border`, radius 32 px, padding 48 px
- Kartu hero per adegan (maksimal satu) memakai `--edge-glow`
- Elemen bersarang: garis 2 px `--border` tanpa isi, atau isi `--bg` (tampil cekung), radius 24 px
- Boleh dimiringkan ringan secara 3D (rotateX ≤ 8°, perspective 1200 px) saat membentuk tumpukan atau panel

**Kartu "sebelum" dan "sesudah"**
- Sebelum: latar `--bg`, border putus-putus 3 px `--line`, teks `--text-soft`
- Sesudah: latar `--grad-surface`, `--edge-glow`, lencana `--cobalt` "✓", satu kata atau garis `--accent`

**Chip sorotan (marker)**
- Latar `--grad-accent` di belakang kata kunci, teks `--bg`, radius 8 px, padding 4 × 12 px
- Menyapu kiri ke kanan 290 ms (`--ease-out`). Dihitung sebagai satu sorotan cyan per frame

**Badge nomor langkah**
- Lingkaran 88 px, latar `--grad-accent`, angka `--bg` (Archivo 900, 48 px), `--accent-glow` tipis
- Satu badge aktif per adegan. Badge sebelumnya berubah jadi cincin `--line`

**Kartu statistik**
- Kotak `--grad-surface` (radius 24 px, border `--border`), ikon kecil `--accent`, angka Headline `--text`, label `--text-muted`
- Tiga kartu berjajar paling banyak. Angka naik serempak

**Meter segmen**
- Deretan 14–20 kotak kecil (28 × 20 px). Terisi `--grad-accent`, kosong `--track`. Terisi bergantian dengan `steps()`

**Progress bar**
- Tinggi 8–12 px, jalur `--track`, isi `--grad-accent`, kepala bercahaya (titik 24 px dengan `--accent-glow`)
- Skala bertanda mono kecil di bawahnya. Angka besar di atasnya hitung naik

**Blok kode**
- Latar `--grad-surface`, border 2 px `--border`, radius 24 px, padding 40 px, JetBrains Mono 34 px
- Warna sintaks hanya dari palet: teks `--text`, kata kunci `--accent`, string `--text-soft`, fungsi `--cobalt`, komentar `--text-muted`
- Maksimal 8 baris terlihat

**Sorotan kata**
- Kata berubah ke `--grad-accent` dengan `--accent-glow` dan garis bawah 8 px yang digambar kiri ke kanan

**Kartu CTA**
- Lebar penuh area konten, latar `--grad-surface`, `--edge-glow`, radius 32 px
- Satu kalimat ajakan (Headline, `--text`) dan satu handle (Label, `--text-soft`). Satu kata atau garis `--accent`

**Wordmark**
- Titik 16 px `--accent` (dengan `--accent-glow`) dan teks nama brand/handle kreator (Archivo 900, 40 px, `--text`)
- Bumper 0.5 detik: titik muncul dengan bounce halus, lalu teks masuk. Dipakai di awal atau di akhir, tidak keduanya
