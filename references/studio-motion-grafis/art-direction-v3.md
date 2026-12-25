# Art Direction v3 - Continuous Camera, Morph Boundaries & Anti-Rush Motion

**Status: ACTIVE BY DEFAULT** (for all Remotion videos in `/faceless-explainer`; set `Motion: v2` in `plan/brief.md` only if the user explicitly wants static/per-beat camera mode).
Load this file at the **storyboard**, **build**, and **qa** stages together with `style-bible.md` and `art-direction-v2.md`.
All widget and motion colours inherit automatically from the user's active `theme.ts` (`state/brand-theme.json`) + Art Direction v2 semantic colours.

## 0. Precedence and scope

- **This file wins over:** per-beat camera mode (`catalogs/camera.md` rules "one move per beat" / "no same move in consecutive beats" / "<= 3 static beats in a row") and the 30% morph cap (replaced by "no single transition type > 25%").
- **Unchanged ([HARD] and everything else):** VO final, honesty, smoothness (13 rules) + finish-first (tuntas), safe zones, typography scale, AD v2 colour/character/UI rules, the 147-recipe SFX system (`catalogs/sfx.md`, `render-stem.mjs`), all other variation counters, quota groups A and B (ledger T-1), and Don'ts.
- **Faceless:** nothing here introduces a presenter, host, studio layer, or behind-head cutout.

## 1. One continuous camera track (replaces per-beat camera mode)

- Everything (background, objects, text, widgets) sits inside one **single rig wrapper** (`<JmWorldCamera>` from `references/juicy-primitives.md` section 3), driven by one continuous camera track across the whole video.
- Define the track in `timeline.ts`:
  - `baseKeyframes`: `{frame, scale, x, y}` (scale interpolated in log space)
  - `moves[]`: `{at, dur, x, y, zoom, rot}` (additive, overlapping 55–80% so one move hands velocity smoothly to the next)
  - optional `punches[]` (sparingly, obeying quota group A if used as impact kick)
- Continuous subtle drift during holds: **0.25–0.5 %/s** of scale or equivalent px. Breath amplitude `breathAmpPx <= 2 px` and `lean <= +-0.65 deg`, deterministic sinusoids only.
- **Hard limits (not relaxed):**
  - `scale <= 1.25`, background/object overscan `1.12`
  - parallax ratios `far 0.3 / mid 1.0 / near 1.6` fixed during a beat
  - slow `<= 40 px/s` or `3 %/s`; medium `<= 250 px/s`; only whip is faster and requires directional blur
  - **while main text is being read: `<= 12 px/s` or `0.8 %/s`**
  - zero velocity or continuous velocity hand-off at start/end of every move
  - handheld = smooth sine, never random jitter
- `K-NN` entries from `catalogs/camera.md` serve as the **vocabulary of moves** on the track (push-in `K-02`, pull-out `K-03`, pan `K-04`, tilt `K-05`, drift `K-06`, dolly `K-08`, orbit `K-09`, etc.). Per-beat accents keep their quotas (`K-10` rack focus, `K-11` roll, `K-12` dolly zoom, `K-15` whip, `K-16` impact kick in group A, `K-17` reframe punch).
- Hook beat: static or gentle push-in so the opening phrase reads clearly within 0.7 s.
- Storyboard audit: no stretch longer than ~2.3 s without drift; medium/fast moves <= 40% of video; no opposing moves overlapping; reading-hold speed checked at every Hold.
- Camera SFX: soft whoosh for dolly/orbit/crane/whip; none for slow push/pull/pan.

## 2. Boundaries between beats: carry / morph / iris (zero 1-frame swaps)

- A major object continuing across a beat boundary is **carried**, not swapped: same component/identity, `opacity: 1` throughout the journey, animating shape/size/position (`X-01` / `J-20`). Never `cond ? <A/> : <B/>` for a hero object, and never cross-fade two mismatched boxes.
- **Peek with content already grown:** incoming cards render with real content already visible (~15% opacity peek) and land cleanly on the next beat's target geometry.
- Allowed boundary families (`catalogs/juicy.md`): carry (`J-20`), radial iris (`X-13` / `J-21`), SVG path morph (`J-22`), container morph (`J-23`), plus any `X-NN` transition that hands velocity forward. Hard cuts only when intentional and tagged in the storyboard.
- **Exits alternate.** Never use the same exit mechanism twice in a row (liquid wipe, lifted card, tilted drop, shrink, zoom-out, card whip, exit-velocity dissolve, bloom, iris, crest-riding pan, wave collapse, aperture).
- Counters: transition types >= 8 per 30 s (>= 5 per 15 s), **none consecutive, no single type > 25%**, length <= 40% of beat. Morph-family boundaries (`X-01`, `X-02`, `J-20..J-23`) may exceed 30% combined while each individual type stays <= 25%.
- The closing frame settles cleanly together with the narration (e.g., CTA payoff widget `J-08` or a distinct closing lockup matching the topic).

## 3. Timing: anti-rush on top of tuntas

- Keep strict beat anatomy: **Masuk <= 50%**, **Hold >= 20% and >= 0.4 s**, **Keluar <= 30%**; <= 3 main animations per beat; nothing starts before the previous main animation finishes.
- **MOVE (lift, wipe, morph, pan, iris, portal) = 32–41 frames @ 60 fps (`530–690 ms`, authored with `ms()`):** ~70% of travel happens in the centre of `JM_EASINGS.move` with 12–16 frame (`200–270 ms`) entry/settle cushions. Never exceed `dur.hero` (`690 ms`).
- **Readable cards:** card/widget text stays visible **>= 0.25 s per word + 0.5 s** (65–95 f for 3–5 words). Cards hold **2–5 words**. If narration is rapid, cut words — never rush the animation.
- **Word reveal (`JmWordRise`):** stagger 4–7 f, each word starts 2–3 f before its measured onset from `timeline.ts`.
- Keep easing families clean per element: widgets/camera/morphs use `JM_EASINGS`; standard elements use `fm.ease`.

## 4. Micro-kit on top of living motion

- Every main object group layers **>= 2 micro-animations** alongside its `H-NN` living motion: cursor arc + press + ripple (`J-30`), sparkle cluster (`J-31`), word rise with highlight (`J-32`), typing caret / pill text (`J-33`), Ken Burns on an image, glass sheen sweep, count-up number, SVG underline draw-on (`J-34`), toggle thumb stretch (`J-35`), wave control-point morph, tracer orb.
- Ambient loops stay within `<= 3%` scale, `<= 10 px`, `<= 4 deg`, loop length a multiple of `1 s`. Action events (press dip, toggle stretch, hit squash) have clean envelopes.
- All micro-animations are pure functions of **fractional frame** (never `Math.floor(frame)`) so subframe shutter blur stays crisp. Randomness only via `random(seed)`.

## 5. Shutter blur (smoothness rule 4)

- `JmShutterBlur` (`references/juicy-primitives.md` section 2): subframe accumulation with `Freeze`, **8 samples for final render**, 180 deg shutter, **1 sample in draft** (`DRAFT`).
- Wrap ONLY solid cards and sharp typography. Keep **backgrounds, images/videos, and wide soft gradients outside** accumulation (use `computeVelocityBlur` directional SVG Gaussian on those when moving `> 12 px/frame`).
- Do not stack `JmShutterBlur` with `@remotion/motion-blur` on the same element.

## 6. Script-adaptive widgets in the user's Brand Theme

- Catalog: `catalogs/juicy.md` (`J-01..J-11`). Implementation: `references/juicy-primitives.md` (copy needed components into `src/faceless-explainer/<slug>/primitives.tsx`).
- Every widget is **Layer 3 UI** (AD v2): `JM_COLORS.surface` (`cardSlate`), `JM_COLORS.border` (`brandAccent`), `JM_COLORS.white` (`#FFFFFF`), **data-filled with real narration strings** (no lorem ipsum or placeholders), squircle radius `28–64 px`.
- **100% Theme-Adaptive:** Every gradient, border, glow, and shadow in `JM_COLORS` derives from the user's `theme.ts` (`fm.color.*`, `fm.v2.*`, `fm.rgb.*`). Semantic colours (`alertRed`, `waGreen`, `warnAmber`) are used ONLY where colour conveys meaning.
- **Script-adaptive:** choose widgets strictly from the narration's meaning; pick matching icons from `JmVectorIcon` (`J-11`) or draw a matching solid vector.
- Counters still bind widgets: UI + code beats `<= 25%`; card/panel `<= 1 of 4 beats`; no consecutive same object family; main visual `60–70%` of central safe zone; text keyword-only by default.

## 7. Storyboard additions (Gate B)

Each beat row in `plan/storyboard.md` also lists:
- **Camera track segment** (move/keyframe + reading-hold speed check)
- **Carry-in / Carry-out** (which object crosses the boundary and how, or `"hard cut: reason"`)
- **Micro layers** (`>= 2`, named)
- **Card word budget** (word count + hold seconds vs `0.25 s/word + 0.5 s`)
- **Widget ID** (`J-NN`) if used
