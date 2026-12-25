# Juicy motion bank (Motion v3 — active by default)

Active by default (`art-direction-v3.md`). All colours automatically inherit from the user's active Brand Theme (`theme.ts` / `juicy-theme.ts`) + Art Direction v2. Code for every entry: `references/juicy-primitives.md` (copy into the video's own module; never import from the skill folder).

Use: read only the selection index, choose entries, fetch each with `Grep pattern="^### J-01 " -A 12` on this file. IDs use the prefix `J-` (the prefix `U-` is taken by the open ambiguities in style-bible.md). SFX candidates are existing `S-NNN` recipes in `catalogs/sfx.md` (fetch with `Grep pattern="^### S-043 " -A 8`); this catalog does not change the SFX system.

Rules that apply to every entry: Masuk <= 50% / Hold >= 20% and >= 0.4 s / Keluar <= 30% of the beat; MOVE 32-41 f (530-690 ms); card text 2-5 words visible >= 0.25 s/word + 0.5 s; >= 2 micro-animations (J-30..J-35 or H-NN); widgets are Layer 3 UI on `JM_COLORS.surface` (`cardSlate`), `JM_COLORS.border` (`brandAccent`), data-filled with strings from the narration; widget beats count toward "UI + code beats <= 25%".

## Selection index (21; ID name - cocok untuk)
J-01 Social post lift - Ekspektasi sosial, persepsi publik, hook kontras
J-02 Adaptive card deck - Mitos vs fakta, pilihan, kebiasaan buruk vs baik
J-03 Glass folder carried symbol - Organisasi, mode fokus, suite alat, reset
J-04 Pause bar - Titik balik, melambat, gangguan yang berhenti
J-05 Calm focus to energy gauge - Energi, pulih, tumbuh, hasil terukur
J-06 Calendar to map radar - Jadwal, tenggat, lokasi, pengiriman
J-07 Continuous wave landscape - Tren, proses majemuk, perjalanan waktu
J-08 Payoff toggle card - Ringkasan, kebiasaan yang bisa dilakukan, CTA
J-09 Opening kinetic hook - Pembuka: pill, baris judul, garis bawah tergambar
J-10 Liquid accent wipe - Pergantian dunia dengan sapuan cair diagonal
J-11 Topic vector icons - Ikon sesuai topik untuk simbol terbawa dan chip
J-20 Carry (persistent object) - Satu objek melintasi batas beat tanpa diganti
J-21 Radial iris expand - Kartu mengembang menjadi dunia berikutnya
J-22 SVG path morph - Kurva menjadi bentuk lain (gelombang menjadi kapsul)
J-23 Container morph - Kotak berpindah geometri atau bentuk di beat berikutnya
J-30 Cursor arc, press, ripple - Tindakan pengguna: klik, pilih, tap
J-31 Sparkle cluster - Kilau di kata/lencana penting
J-32 Word rise with highlight - Teks kinetik berbasis onset kata terukur
J-33 Typing caret and pill text - Pencarian, prompt, pertanyaan yang diketik
J-34 Underline draw-on and corner handles - Penekanan satu frasa kunci
J-35 Toggle thumb stretch - Saklar menyala, status berubah

## Widgets

### J-01 Social post lift
Cocok untuk: ekspektasi sosial, persepsi publik, hook kontras.
Anatomi: Masuk 520 ms (card lift, `enter`); Hold 1.6-2.2 s (cursor taps the heart at ~40% of Hold, counter counts up, comments stagger 4-7 f); Keluar 530 ms (comments lift into the next beat's geometry, J-20).
Layers: L1 ambient light; L2 avatar/props solid fill (AD v2 skin/clothes tokens); L3 feed card on `JM_COLORS.surface`, handle/like count/comment strings from the narration.
Code: `SocialPostToFocusLift`. Micro: J-30, J-31, heart pulse, number count-up.
Remotion: cursor and counter are functions of fractional frame; no `Math.floor(frame)`.
SFX: S-043, S-032, S-039, S-035.

### J-02 Adaptive card deck
Cocok untuk: mitos vs fakta, pilihan, kebiasaan buruk vs baik.
Anatomi: Masuk 520 ms; Hold per card 65-95 f (>= 0.25 s/word + 0.5 s), **2-3 readable cards, not 4 rushed**; Keluar 530 ms (alternate the exit mechanism, `art-direction-v3.md` section 2). Modes `myth-truth` and `focus-filter`.
Layers: L3 cards on `JM_COLORS.surface`; reject state uses `alert-red`, confirm `wa-green` (semantic micro colour, AD v2).
Code: `AdaptiveCardDeck`. Micro: J-33 search pill typing, Ken Burns on the card image, J-30.
SFX: S-078, S-079, S-130, S-002.

### J-03 Glass folder carried symbol
Cocok untuk: organisasi, mode fokus, suite alat, reset pikiran.
Anatomi: Masuk 580 ms; Hold 1.4-1.8 s; Keluar 530 ms. **One** persistent squircle (the carried symbol) travels from the folder to the centre and keeps `opacity: 1` (J-20).
Layers: L3 frosted glass built from `JM_COLORS.surface` at 60-85% + `JM_COLORS.border` rim; icon from J-11.
Code: `GlassFolderAndCarriedSymbol`.
SFX: S-109, S-083, S-035.

### J-04 Pause bar
Cocok untuk: titik balik, melambat, gangguan yang berhenti.
Anatomi: Masuk 520 ms; Hold 1.2-1.8 s (bar pauses or scatters distraction badges with simple physics, M-03/M-09 family); Keluar 530 ms.
Code: `AdaptivePauseBar`. Micro: J-30, badge scatter.
SFX: S-044, S-021.

### J-05 Calm focus to energy gauge
Cocok untuk: energi, pulih, tumbuh, hasil terukur (number must be exactly the spoken one, D-18).
Anatomi: Masuk 580 ms; Hold 1.6-2.2 s (gauge fills, counter counts up); Keluar 530 ms. The focus card expands by `clipPath: circle(...)` into the gauge (J-21).
Code: `CalmFocusToEnergyStage`. Micro: bubbling droplets, count-up.
SFX: S-048, S-047.

### J-06 Calendar to map radar
Cocok untuk: jadwal, tenggat, lokasi, pengiriman.
Anatomi: Masuk 580 ms; Hold 1.6-2.2 s; Keluar 530 ms. The active date badge (`alert-red`, semantic) expands radially into the radar; the 2.5D box cross-morphs (12 f overlap) into the target reticle, never a swap.
Code: `CalendarToMapRadarStage`.
SFX: S-053, S-049, S-040.

### J-07 Continuous wave landscape
Cocok untuk: tren, proses majemuk, perjalanan waktu.
Anatomi: Masuk 690 ms; Hold 2.0-3.0 s while the tracer orb rides the crest (camera follows on the track, speed under the reading limit); Keluar 690 ms by wave collapse (J-22). Milestone badges use J-11 icons chosen from the narration.
Code: `ContinuousWaveLandscape`. Parallax from the global camera track, not a second camera.
SFX: S-046, S-050, S-139.

### J-08 Payoff toggle card
Cocok untuk: ringkasan, kebiasaan yang bisa dilakukan, CTA (one CTA, light, with a reason; vary the CTA object between videos, style-bible section 9).
Anatomi: Masuk 580 ms; Hold 2.0-2.6 s (pointer presses three stretchy toggles in sequence, header gradient from `cobalt`/`accent`); Keluar: carry into the closing composition or a custom closing frame matching the creator's CTA/topic.
Code: `DarkAuroraPayoffCard` (without the portal part). Micro: J-30, J-35.
SFX: S-033, S-128, S-132.

### J-09 Opening kinetic hook
Cocok untuk: pembuka (starts at frame 6, readable <= 0.7 s, style-bible section 8).
Anatomi: pill + title lines rise with offset-property motion (opacity done by ~30%, blur clear by ~65%, translation 100%), SVG underline draws on, handle tag glides in. Hold until the first phrase ends.
Code: `OpeningKineticHook`, `CursorWatermarkBadge`. Micro: J-31, J-34.
SFX: S-035, S-012, S-016.

### J-10 Liquid accent wipe
Cocok untuk: pergantian dunia dengan sapuan cair diagonal (a transition entry, counted as a transition type and against quota rules).
Anatomi: 41 f diagonal move; the wipe sits **outside** the shutter-blur accumulation and uses directional velocity blur.
Code: `LiquidAccentWipe`.
SFX: S-017, S-071.

### J-11 Topic vector icons
Cocok untuk: ikon yang sesuai topik (spark, brain, battery, heart, sun, leaf, clock, target, play, pause, shield, chat, bookmark, copy, pin, check, bolt, x). Choose by meaning; never reuse a reference prop for an unrelated topic.
Code: `JmVectorIcon`. Fill/stroke from the base palette; AD v2 solid-fill look.
SFX: S-035.

## Boundaries (extend X-01 and X-13; see `art-direction-v3.md` section 2)

### J-20 Carry (persistent object)
Cocok untuk: satu objek melintasi batas beat. Base recipe: X-01 Morph (shared element).
Parameter: 580-690 ms; the object keeps `opacity: 1`; incoming content is pre-rendered (opacity starts ~15%) and lands on the exact target geometry; velocity handed on from Keluar to Masuk.
Remotion: one element animated across beats (hoist it above the `Sequence` split), never two alternating elements.
SFX: S-040, S-024.

### J-21 Radial iris expand
Cocok untuk: kartu mengembang menjadi dunia berikutnya. Base recipe: X-13 Iris.
Parameter: 520-690 ms, `clipPath: circle(r% at x y)` from the card's centre; target content is already laid out.
SFX: S-031.

### J-22 SVG path morph
Cocok untuk: kurva menjadi bentuk lain.
Parameter: 580-690 ms; the same path flattens (`y` to the target line, width shrinks) while its colour cross-fades into the destination shape; no detached second element.
SFX: S-046, S-073.

### J-23 Container morph
Cocok untuk: kotak berpindah geometri/bentuk di beat berikutnya (e.g. a 900 x 1480 r48 card docking into the next layout).
Parameter: 580-690 ms; animate `transform` + `opacity`, lock content space so layout does not jump (remotion-mapping.md "Morph implementation").
SFX: S-041, S-040.

## Micro-kit

### J-30 Cursor arc, press, ripple
Quadratic Bezier arc (`bendPx` 40-80), press dip `scale 1 -> 0.80 -> 1.06 -> 1` over 16 f at the click frame, expanding ring ripple in `accent`. Code: `AnimatedJmCursor`. SFX: S-042, S-032, S-036.

### J-31 Sparkle cluster
Three 4-point sparkles with delays 0/5/9 f, pop then twinkle (sinusoid of fractional frame), small rotation. Code: `SparkleCluster`. SFX: S-088, S-039.

### J-32 Word rise with highlight
Per word: rises with skew and clearing blur, stagger 4-7 f, starts 2-3 f before the measured onset; highlighted word 1.26x, weight 900, `accent`. Code: `WordRiseSequence`. Text stays keyword-only unless a "caption exception" is approved at Gate B (C-5). SFX: S-008, S-001.

### J-33 Typing caret and pill text
Characters appear on a stepped clock with a blinking caret (quantised time is allowed, `Math.floor` only on the typing index, never on animated positions). SFX: S-002.

### J-34 Underline draw-on and corner handles
SVG arc underline `strokeDashoffset` draw-on (31 f), corner handles pulse +-9%. SFX: S-012.

### J-35 Toggle thumb stretch
Thumb widens `40 -> 54 -> 40 px` while sliding, track colour `wa-green` only if the toggle means ON (semantic), else `accent`. SFX: S-033.
