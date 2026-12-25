# Audio and SFX Pipeline

Load at the **storyboard / cue-sheet** and **build** stages.

- **Working lead default for whoosh/riser:** `100–133 ms` before the visual hit (`6–8 frames` at `60 fps`), written in milliseconds in `plan/cue-sheet.md` and `plan/cue-sheet.json` (justify any exception in the cue sheet).
- **Transient sync:** lands on the first motion frame (`+-2 frames` at `60 fps`); impact hits land cleanly on the landing frame.
- **Camera SFX:** soft whoosh for dolly, orbit, crane, and whip; none for slow push, pull, and pan; Impact kick uses a short low hit (counts in quota group A).

## Built-In SFX Stem Synthesizer (147 Code-Synthesised Recipes)

Every video ships with a deterministic, zero-download stereo SFX stem (`48 kHz / 16-bit`) generated from `scripts/sfx/render-stem.mjs` and automatically mixed underneath the untouched VO inside Remotion so `npx remotion render` produces a ready-to-upload MP4.

### Pipeline
1. **Storyboard:** pick SFX from `catalogs/sfx.md` (read the selection index, check the trigger map with `Grep pattern="^X-14 "`, then fetch chosen `^### S-018 ` entries). Write `plan/cue-sheet.md` (human table: time measured/estimated, layer, effect, trigger, pan, lead ms) and `plan/cue-sheet.json` (machine file, schema below).
2. **Build:** copy the user's VO into `public/faceless-explainer/<slug>/`. Run the SFX renderer (a CLI tool, never imported into React code):
   ```bash
   node "<skill-dir>/scripts/sfx/render-stem.mjs" \
     "src/faceless-explainer/<slug>/plan/cue-sheet.json" \
     "public/faceless-explainer/<slug>/sfx-stem.wav" \
     --vo "<vo-48k.wav>" \
     --report "src/faceless-explainer/<slug>/plan/sfx-report.md"
   ```
   - `--vo` requires a WAV file and is **only read** (for sidechain ducking & loudness report — the VO is never altered). If the user's VO is `.mp3` or `.m4a`, decode a temporary copy to WAV via `ffmpeg -y -i "<vo>" -ar 48000 -ac 2 "<tmp-vo.wav>"` for `--vo` analysis, then remove the temp copy after rendering the stem.
   - Mount BOTH the original untouched VO and `sfx-stem.wav` in the root Remotion composition using `<Audio src={staticFile('faceless-explainer/<slug>/...')} />`.
3. **Check `plan/sfx-report.md`:** review peak (`<= -3 dBFS`), collisions with speech, density, and warnings. Move colliding loud cues into pauses or reduce gain, then re-render. Same sheet + seed = byte-identical WAV.
4. **Honesty:** the report is numeric only. Never claim the SFX "sound good" or were "listened to" unless the user actually listened.

### `cue-sheet.json` schema
```json
{
  "slug": "01-example",
  "fps": 60,
  "durationMs": 51400,
  "seed": 7,
  "options": { "sfxUnderVoDb": 10, "maxDuckDb": 12, "warmthHz": 9500 },
  "cues": [
    {
      "t": 1234,
      "id": "S-018",
      "beat": "05",
      "gain": 0,
      "pan": 0.3,
      "panTo": null,
      "variant": null,
      "pitch": null,
      "lead": null,
      "duckDb": null,
      "durMs": null,
      "note": "X-03 push in"
    }
  ]
}
```
- `durationMs` MUST equal the real VO length measured via `ffprobe` (never invented).
- `options.ambience` is disabled (no continuous air/hum/room-tone beds — discrete cues only).
- `t` (in ms) or `frame` = the visual event timestamp.

### Semantics & Rules
- **Timing:** `t` is the visual event (first motion frame for sweeps/whooshes, landing frame for hits). Sweeps start `lead` ms before `t` (default `120 ms`). Risers anchor their end at `t`.
- **Variants:** repeated IDs cycle 6 pitch steps (`0, +1.2, -1.4, +0.6, -0.7, +1.6` st, clamped to `+-2` st) and re-seed noise.
- **Pan:** equal-power, clamped to `+-0.6`; use `panTo` for left-to-right motion sweeps.
- **Buses & Priority:** `impact > transition > text > ui/data > micro`. Transition/text cues duck lower buses `1–2.5 dB`; impacts duck all other SFX buses `-6 dB` starting `200 ms` before the hit (never ducks the VO).
- **VO Sidechain (`--vo`):** whenever the VO speaks, SFX automatically duck `8–12 dB` under it (default `10 dB`, max reduction `12 dB`). Place big hits and whooshes in phrase pauses.
- **Character:** shared warm low-pass (`9500 Hz`) for a clean, modern, slightly analog feel.
- **Master:** stem peak capped at `-3 dBFS`. Target final loudness ~ `-14 LUFS`.

### Density Tiers (`SFX:` in `plan/brief.md`; default `rich`)
| Tier | Per beat | Micro sounds |
|---|---|---|
| `sparse` | transition / hit cues only | none |
| `standard` | 1 transition + 1 object/UI/text cue + 1 keyword cue | none |
| **`rich` (default)** | transition + object/UI cue + keyword cue + data/material/status cue; `1.5–3 cues/s` avg | living-motion sounds (`S-145..S-152`) at `-24 dB`, max 1 per type per 1.5 s |

Leave intentional silent breaths at emotional beats and right before a flash climax. Max `3` cues overlapping at once.

### Building Layered Moments (same `t`, max 3 layers)
| Moment | Cues |
|---|---|
| Flash climax | `S-023` Riser panjang (anchor = end at `t`) + `S-059` Boom besar at `t` (+ `S-108` Pecah mosaik or `S-071` Banjir cairan) |
| Hero landing / stamp | `S-022` Riser pendek ending at `t` + `S-057` Thud stempel at `t` + `S-088` Sparkle kristal `+60 ms` |
| Push / topic change | `S-018`/`S-019` Whoosh geser (pan matching direction) at `t`, `lead: 120` |
| Keyword slam | `S-004` Slam kata on word onset + `S-008` Pop kata on next word |
| Number count-up | `S-047` Tick hitung cepat during count + `S-049` Ping data on final value |
| Success / unlock | `S-128` Chime berhasil or `S-131` Unlock on badge |
| Camera move | `S-140` Orbit sweep / `S-141` Crane rise / `S-142` Whip kamera; none for slow push/pull/pan |

## Prinsip Sound Design (Indonesia)

- **Voice-over asli adalah audio utama dan final.** Jangan dibuat ulang, diganti, dipotong, dipercepat, atau diperlambat.
- **Hanya efek suara (SFX) yang ditambahkan** (tanpa musik latar otomatis, kecuali user menyediakan musik sendiri secara eksplisit).
- Satu karakter suara yang konsisten: halus, hangat, modern, sedikit analog. Target loudness akhir sekitar `-14 LUFS`, puncak SFX maksimal `-3 dBFS`.
- Pilih SFX berdasarkan karakter objek, material, arah gerak, kecepatan, ukuran, dan konteks narasi. Sisakan ruang hening saat narasi sudah cukup kuat.
- Panning stereo mengikuti posisi objek (`-0.6` kiri hingga `+0.6` kanan). Gerak kiri-ke-kanan memakai sweep pan.
- Tidak ada suara ambience/angin/dengung menerus yang terasa seperti noise.
- Semua cue SFX disatukan dalam `sfx-stem.wav` lalu diputar bersamaan dengan VO asli di komposisi Remotion agar hasil render MP4 langsung siap upload.
