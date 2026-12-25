---
name: faceless-explainer
description: >-
  Use when creating, editing, or styling a faceless full motion-graphic explainer video
  (1080x1920 vertical, 1080x1080 square, or 1920x1080 landscape at 60 fps in Remotion) driven
  by a finished voice-over (15 seconds to 2+ minutes): personalized 2-color Dark Studio brand
  theme onboarding with instant 1-frame HTML preview and persistent saved theme (changeable
  anytime), Art Direction v2 (3-layer selective colour, solid-fill characters, literal scenes,
  data-filled UI), Motion v3 by default (one continuous camera track, carry/morph beat
  boundaries, anti-rush readability holds, shutter motion blur, script-adaptive widget bank),
  rich design catalogs (57 backgrounds, 36 effects, 49 kinetic text techniques, 40 transitions,
  23 object families, 17 camera moves, 16 motion families, 18 living motions), and a built-in
  147-recipe deterministic SFX stem synthesizer automatically mixed under the untouched VO.
  Not for on-camera talking-head footage.
---

# `/faceless-explainer` — Kinetic Studio Faceless Motion Graphic Explainer (`v1`)

Production workflow for **faceless full motion-graphic explainer videos** in **Remotion 4 (`60 fps`)**, driven by the user's finished voice-over (from 15 seconds up to 2+ minutes).

- **Visual & Motion Standard:** **Art Direction v2** (3-layer selective color, solid-fill characters, literal scenes, data-filled UI) + **Motion v3** (one continuous camera track, carry/morph boundaries, anti-rush holds, shutter blur, script-adaptive widgets) are **ACTIVE BY DEFAULT**. (`Motion: v2` can be set in `plan/brief.md` to opt out to per-beat camera mode.)
- **Portable `<skill-dir>`:** In all commands below, resolve `<skill-dir>` to the installed directory containing this `SKILL.md` (for example `~/.gemini/config/skills/faceless-explainer` in Antigravity or `~/.claude/skills/faceless-explainer` in Claude Code). Never hardcode a user-specific absolute path.
- **Language:** Instructions are English; Indonesian creative direction, copywriting guidance, catalog entries, and the Don't list are preserved verbatim. All on-screen text follows the language of the user's voice-over (default: Bahasa Indonesia unless the VO is in another language).

---

## Brand Color Theme System (Onboarding & On-Demand Re-Theme)

Every creator gets their own distinct Dark Studio color identity instead of a generic fixed palette. The active theme is stored in `<skill-dir>/state/brand-theme.json` and automatically injected into the Remotion token templates (`templates/theme.template.ts.txt` and `templates/juicy-theme.template.ts.txt`). **Never hand-edit color hexes across markdown rule files.**

### Check Theme Status First (Every Run)

Run:
```bash
node "<skill-dir>/scripts/apply-theme.mjs" --status
```

### Flow A — First-Time Setup (`configured: false`) OR User Asks to Change Theme ("ganti tema warna" / "ubah warna")

Run this interactive flow **before** building a video (and immediately after installing dependencies during first-time setup):

1. **Ask the user for their 2-color combination** (in simple Indonesian or the user's language):
   - **Warna 1 (Dasar Gelap / Atmosphere):** warna nuansa latar & kartu (otomatis diturunkan ke tone gelap elegan agar karakter putih solid & efek glow tetap tajam).
   - **Warna 2 (Aksen Terang / Highlight):** warna sorotan kata kunci, garis batas UI, & aksen utama (otomatis dikalibrasi lolos kontras WCAG $\ge 4.5:1$).
   - Also show the **5 ready-to-pick presets** (`node "<skill-dir>/scripts/apply-theme.mjs" --list-presets`):
     1. `obsidian-gold` — Hitam Obsidian + Emas Hangat (elegan, premium, edukasi bisnis)
     2. `forest-mint` — Hijau Hutan Gelap + Mint Cerah (segar, produktivitas, self-improvement)
     3. `charcoal-coral` — Abu Arang + Coral Hangat (enerjik, storytelling, opini)
     4. `plum-lavender` — Ungu Gelap + Lavender Elektrik (kreatif, AI, desain)
     5. `midnight-cyan` — Navy Gelap + Cyan Terang (tech, sistem, futuristik)
2. **Generate palette breakdown + 1-frame visual preview (`theme-preview.html`):**
   - For a preset:
     ```bash
     node "<skill-dir>/scripts/apply-theme.mjs" --preset <preset-name> --preview "<workspace>/theme-preview.html"
     ```
   - For custom 2 colors (accepts hex `#RRGGBB` OR Indonesian/English color names like `hijau`, `emas`, `navy`, `coral`, `ungu`, `merah`, `kuning`, `biru`, `putih`, etc.):
     ```bash
     node "<skill-dir>/scripts/apply-theme.mjs" --base "<color1>" --accent "<color2>" --preview "<workspace>/theme-preview.html"
     ```
3. **Present the result & wait for user approval (ACC):**
   - Show the printed **color role breakdown** (latar, kartu, teks, aksen utama, status sekunder, skor kontras WCAG) cleanly to the user.
   - Open `<workspace>/theme-preview.html` (or give the exact clickable path so the user can open it in their browser in 1 second — it displays a full 1080×1920 1-frame mock explainer composition with Layer 1 ambient room, Layer 2 solid-fill character, Layer 3 data-filled UI card, headline with accent highlight, and swatches).
   - Ask: *"Apakah kombinasi warna ini sudah cocok, atau mau diatur ulang (lebih hangat / lebih terang / ganti salah satu warna)?"*
   - If the user wants adjustments, re-run `--preview` until approved.
4. **Apply & persist on user ACC:**
   ```bash
   node "<skill-dir>/scripts/apply-theme.mjs" --apply --base "<color1>" --accent "<color2>" --preview "<workspace>/theme-preview.html"
   ```
   *(Or `--apply --preset <preset-name> ...`)*
   - This sets `configured: true` in `<skill-dir>/state/brand-theme.json` and updates the marked token blocks in `templates/theme.template.ts.txt` and `templates/juicy-theme.template.ts.txt`.
   - From this point on, **never ask about colors again** unless the user explicitly asks to change their theme!

### Flow B — Subsequent Runs (`configured: true`)

- Silently use the saved theme in `state/brand-theme.json` and the already-synced `templates/theme.template.ts.txt` + `templates/juicy-theme.template.ts.txt`. Proceed straight to video production.

---

## Core Invariants (Every Stage)

1. **Voice-over is final audio.** Never rewrite, TTS, cut, speed up, slow down, or replace the user's finished VO. Visuals follow narration. Video duration = exact VO duration. No background music unless explicitly requested and supplied by the user.
2. **Honesty.** Tag every timing as `measured` (real basis: user's word-level timestamp JSON or probed audio length) or `estimated` (needs verification). Never claim to have heard audio, viewed stills, or rendered video unless actually executed.
3. **Isolation.** Each video lives in its own self-contained folder `src/faceless-explainer/<slug>/` with its own copied `theme.ts` and `juicy-theme.ts`. Never import from another video or from `<skill-dir>`.
4. **Remotion frame-driven engineering (strict).**
   - Every animation is a pure function of `useCurrentFrame()` (`interpolate`, `spring`, `Easing`, fractional frames — never `Math.floor(frame)` on micro-animations).
   - No CSS `transition`, `@keyframes`, `animation`, `Math.random()` (always use `random(seed)` from `remotion`), or `Date.now()`.
   - Author all durations in milliseconds via `ms(x)` at `60 fps`.
   - Use `npx tsc --noEmit` (or `npm run lint` if configured) after building scenes, and verify registration with `npx remotion compositions` before rendering stills or MP4.
5. **Faceless only.** Never invent presenter footage, talking-head cutouts, or studio host layers.
6. **Audio ready-to-upload in Remotion.** Wire BOTH the untouched VO (`<Audio src={staticFile('faceless-explainer/<slug>/<vo-file>')} />`) AND the rendered SFX stem (`<Audio src={staticFile('faceless-explainer/<slug>/sfx-stem.wav')} />`) inside the root Remotion composition so `npx remotion render` exports a complete MP4 with synchronized VO + SFX.

---

## Paths & Naming

| Item | Path |
|---|---|
| Skill root (`<skill-dir>`) | Global skills directory containing `faceless-explainer/SKILL.md` |
| Saved brand theme | `<skill-dir>/state/brand-theme.json` |
| Cross-video variation state | `<skill-dir>/state/video-log.md` |
| Per-video plan files | `src/faceless-explainer/<slug>/plan/` (`brief.md`, `script.md`, `beats.json`, `storyboard.md`, `cue-sheet.md`, `cue-sheet.json`, `sfx-report.md`) |
| Per-video Remotion module | `src/faceless-explainer/<slug>/` (`theme.ts`, `juicy-theme.ts`, `primitives.tsx`, `timeline.ts`, `Composition.tsx`, `scenes/Scene01.tsx`...) |
| Per-video runtime assets | `public/faceless-explainer/<slug>/` (copied VO file, generated `sfx-stem.wav`, optional user images) |
| Composition ID in `src/Root.tsx` | `FE-<slug>` (e.g. `FE-01-cara-kerja-ai`), `1080×1920`, `60 fps` (or `1080×1080` / `1920×1080` if requested) |
| Final MP4 output | `out/<slug>.mp4` |

---

## Long-Form Support (Videos 1–2+ Minutes)

This skill supports short clips (15–45 s) AND long-form explainers (60–180+ s). When VO duration exceeds **45 seconds**:
1. **Never read raw timestamp JSON into context.** Always run `scripts/compact-timestamps.mjs` first to produce a compact `plan/script.md`.
2. **Modular scene files.** Place each beat (or tightly coupled beat pair) in `src/faceless-explainer/<slug>/scenes/Scene01.tsx` ... `SceneNN.tsx`. Keep `Composition.tsx` thin (camera rig + `<Sequence>` scheduling + `<Audio>` tracks).
3. **Batch build & typecheck.** Build **6–8 scenes per batch**, running `npx tsc --noEmit` after each batch before moving to the next batch. This prevents context truncation and catches TypeScript errors immediately.
4. **Scaled variation counters.** Scale the 30-second minimum counts proportionally across the duration (every consecutive beat still changes background, object family, text technique, text layout, and exit mechanism). For videos ≥ 75 s, you may place up to **2 flash climax scenes** (spaced at least 35 s apart, different flash variants).
5. **Exact VO length.** Always measure real VO duration with `ffprobe` (`ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<vo-path>"`) so `durationInFrames = Math.ceil(durationSec * 60)` and `cue-sheet.json`'s `durationMs = Math.round(durationSec * 1000)` match the audio down to the millisecond.

---

## Production Stages & What to Load

Always load first: `style-bible.md`, `art-direction-v2.md`, `art-direction-v3.md` (unless brief says `Motion: v2`), and this `SKILL.md`. Load catalogs on demand using Grep for individual entries rather than reading entire files.

| Stage | What to do | Load on demand | Output / Gate |
|---|---|---|---|
| **0. Theme Check** | Run `apply-theme.mjs --status`. If `configured: false` (or user asked to change colors), run the Brand Color Theme onboarding flow above until ACC. | `scripts/apply-theme.mjs` | `state/brand-theme.json` configured + templates synced |
| **1. Analyze** | Verify VO file path & measure exact duration via `ffprobe`. If word-level timestamp JSON exists, run `node "<skill-dir>/scripts/compact-timestamps.mjs" "<json>" "src/faceless-explainer/<slug>/plan/script.md"`. (If no JSON exists, check if local Whisper/WhisperX is available to generate word timestamps; otherwise use the user's script and mark timings `estimated`.) Split narration into beats at natural phrase pauses (~1.4–3.5 s, avg ~2.3 s). | `references/formats.md`; `references/copywriting.md` (only if helping refine script before recording) | `plan/brief.md`, `plan/script.md`, `plan/beats.json` — **Gate A: user approves beats** *(skip pause only if user asked for full auto / one-shot build)* |
| **2. Storyboard & SFX Cue Sheet** | Read `state/video-log.md`. For every beat, specify: meaning, Layer 1 (environment + ambient light), Layer 2 (solid-fill characters/props), Layer 3 (UI + real data strings), main visual scale (60–70%), kinetic text technique + layout (keyword-only default), continuous camera track segment (v3), carry-in / carry-out boundary, >= 2 micro-animations + H-NN living motion, Masuk/Hold/Keluar ms budget, card word budget, and SFX cues. Run counter self-audit + quota ledger T-1 (`A <= 3`, `B <= 3`). Write both `plan/cue-sheet.md` and `plan/cue-sheet.json` (`SFX: rich` default). | Selection indexes of `catalogs/backgrounds.md`, `transitions.md`, `text-kinetic.md`, `objects.md`, `camera.md`, `motion.md`, `juicy.md`, `sfx.md` (Grep chosen entries); `references/smoothness-tuntas.md`; `references/audio-sfx.md`; `catalogs/components.md` (if needed) | `plan/storyboard.md`, `plan/cue-sheet.md`, `plan/cue-sheet.json` — **Gate B: user approves storyboard** *(or proceed if user requested full auto)* |
| **3. Build & SFX Stem** | Copy VO to `public/faceless-explainer/<slug>/`. Generate SFX stem: `node "<skill-dir>/scripts/sfx/render-stem.mjs" "src/faceless-explainer/<slug>/plan/cue-sheet.json" "public/faceless-explainer/<slug>/sfx-stem.wav" --vo "<vo.wav>" --report "src/faceless-explainer/<slug>/plan/sfx-report.md"` (note: if VO is `.mp3`/`.m4a`, convert a temporary 48 kHz WAV copy via `ffmpeg` for `--vo` sidechain analysis without altering the original VO). Copy `templates/theme.template.ts.txt` -> `theme.ts` and `templates/juicy-theme.template.ts.txt` -> `juicy-theme.ts`, copy needed primitives from `references/juicy-primitives.md` -> `primitives.tsx`, write `timeline.ts`, build `scenes/Scene*.tsx` (in batches of 6–8 for long videos) + `Composition.tsx` (with VO + SFX `<Audio>` tracks), register `FE-<slug>` in `src/Root.tsx`, and run `npx tsc --noEmit`. | `references/remotion-mapping.md`; `references/juicy-primitives.md`; `references/smoothness-tuntas.md` | Remotion module + `sfx-stem.wav` + `sfx-report.md` passing TypeScript check |
| **4. Visual QA & Render** | Run `npx remotion compositions` to confirm `FE-<slug>`, `1080×1920`, `60 fps`, and exact frame count. Render key stills (`npx remotion still FE-<slug> out/stills/<slug>-f<N>.png --frame=<N>`) at hook, Masuk ends, Keluar starts (tuntas check), transition midpoints, camera extremes, flash peak, and final frame. Inspect stills against `references/qa-checklist.md`. Fix any visual/clipping/overlap issues. When ready (or requested), render the final MP4: `npx remotion render FE-<slug> out/<slug>.mp4 --codec=h264`. | `references/qa-checklist.md` | Verified stills + final `out/<slug>.mp4` |

### Catalog Grep Recipe

Every catalog in `<skill-dir>/catalogs/` begins with a compact one-line-per-entry selection index, followed by `### <ID> <Name>` blocks. Fetch individual entries instead of loading whole catalogs:
- `B-NN` Backgrounds (57) & `E-NN` Effects (36) -> `catalogs/backgrounds.md`
- `T-NN` Kinetic text (49) & `L-NN` Text layouts (15) -> `catalogs/text-kinetic.md`
- `X-NN` Transitions (40) & `F-NN` Flash variants (4) -> `catalogs/transitions.md`
- `O-NN` Object families (23) -> `catalogs/objects.md`
- `K-NN` Camera moves (17) -> `catalogs/camera.md`
- `M-NN` Motion families (16) & `H-NN` Living motion (18) -> `catalogs/motion.md`
- `J-NN` Motion v3 widgets, boundaries & micro-kit (21) -> `catalogs/juicy.md`
- `S-NNN` Synthesized SFX recipes (147) + trigger map -> `catalogs/sfx.md`

---

## Cross-Video State

`<skill-dir>/state/video-log.md` holds four fields (`last_video`, `flash_variant`, `cta_object`, `signature_closer`) so consecutive videos never repeat the same flash variant, CTA widget, or closing touch. Read it during Storyboard; update it only after the user confirms a video is finished.

---

## Resuming Across Sessions

If starting a new chat session on an existing `<slug>`, check `src/faceless-explainer/<slug>/plan/` and resume from the first missing stage output without redoing already-approved stages.
