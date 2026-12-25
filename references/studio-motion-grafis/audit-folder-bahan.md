# Audit Folder Bahan (Pra-Render) — Studio Motion Grafis

Sebelum render video penuh dimulai, plugin `studio_motion_grafis` **wajib**
mengaudit kesesuaian file di folder tugas/liputan. Audit berjalan otomatis di
awal pipeline (sebelum TTS babak pertama) dan bisa dipanggil sendiri lewat
aksi `audit` tanpa merender apa pun.

**Gerbang konfirmasi wajib:** render video penuh HANYA berjalan setelah
pengguna menjawab **"ya"** atas laporan audit (parameter `konfirmasi="ya"`).
Panggilan render pertama tanpa konfirmasi hanya menampilkan laporan audit dan
berhenti sebelum TTS — walau audit berstatus SIAP. `paksa="ya"` hanya
mengangkat blokir temuan KURANG, bukan pengganti konfirmasi.

**Pertanyaan tema/gaya visual (wajib, berdampingan dengan audit):** laporan
pra-render memuat `TEMA VISUAL AKTIF` (dari parameter `tema` > manifest >
profil > bawaan `dark_studio`), daftar `PILIHAN TEMA`, dan `MODE VISUAL`
terdeteksi. AMI wajib membacakan ringkasan audit, MENANYAKAN tema/gaya visual
yang diinginkan (mis. `dark_studio` gaya "Anti Bulliying .mp4", atau tema
terang lain), menyampaikan mode tanpa/dengan foto, lalu MENUNGGU jawaban
pengguna. Pilihan tema dikirim lewat parameter `tema="<kunci>"` pada panggilan
terkonfirmasi; tanpa `tema`, tema aktif dipertahankan. Protokol percakapan ini
juga tertulis di `PROMPT_NOTES` plugin (ditempel ke system prompt saat plugin
aktif) dan di `PROMPT_NOTES` `dikdaya_naskah_berita` untuk alur Dikdaya.

## Yang diperiksa

| # | Pemeriksaan | Status bila gagal |
|---|---|---|
| 1 | `remotion_manifest.json` terbaca dan punya array `babak` berisi | KURANG (blokir) |
| 2 | `remotion_project_path`/`remotion_dir` di manifest/profil bukan placeholder (mis. literal `"remotion_project_path"`, `<...>`, `TODO`) dan foldernya ada | KURANG (blokir) |
| 3 | Narasi tiap babak terisi (semua kosong = video bisu) | KURANG bila semua kosong; PERINGATAN bila sebagian |
| 4 | Foto/gambar yang dirujuk (`foto_index`, `fotos`, `media` per babak) benar-benar ada; `foto_index` dalam jangkauan. **File logo (Logo_Atas.png, logo_bawah.png, ...) diabaikan** saat menilai foto konten. Tanpa foto asli = kondisi SAH → Mode Tanpa Foto aktif otomatis (bukan kekurangan); KURANG hanya bila manifest merujuk foto yang filenya tidak ada | KURANG (blokir) bila rujukan foto tak terpenuhi |
| 5 | File logo profil (`logo_atas`, `logo_bawah`, `logo_penutup`) bila profil dipakai | PERINGATAN (aset opsional dilewati tanpa error, sesuai aturan paket umum) |
| 6 | File pendukung `timestamps.json`, `subtitle-eyd.txt`, `vo-tts-dot.txt`, `vo-eksternal.txt`/`vo-eksternal.json`; jumlah beat vs babak | OK / PERINGATAN (timing final tetap dari durasi audio TTS) |
| 7 | Struktur naskah outcome (`references/studio-motion-grafis/templates/prompt_berita_outcome_dikdaya.md`): `judul_layar` 3–6 kata, `teks_layar` 2 baris, 3 `poin_kunci` per babak (5 babak berurutan) | PERINGATAN (tidak memblokir gerbang konfirmasi) |

## Mode visual (otomatis dari foto asli, logo diabaikan)

- **Tanpa Foto** (`mode_visual: "tanpa_foto"`): gaya motion grafis murni/dinamis
  — variasi adegan kartu poin/callout/regulasi/daftar/penutup (varian otomatis
  atau eksplisit lewat `varian` per babak), tanpa bingkai foto dan tanpa banner
  logo kaku di area konten (logo atas/bawah tidak dikirim ke renderer).
- **Dengan Foto** (`mode_visual: "dengan_foto"`): tata letak terpisah yang
  dirancang khusus untuk foto kegiatan (contain, Ken Burns halus) beserta
  kartu/teks pendukung di bawahnya.

Palet bawaan `dark_studio`: gelap bergradasi halus + sorotan aksen kontras
tinggi (amber/biru), selaras nuansa visual "Anti Bulliying .mp4"; keterbacaan
teks dan zona aman 4:5 tetap dijaga. Tema lain yang tersedia di renderer
(`studio_motion_remotion/src/theme.ts`): `studio_motion` (terang biru lembut),
`emerald_bounce` (terang zamrud+mint), `sage_cream` (terang sage+krem),
`royal_lavender` (terang lavender+violet). Katalog di plugin: `TEMA_VISUAL` — kunci
harus tetap sinkron dengan `THEMES` di theme.ts. Mode visual tidak dipaksakan
diam-diam: bila pengguna ingin mode tanpa foto padahal folder berisi foto,
foto/rujukan foto di manifest harus disingkirkan dulu (audit akan melaporkan
KURANG bila manifest merujuk foto yang tidak ada).

## Perilaku

- Temuan **KURANG** memblokir render penuh: pipeline berhenti dengan laporan
  lengkap sebelum TTS menyentuh kuota. Pengguna melengkapi file, lalu render
  ulang — atau secara sadar mengangkat blokir dengan `paksa="ya"` setelah
  melihat laporan audit (tetap butuh `konfirmasi="ya"` untuk render penuh).
- Temuan **PERINGATAN** hanya dicatat di log HUD; render tetap jalan.
- Tanpa `konfirmasi="ya"`, pipeline menampilkan laporan audit di panel HUD
  (`show_content("MENUNGGU KONFIRMASI — STUDIO MOTION", ...)`) dan berhenti;
  baris panel TUGAS ditulis `MENUNGGU KONFIRMASI`, bukan SELESAI/GAGAL.
- Laporan tampil di panel HUD (`show_content("AUDIT BAHAN — STUDIO MOTION", ...)`
  dan dikembalikan sebagai string singkat oleh aksi `audit`.

## Panggilan

```jsonc
// Hanya memeriksa, tidak merender:
{ "aksi": "audit", "folder_liputan": "E:\\...\\folder tugas" }

// Tahap 1 — audit otomatis; render penuh BELUM berjalan (menunggu 'ya' + tema):
{ "aksi": "render", "folder_liputan": "E:\\...\\folder tugas" }

// Tahap 2 — setelah pengguna melihat laporan, memilih tema, dan menjawab 'ya':
{ "aksi": "render", "folder_liputan": "E:\\...\\folder tugas", "konfirmasi": "ya" }

// Tahap 2 dengan pilihan tema pengguna (mis. gaya gelap 'Anti Bulliying .mp4'):
{ "aksi": "render", "folder_liputan": "E:\\...\\folder tugas", "konfirmasi": "ya", "tema": "dark_studio" }

// Mengangkat blokir KURANG (tetap butuh konfirmasi='ya' untuk render penuh):
{ "aksi": "render", "folder_liputan": "E:\\...\\folder tugas", "paksa": "ya", "konfirmasi": "ya" }
```

## Latar belakang (Des 2026)

Render `StudioMotionReels` pernah gagal setelah 5 babak TTS selesai dengan
RuntimeError `react-dom-client.production.js` (workLoopSync/renderRootSync/
performWorkOnRoot). Penyebab: profil inline menulis `penutup_baris` sebagai
SATU string, payload `berita.json` meneruskannya apa adanya, dan `Scene.tsx`
memanggil `.filter()` pada string tersebut. Perbaikan dua lapis:

1. **Renderer defensif** — `Scene.tsx` menormalkan `penutup_baris`
   (string/array/null) sebelum dipakai; `StatCards.tsx` menerima item
   statistik string polos maupun objek `{angka/nilai, label}`; guard angka
   `durasi_frame`/`total_frames`/`fps` agar tidak menjadi NaN.
2. **Plugin menormalkan payload** — `_salin_aset_profil` selalu menulis
   `branding.penutup_baris` sebagai `list[str]`, dan audit pra-render
   menahan render bila bahan belum lengkap (mis. folder tanpa foto asli).
