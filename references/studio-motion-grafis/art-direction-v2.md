# Art Direction v2 - 3-Layer Selective Color & Literal Rich UI

**Status: ACTIVE BY DEFAULT.** Load this file at the **storyboard**, **build**, and **qa** stages together with `style-bible.md` and `art-direction-v3.md`.

## 0. Precedence and scope

- **This file governs visual rendering** for colour layers, characters, props, and UI: where any older catalog entry (`catalogs/objects.md`, `catalogs/components.md`) mentions "siluet", "wireframe", outline-only, thin-stroke, or empty dashed boxes, render it as **v2 solid-fill and data-filled** instead (keep its motion, timing, and meaning).
- **Brand Theme integration:** Layer 1 (`bg`, `bgDeep`, `surface`, `windowLight`) and Layer 3 (`cardSlate`, `brandAccent`, `accent`, `cobalt`) automatically adapt to the user's chosen 2-color Dark Studio theme in `state/brand-theme.json` -> `theme.ts`. Layer 2 human skin & natural real-world prop colours stay fixed so every scene reads naturally regardless of brand colour.
- **Unchanged ([HARD]):** VO is final, honesty, smoothness + finish-first (tuntas), safe zones, typography scale, transitions/camera/motion catalogs, SFX/audio, variation counters, quota ledger T-1, and timing/shake/glitch Don'ts. Layer 3 UI is one of several visual languages (`<= 25%` of beats), never the only one.

## 1. Core rule

Never make every element in a scene dark, transparent, or a single-colour thin-stroke wireframe. Every scene is split into **three colour layers**. The viewer must identify who/what/where within **0.5 s**.

## 2. Token table (`fm.color` + `fm.v2` in `templates/theme.template.ts.txt`)

| Token | Source | Layer | Use |
|---|---|---|---|
| `fm.color.bg` / `bgDeep` / `surface` | User's Dark Base (auto-generated) | 1 | Main background, environment gradients, vignette |
| `fm.v2.warmLamp` | `#F59E0B` (fixed) | 1 | Warm ambient light (pendant lamp, desk glow), also warning/queue amber |
| `fm.v2.windowLight` | Derived from user's `brandAccent` at ~25% opacity | 1 | Window / ambient atmosphere wash |
| `fm.v2.skinWhite` | `#FFFFFF` (fixed) | 2 | Human body, face, hands (solid) |
| `fm.v2.skinCool` | `#F0F6FF` (fixed) | 2 | Alternative human fill; mix with `skinWhite` for subtle depth |
| `fm.v2.brandAccent` | User's Bright Accent (auto-generated) | 2 + 3 | Staff/creator uniform (cap, apron, shirt); UI border & glow |
| `fm.v2.hairYellow` | `#FACC15` (fixed) | 2 | Character clothes / hair variation |
| `fm.v2.coral` | `#F87171` (fixed) | 2 | Character clothes / hair variation |
| `fm.v2.brown` | `#A16207` (fixed) | 2 | Hair, wooden desk, cardboard, coffee (with cream tones) |
| `fm.v2.waGreen` | `#25D366` (fixed) | 2 | Chat app icon / chat bubble / positive status badge |
| `fm.v2.alertRed` | `#EF4444` (fixed) | 2 | Complaint, stuck queue, error, reject |
| `fm.v2.amber` | `#F59E0B` (fixed) | 2 | Warning, waiting, pending |
| `fm.v2.cardSlate` | User's Elevated Dark Card (auto-generated) | 3 | UI card / phone-screen / dashboard surface |
| `fm.v2.uiText` | `#FFFFFF` (fixed) | 3 | Crisp data text inside UI |

Gradients: solid fills may use +-5% lightness for form; never multi-hue rainbows. Skin stays near-white (`#FFFFFF`/`#F0F6FF`); shading uses slightly cooler white, never muddy grey.

## 3. Layer 1 - Background & environment (brand dark + warm ambient accents)

- Base uses the user's dark brand tokens (`fm.color.bg`, `fm.grad.bg`, `fm.color.bgDeep` vignette). Environment architecture (room, shop, desk, shelf, window) uses subtle shades of `bg` / `surface`.
- **Mandatory ambient light** in every scene: at least one of warm pendant lamp (`#F59E0B`), brand-tinted window light (`fm.v2.windowLight`), or floating light particles. No flat dead-black empty canvas.
- Environment stays dimmer and lower-contrast than Layer 2 so characters and props pop instantly. Warm light counts as the frame's required glow source.

## 4. Layer 2 - Human characters & real-world objects (high-contrast solid fill, true colours)

- **Humans are the focal point and are NEVER dark/transparent silhouettes.** Body, face, hands: solid `#FFFFFF` or `#F0F6FF`.
- **Primary character / staff / creator:** cap, apron, lanyard, or shirt accent in `fm.v2.brandAccent`.
- **Other characters / customers:** clothes and hair varied across `#FACC15`, `#F87171`, `#A16207`, and cream/white mixes. Vary across characters within one scene.
- **Real-world props keep their iconic colour** so context reads in 0.5 s:
  - Chat notifications / bubbles: `#25D366` or solid white bubble with green badge.
  - Coffee, cardboard, wooden desk, books: brown + cream, solid.
  - Problem, error, stuck queue, red flag: `#EF4444` or `#F59E0B`.
- Characters are clean solid-fill vector shapes (flat geometric limbs, minimal expressive face). Thin strokes are only allowed as secondary interior detail on top of a solid fill.
- Contrast check: if a Layer 2 prop risks blending into Layer 1, add a subtle rim light or lighter backing — never darken the prop.

## 5. Layer 3 - UI, apps & AI systems (brand tech surface + realistic data)

- Phone screen, form, dashboard, chart, AI interface: surface `fm.v2.cardSlate`, border/glow `fm.v2.brandAccent`, crisp text `#FFFFFF`.
- **No empty wireframe boxes.** Every UI component on screen must look like a real working app filled with concrete simulated data matching the narration's topic (real names, realistic Rupiah/metric figures, active buttons, live status pills like `"Proses"`, `"Selesai"`, `"Menunggu"`). Never lorem ipsum or `"Text here"`.
- Data text must match the narration language and topic. Readable text >= 32 px inside safe zones; drop overly tiny secondary columns rather than shrinking below 32 px.
- Prefer active UI (a card sliding between columns, a badge switching status, a counter ticking up) over static mockups.

## 6. Composition & scale: concrete scene over abstract icon

- **Literal scene first.** Show the actual situation, not a vague symbol of it.
  - Narration about someone overwhelmed by repeated client messages: do NOT show a lone "?" or generic clock. Show a solid-fill character surrounded by popping green/white chat bubbles piling up one by one.
  - Narration about a workflow moving from step A to step B: show a concrete order/task card physically sliding across a status board or real objects transforming — NOT an abstract dashed arrow alone.
- Abstract motion is still allowed when purposeful (mood, transition, data metaphor), but never replaces a literal scene for a key narration beat.
- **Scale:** the main visual (character, object diorama, or app UI) is large and fills **60–70% of the central canvas (1080x1920)** — roughly 650–760 px wide and 780–1150 px tall inside safe content (`x 72..950`, `y 220..1536`). Supporting items are smaller and dimmer. One focus per frame.
- **Pattern interrupt & closing:** include a full `fm.grad.accent` flash scene with dark `fm.color.bg` text at the climax moment (style-bible section 8), and finish with a distinct, intentional closing frame matching the creator's CTA/topic (not a plain centred caption).

## 7. How to apply per stage

| Stage | Required |
|---|---|
| **storyboard** | Every beat row lists: **Layer 1** (environment + ambient light), **Layer 2** (characters/props + colours), **Layer 3** (UI + concrete data strings shown), **scale** (% of central canvas). Flag any beat containing only abstract icons. |
| **build** | Pull all colours exclusively from `theme.ts` (`fm.color.*`, `fm.v2.*`, `fm.grad.*`, `fm.glow.*`); render characters as solid-fill SVG/React shapes; fill all UI with real narration-matched strings. |
| **qa** | Verify on stills (`references/qa-checklist.md`): 3 layers visible, zero dark silhouettes, zero empty UI boxes, props in true colours, 60–70% hero scale, ambient light present. |

## 8. Quick self-check (before Gate B and QA)

1. Is there a solid-fill white human character or concrete literal prop as the focal point (not just icons)?
2. Does the background have warm or brand-tinted ambient light (never flat black)?
3. Is every UI element filled with real, narration-relevant data (names, numbers, status badges)?
4. Are natural props (chat bubbles, errors, wood/coffee, alerts) in their iconic colours?
5. Does the main visual occupy 60–70% of the central safe zone?
6. Do all brand hexes come from `theme.ts` (generated from `state/brand-theme.json`)?
