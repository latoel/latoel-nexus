# Brief - <slug>

Copy to `src/faceless-explainer/<slug>/plan/brief.md`.

```text
Topik: [satu kalimat inti bahasan video]
Voice-over: [path file audio VO final] (durasi terukur via ffprobe: [mm:ss / detik])
File Timestamp (opsional): [path file word-level JSON dari Whisper/WhisperX, atau "tidak ada"]
Teks Naskah (opsional): [tempel teks naskah VO bila tidak ada file timestamp JSON]
Format: 9:16 (1080x1920)   <- 9:16 | 1:1 | 16:9
Seri / Gaya: [Explainer Cepat / Sebelum-Sesudah / Bedah Sistem / Bebas]
CTA (hanya jika ada di VO): [teks CTA + handle]
Aset Tambahan (opsional): [path gambar/screenshot nyata yang ingin dimasukkan, atau "tidak ada"]
```

## Pengaturan Produksi (Default Aktif)
- **Medium:** `Remotion` (`60 fps`, langsung render MP4 siap upload dengan VO + SFX)
- **Art Direction:** `v2` (3-layer selective colour, karakter solid-fill, UI berdata nyata)
- **Motion:** `v3` *(default: kamera kontinu + carry/morph + anti-rush + widget bank; ganti `v2` jika ingin mode kamera per beat)*
- **SFX:** `rich` *(`sparse` | `standard` | `rich`, 147 resep bawaan tanpa musik/ambience)*
- **Tema Warna:** Otomatis mengikuti `<skill-dir>/state/brand-theme.json`
- **Catatan Revisi / Override:** `none`
