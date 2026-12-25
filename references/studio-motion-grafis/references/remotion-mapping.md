# Remotion Mapping and Motion Tokens

Load at the **build** stage. Part A defines the motion tokens and patterns; Part B maps every motion, camera, blur, and audio contract cleanly to **Remotion 4 (`60 fps`, frame-driven TypeScript/React)**.

## A. Motion Tokens and Patterns

### Token Easing
Pilih easing menurut jenis gerak. Satu easing dominan (`fm.ease.out`) dipakai untuk >= 50% gerak standar; untuk widget, kamera kontinu, dan morph v3 gunakan `JM_EASINGS` (jangan campur dua keluarga easing di dalam satu elemen yang sama).

| Token | Nilai | Pemakaian |
|---|---|---|
| `fm.ease.out` | `cubic-bezier(0.16, 1, 0.3, 1)` | Default untuk opacity, warna, teks masuk |
| `fm.ease.outQuart` | `cubic-bezier(0.25, 1, 0.5, 1)` | Hitung angka, progress bar, draw-on, bar grafik |
| `fm.ease.snap` | `cubic-bezier(0.05, 0.7, 0.1, 1)` | Masuknya hook dan benturan: sangat cepat lalu mengunci |
| `fm.ease.glide` | `cubic-bezier(0.83, 0, 0.17, 1)` | Perpindahan jauh, pergantian lapisan latar, morph jarak jauh |
| `fm.ease.whip` | `cubic-bezier(0.76, 0, 0.24, 1)` | Transisi cepat (push, whip, type-through) |
| `fm.ease.anticipate` | `cubic-bezier(0.36, 0, 0.66, -0.56)` | Tarik mundur sedikit sebelum meluncur |
| `fm.ease.settle` | `cubic-bezier(0.34, 1.3, 0.64, 1)` | Pengganti overshoot halus bila spring tidak dipakai |
| `fm.ease.in` | `cubic-bezier(0.7, 0, 0.84, 0)` | Keluar |
| `fm.ease.inOut` | `cubic-bezier(0.65, 0, 0.35, 1)` | Perubahan warna dan opacity yang perlu masuk dan keluar halus |
| `fm.ease.camera` | `cubic-bezier(0.45, 0, 0.2, 1)` | Gerak kamera halus: mulai dan berhenti di kecepatan nol |
| `fm.ease.linear` | `linear` | Partikel, garis lantai, jam hitung (readout), loop konstan |
| `steps(n)` | kuantisasi frame | Meter segmen, efek ketik |

### Token Spring
| Token | Nilai | Pemakaian |
|---|---|---|
| `fm.spring.smooth` | `stiffness: 120, damping: 22, mass: 1` | Perpindahan posisi/ukuran tanpa memantul, morph, kartu |
| `fm.spring.crisp` | `stiffness: 242, damping: 26, mass: 1` | Benturan cepat: kata besar, badge, perpindahan antar beat |
| `fm.spring.snappy` | `stiffness: 187, damping: 23, mass: 1` | Elemen kecil, penekanan (pantulan sangat halus) |
| `fm.spring.bouncy` | `stiffness: 120, damping: 15, mass: 1` | Bounce halus untuk objek lunak: node, swatch, tombol |

Aturan: objek lunak (kartu, tombol, node) pakai spring untuk posisi/ukuran/radius; objek keras/mekanik pakai keluarga gerak lain (`catalogs/motion.md`); opacity, warna, dan blur pakai easing. Bounce maksimal 1 osilasi pada objek/shape, bukan pada teks panjang.

### Token Durasi (`60 fps`, tulis dalam ms dengan `ms()`)
| Token | Nilai | Pemakaian |
|---|---|---|
| `fm.dur.micro` | `140 ms` (~8 f) | Perubahan warna kecil |
| `fm.dur.fast` | `230 ms` (~14 f) | Elemen kecil, keluar |
| `fm.dur.base` | `350 ms` (~21 f) | Masuk standar |
| `fm.dur.slow` | `520 ms` (~31 f) | Draw-on |
| `fm.dur.hero` | `690 ms` (~41 f) | Hook, hitung angka besar, batas atas 1 animasi utama |
| `fm.dur.stagger` | `80 ms` (~5 f) | Jeda antar elemen berurutan |

### Pola Gerak Standar
| Pola | Perlakuan | Durasi |
|---|---|---|
| Teks masuk | Naik 48 px + blur 10 -> 0 px + opacity 0 -> 1, per baris (mask reveal) | `350 ms`, `ease.out` |
| Hook masuk | Mulai di `0.1 s` (frame 6), `ease.snap` | `dur.hero` |
| Kartu masuk | Skala `0.94 -> 1` + opacity `0 -> 1` | `spring.smooth`, opacity `350 ms` |
| Objek/shape masuk | Skala `0.6 -> 1` dengan bounce halus atau keluarga gerak sesuai watak | `spring.bouncy`, jeda `stagger` |
| Garis/diagram | Draw-on (strokeDashoffset) | `520 ms`, `ease.outQuart` |
| Angka | Hitung naik dari 0 | `690 ms`, `ease.outQuart` |
| Meter segmen | Segmen terisi satu per satu | `steps(n)`, `45 ms` per segmen |
| Sorotan kata | Warna ke `accent` + chip menyapu atau garis bawah digambar | `290–460 ms` |
| Penekanan | Skala `1 -> 1.04 -> 1`, sekali saja | `spring.snappy` |
| Tumpukan kartu | Kartu baru masuk dari bawah, kartu lama naik | `spring.smooth`, jeda `stagger` |
| Shake | Bergetar 3–6 px, 3 siklus, peluruhan cepat (hanya error/kaget/benturan, kuota grup A) | `140–230 ms` |
| Keluar | Opacity `1 -> 0` + naik 24 px + blur `0 -> 6 px` | `230 ms`, `ease.in` |

## B. Mapping to Remotion 4 (Frame-Driven Strict)

| Requirement | Remotion Implementation |
|---|---|
| `cubic-bezier(...)` | `Easing.bezier(a, b, c, d)` inside `interpolate(..., {easing})`; already defined in `theme.ts` and `juicy-theme.ts` |
| Springs | `spring({frame: frame - start, fps, config: fm.spring.smooth})` |
| `steps(n)` / typewriter | `Math.floor((frame - start) / ms(stepMs))` |
| `linear` | `Easing.linear` (particles, floor lines, readouts, seamless loops only; never object travel) |
| `60 fps` time-based timing | Author every duration in ms via `ms(x) = Math.round((x * FPS) / 1000)`; never drop to `30 fps` |
| Hook at `0.1 s` | Frame `6` (`ms(100)`) |
| Glow pulse & breathing bg | Pure sinusoids of `frame / fps` (e.g., `0.9 + 0.1 * Math.sin(2 * Math.PI * (frame / fps) / 4)`); animate glow opacity, never CSS keyframes |
| Living motion (`H-NN`) | Deterministic sinusoids of fractional `frame / fps`, loop length multiple of `1 s`, amplitude ramp-in `350 ms` after entry finishes, `<= 3%` scale / `10 px` / `4 deg` |
| Randomness | `random(seed)` from `remotion` with deterministic seed; NEVER `Math.random()` |
| Grain 12 fps flicker | `random(\`grain-\${Math.floor(frame / (fps / 12))}\`)` |
| Shake & Impact kick | Deterministic `amp * decay * Math.sin(t * k)` with attack/release envelope; obeys Quota Group A |
| Word-synced reveals | Drive from measured word onsets in `timeline.ts` (from `plan/script.md`) |
| Beat overlap (30–40%) | Adjacent `<Sequence>` blocks overlapping at boundaries so Out and In bridge seamlessly without blank frames |
| Camera rig (v3 default) | One `<JmWorldCamera>` wrapper (`references/juicy-primitives.md` section 3) driven by `timeline.ts` camera track (`scale <= 1.25`, overscan `1.12`, parallax `0.3 / 1.0 / 1.6`) |
| Motion blur (v3 default) | `<JmShutterBlur>` (8 samples final / 1 sample draft) on solid cards & sharp text only; backgrounds, images, and wide gradients stay outside and use `computeVelocityBlur` when moving `> 12 px/f` |
| Sub-pixel motion | Pass fractional pixel values to CSS `transform` (no `Math.round` on animated coordinates) |
| **VO + SFX Ready-to-Upload MP4** | Mount BOTH the untouched VO (`<Audio src={staticFile('faceless-explainer/<slug>/<vo-file>')} />`) AND the rendered SFX stem (`<Audio src={staticFile('faceless-explainer/<slug>/sfx-stem.wav')} />`) inside `Composition.tsx` (levels & VO ducking are already baked into `sfx-stem.wav`, VO volume = `1`) |

### Fonts (`@remotion/google-fonts`)
Loaded in `theme.ts`: `Archivo` (`800`, `900`), `Inter` (`400`, `500`, `600`), `JetBrains Mono` (`400`, `500`), `Instrument Serif` (italic `400`).

### Gradient Text
Use `background: fm.grad.text; WebkitBackgroundClip: 'text'; WebkitTextFillColor: 'transparent'` with `filter: fm.glow.textFilter` (or `fm.grad.accent` + `fm.glow.accentFilter`), because `textShadow` does not render cleanly under `background-clip: text`.

### Per-Video Module Layout (`src/faceless-explainer/<slug>/`)
- `theme.ts` (copied from `templates/theme.template.ts.txt`, already themed with the user's saved brand colours)
- `juicy-theme.ts` (copied from `templates/juicy-theme.template.ts.txt`)
- `primitives.tsx` (copied needed blocks from `references/juicy-primitives.md`)
- `timeline.ts` (VO duration, measured/estimated beat boundaries, word onsets, Masuk/Hold/Keluar windows, v3 camera track)
- `scenes/Scene01.tsx` .. `scenes/SceneNN.tsx` (modular per beat — essential for 1–2+ minute videos!)
- `Composition.tsx` (root component: background base + `<JmWorldCamera>` + `<Sequence>` schedule + VO `<Audio>` + SFX `<Audio>`)
- Registered in `src/Root.tsx` as `id="FE-<slug>"`, `width={1080}`, `height={1920}`, `fps={60}`, `durationInFrames={Math.ceil(durationSec * 60)}`.
