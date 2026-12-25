# Setup Fresh Install — AMI + Studio Motion Grafis (Paket Umum)

Panduan singkat menyiapkan plugin **Studio Motion Grafis** di komputer baru.
Prinsipnya: **lapisan umum selalu netral** (tanpa logo/kop/aturan instansi),
**profil/preset khusus hanya aktif saat dipilih**, dan lokasi proyek Remotion
**tidak pernah di-hardcode** (`dikdaya-remotion-studio` bukan ketergantungan).

## 1. Instalasi dasar AMI

```powershell
# dari root repositori AMI (Python 3.11–3.13)
python -m venv .venv
.venv\Scripts\python.exe setup.py        # dependensi Python + Playwright
```

`requirements.txt` sudah memuat `edge-tts` (TTS cadangan id-ID). Bila dilewati,
bootstrap di bawah memasangnya sendiri.

## 2. Bootstrap Studio Motion Grafis (idempotent, aman diulang)

```powershell
.venv\Scripts\python.exe setup_studio_motion.py
# atau sekaligus menunjuk proyek Remotion dan memasang dependensinya:
.venv\Scripts\python.exe setup_studio_motion.py --remotion-dir "D:\path\proyek-remotion" --npm-install
```

Yang dilakukan (setiap langkah cek-dulu-sebelum-bertindak):

1. Membuat `config/studio_motion_profiles/` + templat netral **hanya bila belum
   ada**; file yang sudah ada tidak pernah ditimpa. **Aset logo/SFX profil
   khusus tidak pernah disalin paksa** — hanya dipakai saat profilnya dipilih.
2. Memastikan `edge-tts` terpasang di `.venv` (lewati dengan `--skip-pip`).
3. Menyimpan lokasi proyek Remotion lewat `memory/config_manager`
   (`plugin_config.studio_motion_grafis.remotion_project_path` +
   `remotion_project_path`) — bukan menulis `api_keys.json` langsung.
4. Memeriksa `package.json` + `src/` + `node_modules`; `npm install` hanya
   berjalan bila diminta eksplisit dengan `--npm-install`.

## 3. Proyek Remotion target (di mesin baru)

Repo ini membawa proyek Remotion netral **`studio_motion_remotion/`** di root
repo (komposisi `StudioMotionReels` 9:16 + `StudioMotionFeed` 4:5, membaca
`src/data/berita.json`). Bila belum ada lokasi lain yang diatur, skrip bootstrap
memilihnya **otomatis** sebagai default fresh install dan menyimpan path-nya ke
konfigurasi AMI. Proyek lain tetap bisa dipakai: plugin tidak membawa
ketergantungan ke folder mana pun — proyek apa pun yang mendaftarkan komposisi
9:16/4:5, idealnya `StudioMotionReels` / `StudioMotionFeed` di `src/Root.tsx`,
atau set `komposisi` di manifest/profil.

```powershell
cd D:\path\proyek-remotion
npm install          # sekali per mesin / setelah package.json berubah
```

Bila `node_modules` belum ada, plugin berhenti dengan pesan jelas yang menyebut
`npm install` — bukan error render yang membingungkan.

Lokasi proyek dibaca berjenjang (pertama yang terisi dipakai, langsung divalidasi):

1. parameter `remotion_dir` saat meminta render;
2. `remotion_project_path` / `remotion_dir` di `remotion_manifest.json` folder tugas;
3. profil aktif (`remotion_project_path` di file profil);
4. environment variable `STUDIO_MOTION_REMOTION_DIR`;
5. pengaturan AMI: `plugin_config.studio_motion_grafis.remotion_project_path`,
   lalu kunci top-level `remotion_project_path`.

## 4. Profil/preset opsional (lapisan khusus)

- Folder: `config/studio_motion_profiles/` (lihat `README.md` di sana).
- Pilih dengan nama polos: `profil: "dikdaya_probolinggo"` → memuat
  `dikdaya_probolinggo.json`, lalu `dikdaya_probolinggo.contoh.json`.
- Preset contoh Dikdaya Probolinggo memuat: tema `dark_studio` (bawaan), logo
  atas/bawah/penutup (opsional, menunjuk `00_Aset_Umum\00_Aset_UmumLogo`),
  gaya narasi pembawa berita resmi, dan
  `tata_letak` (kanvas 9:16, zona aman tengah 4:5, `object_fit: contain` pada
  foto, kartu statistik di bawah foto, subtitle EYD V zona aman bawah,
  sembunyikan teks kanal/"Kabar Dikdaya"/tanggal/penanda step).
- **Aset belum disertakan? Aman.** Logo/SFX yang tidak ada dilewati dengan
  catatan; render tetap jalan dan tampilan kembali netral bersih.
- Tanpa profil: tidak ada nama instansi/kanal/tanggal/step di layar, gaya
  narasi netral, tema bawaan `dark_studio`.

## 5. Pemakaian sehari-hari

1. Siapkan satu folder tugas berisi `remotion_manifest.json` + foto
   (format manifest: lihat `templates/brief.template.md` dan referensi lain
   di folder ini).
2. Minta ke AMI: *"buat video motion grafis dari folder E:\Video\Kegiatan X"*
   (opsional: "pakai profil dikdaya_probolinggo").
3. TTS: Gemini per babak; domain dibaca "dot" (subtitle tetap EYD V); kuota
   429 → fallback otomatis `edge-tts` id-ID di `.venv`; mode draf: `tts_engine: "edge"`.
4. Pembatalan: ucapkan *"hentikan render video"* atau tekan × pada barisnya di
   panel **TUGAS & RUTINITAS** — subproses Remotion ditebas sampai anak
   node/Chrome, MP4 parsial dibuang, kunci job dilepas; langsung bisa render
   ulang setelah menambah file.

## 6. Pemeriksaan tanpa render (fase edit kode)

```powershell
.venv\Scripts\python.exe -m py_compile plugins\studio_motion_grafis.py setup_studio_motion.py
.venv\Scripts\python.exe plugins\_smoke_remotion.py     # uji offline, tanpa render
cd D:\path\proyek-remotion ; npx tsc --noEmit           # bila memeriksa proyek Remotion target
```