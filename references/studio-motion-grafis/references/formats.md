# Formats, Plan Schemas & Iteration Guide

Load at the **analyze** and **storyboard** stages.

## 1. Plan File Schemas (`src/faceless-explainer/<slug>/plan/`)

- **`plan/brief.md`** — Video inputs, VO path & exact duration, aspect format (`9:16` default), `Motion: v3` (default) or `v2`, `SFX: rich` (default), topic, and optional CTA. Template: `templates/brief.template.md`.
- **`plan/script.md`** — Output of `scripts/compact-timestamps.mjs`: segments `[start-end]` with pauses, word onsets, and low-confidence flags. Header marks `measured` (from timestamp JSON) or `estimated` (hand-written script without word JSON).
- **`plan/beats.json`**:
```json
{
  "slug": "01-example",
  "fps": 60,
  "durationSec": 0,
  "timing": "measured|estimated",
  "beats": [
    {
      "id": "01",
      "start": 0.0,
      "end": 2.3,
      "timing": "measured|estimated",
      "narration": "spoken text of the beat",
      "idea": "communication goal",
      "keywords": ["..."],
      "emphasis": "pause/energy note"
    }
  ]
}
```
Beat boundaries sit at natural phrase pauses (`1.4–3.5 s`, average `~2.3 s`).

- **`plan/storyboard.md`** — One row per beat with:
  - `start-end` (`measured`/`estimated`) + spoken narration
  - visual meaning & communication goal
  - **Layer 1** (background ID `B-NN` + effects `E-NN` + ambient light)
  - **Layer 2** (solid-fill characters/props + object family `O-NN` + scale `60–70%`)
  - **Layer 3** (UI / v3 widget `J-NN` + concrete simulated data strings + card word budget)
  - kinetic text technique `T-NN` + text layout `L-NN` (keyword-only default; tag `"caption exception"` if karaoke captions are requested)
  - motion family `M-NN` + living motion `H-NN` + `>= 2` micro-animations (`J-30..J-35`)
  - **Camera track segment** (v3 continuous track + reading-hold speed check; or `K-NN` per beat in v2)
  - **Carry-in / Carry-out** & transition `X-NN` / `J-20..J-23`
  - **Beat phases** (`Masuk` / `Hold` / `Keluar` in ms: `Masuk <= 50%`, `Hold >= 20%` & `>= 0.4 s`, `Keluar <= 30%`)
  - SFX cue IDs (`S-NNN`)
  - End `plan/storyboard.md` with: **Variation Counter Self-Audit** (`style-bible.md` section 9), **Quota Ledger T-1** (Groups A and B), and chosen **Flash Variant / CTA Object / Closing Touch**.

- **`plan/cue-sheet.md` & `plan/cue-sheet.json`** — Identical cue lists (`md` human table + `json` for `scripts/sfx/render-stem.mjs`). Columns: time (`measured`/`estimated`), layer (`transient`/`body`/`tail`), SFX ID & effect name, triggering object, pan (`-0.6..+0.6`), lead in ms (`100–133 ms` default for whoosh/riser).

## 2. Multi-Aspect Formats

| Format | Ukuran | Penyesuaian |
|---|---|---|
| **Vertikal (utama — TikTok / Reels / Shorts)** | `1080 × 1920` | Semua aturan zona aman berlaku (`top 220`, `bottom 384`, `right 130`, `left 72`) |
| **Persegi (Feed)** | `1080 × 1080` | Ukuran huruf tetap sama; hilangkan zona aman bawah 20%; area konten `y: 72..1008` |
| **Lanskap (YouTube)** | `1920 × 1080` | Ukuran huruf tetap sama; gunakan layout dua kolom dengan margin `96 px` |

Skala huruf tidak pernah diperkecil di format lain. Kalau konten tidak muat, kurangi isi — bukan ukuran huruf.

## 3. Contoh Seri Konten Explainer

| Seri | Isi | Penanda | Elemen khas |
|---|---|---|---|
| **Explainer Cepat** | Satu konsep dijelaskan visual | Pill border `line` | Diagram alur atau karakter + UI berdata, satu sorotan aksen |
| **Sebelum → Sesudah** | Masalah vs solusi nyata | Pill border `accent` | Kartu "sebelum" putus-putus, lalu morph jadi kartu "sesudah" |
| **Bedah Sistem / Proses** | Cara kerja langkah demi langkah | Pill border `cobalt` (sekunder) | Papan status bergerak, angka hitung naik, microinteraction aktif |
| **Bebas / Storytelling** | Narasi 30 dtk – 2+ menit | Opsional | Campuran adegan literal, karakter solid-fill, widget, & tipografi kinetik |

Nama seri tidak mengikat durasi. Durasi video selalu mengikuti panjang voice-over asli.

## 4. Panduan Iterasi & Revisi

1. Mulai dari **Analyze & Storyboard** dulu (atau langsung bangun penuh jika user meminta one-shot). Setelah urutan beat, adegan literal, dan cue SFX cocok, lanjut bangun scene Remotion.
2. Untuk video panjang (1–2+ menit), bangun modular per batch `6–8` scene (`scenes/Scene01.tsx`...) dan cek `npx tsc --noEmit` tiap batch.
3. Saat revisi setelah render, fokuskan satu perubahan per putaran (misal timing, teks, transisi, atau tema warna) supaya rapi dan tidak merusak beat lain.
4. Untuk mengganti warna brand di video berikutnya, cukup jalankan `scripts/apply-theme.mjs` (tidak perlu ubah manual file aturan skill).
