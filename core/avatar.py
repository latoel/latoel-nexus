"""
Holographic AI head for the HUD centre — the thing that used to be a ring stack
with the assistant's name in the middle.

Design notes
------------
* **The face is real human geometry.** `core.avatar_mesh` builds the head around
  MediaPipe's canonical face model, so eyelids, nostrils, lips and cheekbones
  are measured anatomy rather than fitted curves. This renderer's whole job is
  to light it, pose it and animate it.
* **Software rendered, on purpose.** Everything is QPainter, so there is no
  OpenGL context, no shader compile, no GPU driver to disagree with us and no
  new pip dependency. It looks the same on a gaming rig, a 2013 laptop, a VM
  and a remote desktop session.
* **Lip-sync comes from the audio pipeline, not from the avatar.** `main.py`
  already computes a real RMS level off the PCM (`_pcm_level`) for both the mic
  and JARVIS's own output. The avatar just consumes that number, so there is no
  second audio path to fall out of sync. The mouth only tracks the level while
  JARVIS is *speaking* — during listening the same level drives the aura, so the
  head never lip-syncs to the user's voice.

The renderer is theme-agnostic: `paint()` takes its colours as arguments, which
is what lets the HueWheel accent picker retint the avatar for free.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF, QRadialGradient

from core.avatar_mesh import JAW_MAX, JAW_PIVOT, get_head_mesh

# Perspective camera distance in head-half-heights. High enough that the nose
# never balloons like a wide-angle lens, while keeping clean 3D depth.
_CAM_D = 7.2

# Wireframe opacity buckets, so the whole lattice draws in a handful of batched
# drawLines() calls instead of one call per line.
_BUCKETS = 4
_MIN_ALPHA = 0.05

# Resolution of the surface-shading colour ramp. Banding across a filled facet
# is far more visible than banding in line alpha, so this is fine-grained — and
# being a lookup it costs nothing per face.
_LUT_N = 192

# How far the brows travel at full lift, in head-half-heights. Derived, not
# tuned: the brow-to-eye gap is 0.198 and a real raise covers about a third of
# it, then the drawn landmarks only carry half the rig weight.
_BROW_LIFT = 0.14

# Mouth timing, as time constants in seconds rather than per-frame fractions.
# A fixed per-frame lerp silently changes speed with the frame rate: the HUD
# runs at 60 Hz here, throttles its paint to 30, and drops to 20 when idle, so
# the same constant meant three different mouths. These do not.
#
# Shutting is the fastest of the three, and it is measured rather than chosen.
# A short closure occupies a single 20 ms schedule frame, so the mouth has one
# step to reach it: at 20 ms the jaw got a third of the way and the closure
# vanished, at 12 ms it arrives, and going below that changes nothing because
# the analysis window is then the limit, not the smoothing. Halving it doubled
# the closures the mouth visibly makes across a test paragraph, 5 of 21 to 10,
# with no loss of opening on the vowels. Only the return to rest, once talking
# has actually stopped, is leisurely.
_TAU_OPEN = 0.022     # jaw dropping toward a vowel
_TAU_SHUT = 0.012     # lips closing on a consonant, mid-word
_TAU_REST = 0.055     # settling back to rest after speech ends
_TAU_SHAPE = 0.018    # viseme openness following the schedule

# Only the microphone path needs a level floor: it has one coarse RMS and no way
# to tell speech from room tone. JARVIS's own voice arrives as a per-20 ms
# schedule whose silences are already silent, so it needs no floor and must not
# have one — a floor there swallows the gaps between words.
_MIC_FLOOR = 0.14

# How far below this voice's own loud level counts as a closure: -20 dB, which
# is what a stop consonant actually drops to. Expressed as a ratio so it holds
# at any speaker volume.
_CLOSE_FRAC = 0.10


def _rate(dt: float, tau: float) -> float:
    """Per-frame lerp factor for an exponential approach with time constant
    `tau`. Frame-rate independent: the motion takes the same wall-clock time at
    20, 30 or 60 fps, and a long frame catches up instead of stalling."""
    return 1.0 - math.exp(-dt / tau)


def _c(col: QColor, a: float) -> QColor:
    """Copy of `col` at alpha `a` (0-255, clamped)."""
    q = QColor(col)
    q.setAlpha(int(max(0.0, min(255.0, a))))
    return q


def _blend(bg: QColor, col: QColor, a: float) -> QColor:
    """`col` at alpha `a` pre-mixed onto `bg`, returned fully **opaque**.

    Qt's raster engine has a fast path for opaque antialiased lines and a much
    slower blended path for everything else — measured at 1.0 ms versus 2.9 ms
    for the same 780 lines. The HUD paints a flat background behind the avatar,
    so mixing the alpha in by hand is visually equivalent and three times cheaper.
    """
    f = max(0.0, min(1.0, a / 255.0))
    return QColor(int(bg.red() + (col.red() - bg.red()) * f),
                  int(bg.green() + (col.green() - bg.green()) * f),
                  int(bg.blue() + (col.blue() - bg.blue()) * f))


class HoloAvatar:
    """Animated holographic head. One instance per HUD canvas.

    Lifecycle:
        av = HoloAvatar()
        av.step(dt, amp, speaking=..., muted=...)          # once per tick
        av.paint(painter, cx, cy, r, primary, accent, bg)  # once per frame
    """

    # Look: "dots" renders the glowing 3D point-cloud / dot-matrix hologram
    # (no solid skin fill, no wireframe clutter). Set "classic" for the old
    # shaded-facet + wireframe look.
    style = "dots"
    # Profile: "clean" (minimalist dot-matrix WAJAH) or "male" (LATOEL with
    # textured hair, sculpted ears, oval/rounded glasses, mustache & goatee).
    profile = "clean"
    shaded = True
    glasses = False

    def __init__(self) -> None:
        mesh = get_head_mesh()
        self._v0 = mesh["verts"]
        self._n0 = mesh["normals"]
        self._jaw = mesh["jaw"]
        self._brow_w = mesh["brow"]
        self._lips_w = mesh["lips"]
        self._lip_c = mesh["lip_centre"]
        self._fade = mesh["fade"]
        self._f = mesh["faces"]
        self._fgroup = mesh["face_group"]
        self._fa, self._fb, self._fc = (self._f[:, i] for i in range(3))
        self._e0 = mesh["edges"][:, 0]
        self._e1 = mesh["edges"][:, 1]
        self._lm = mesh["landmarks"]
        self._glasses_lm = mesh["glasses"]
        # The inner-lip ring runs lower-lip left→right, then upper-lip back.
        # Splitting it lets the upper arc anchor a strip of teeth, which is what
        # keeps an open mouth from reading as a hole punched in the face.
        lips_in = mesh["landmarks"]["lips_in"]
        self._lip_up = np.concatenate([lips_in[10:], lips_in[:1]])

        # Precompute unique triangle-edge midpoints so the dot-matrix hologram
        # forms a dense, even topographic cloud across the whole skull, face,
        # and neck while still moving 1-to-1 with every posed vertex.
        f = self._f
        pairs = np.concatenate([
            np.sort(f[:, [0, 1]], axis=1),
            np.sort(f[:, [1, 2]], axis=1),
            np.sort(f[:, [2, 0]], axis=1),
        ], axis=0)
        uniq = np.unique(pairs, axis=0)
        self._mid_a = uniq[:, 0].astype(np.int32)
        self._mid_b = uniq[:, 1].astype(np.int32)

        # Precompute floating crown/aura motes around the upper head.
        rng = random.Random(42)
        self._motes = [
            (
                rng.uniform(-1.05, 1.05),   # x in head-half-heights
                rng.uniform(0.55, 1.24),    # y (around crown/temples)
                rng.uniform(-0.45, 0.35),   # z
                rng.uniform(0.0, math.tau), # phase
                rng.uniform(0.6, 1.4),      # speed
                rng.uniform(1.0, 2.2),      # size px factor
            )
            for _ in range(36)
        ]

        # Crown (+1.0) down to the bottom of the neck, in head-half-heights.
        # Callers size the head to the room they have with this.
        self.SPAN = mesh["span"][0] - mesh["span"][1]

        self._lut_cache: list = []
        self._lut_key = None

        n = self._v0.shape[0]
        self._v = np.empty((n, 3), dtype=np.float32)

        self._t = 0.0
        self._sway = 0.0           # integrated sway phase — see step()
        self._yaw = 0.0
        self._pitch = 0.0
        self._mouth = 0.0          # 0..1 smoothed jaw opening
        self._glow = 0.0           # 0..1 smoothed overall energy
        self._scan = -1.6          # vertical position of the energy sweep
        self._blink = 0.0          # 0 = open, 1 = shut
        self._blink_at = 3.0

        # ── expression ──────────────────────────────────────────────────────
        # Speech is not just a moving jaw. Brows ride the loudness envelope,
        # eyes widen with the brows, and the gaze flicks between fixation
        # points — those three are what make it read as talking rather than as
        # a puppet chewing.
        self._amp_slow = 0.0
        self._expr = 0.0
        self._expr_tgt = 0.0
        self._expr_at = 0.0
        self._brow = 0.0           # smoothed brow lift, -0.4 .. 1.2
        self._emph = 0.0           # syllable emphasis, drives the head nod
        self._gaze = [0.0, 0.0]
        self._gaze_tgt = [0.0, 0.0]
        self._gaze_at = 0.0

        # ── state expression ────────────────────────────────────────────────
        # The face is the fastest status indicator in the app: you read a gaze
        # before you read a word. Saccades orbit a bias that the assistant's
        # state moves — eyes off to the side while it thinks, back on you while
        # it listens, lids low while it sleeps.
        self._gaze_bias = [0.0, 0.0]
        self._bias_tgt = [0.0, 0.0]
        self._bias_at = 0.0
        self._lids = 1.0           # 1 = wide, 0 = shut; low while asleep
        self._brow_bias = 0.0      # concentration pulls the brows down
        self._glance = None        # (dx, dy, until_t) — a deliberate look

        # ── viseme ──────────────────────────────────────────────────────────
        # Loudness alone only answers "how far open", which is why an RMS-driven
        # mouth flaps rather than speaks. These two carry the *shape*: how open
        # the jaw is for this sound, and whether the lips are spread (/i/) or
        # rounded (/u/). They come from a formant read of the audio actually
        # being played — see `_pcm_visemes` in main.py.
        self._v_open = 1.0
        self._v_wide = 0.0
        self._wide = 0.0           # smoothed lip spread, -1 round .. +1 spread
        self._v_peak = 0.18        # running estimate of this voice's loud level

    # ── animation ───────────────────────────────────────────────────────────

    def _mouth_step(self, dt: float, amp: float, live: bool,
                    v_open: float | None, v_level: float | None) -> None:
        """One increment of the jaw. Called once per viseme frame while JARVIS
        speaks, once per rendered frame otherwise."""
        if v_open is None:
            shape = 1.0
        else:
            self._v_open += (v_open - self._v_open) * _rate(dt, _TAU_SHAPE)
            shape = self._v_open

        if v_level is None:
            gated = max(0.0, (amp - _MIC_FLOOR) / (1.0 - _MIC_FLOOR))
            drive = (gated ** 0.6) * (shape ** 0.75)
        else:
            # Speech RMS spends most of its time well below full scale, so the
            # raw value alone would only ever half-open the jaw. Normalise it
            # against a running estimate of this voice's own loud level rather
            # than a constant: it then reads the same whether the user has the
            # volume low or the model happens to be speaking softly.
            self._v_peak = max(v_level, self._v_peak - dt * 0.55)
            ref = max(0.18, self._v_peak)
            # The floor is a fraction of this voice's own loud level, not a
            # fixed number, so it means the same thing at any volume and in any
            # language. A stop consonant drops 20 dB or more below the vowels
            # around it, which is this ratio — so a real closure lands at
            # exactly zero rather than at some small positive value the curve
            # would otherwise lift back up. That lift is what kept the mouth
            # from ever quite shutting between words.
            q = (v_level - _CLOSE_FRAC * ref) / (ref * (1.0 - _CLOSE_FRAC))
            drive = max(0.0, min(1.0, q)) ** 0.85 * (shape ** 0.75)

        target = min(1.0, drive) if live else 0.0
        if target > self._mouth:
            tau = _TAU_OPEN
        elif live:
            tau = _TAU_SHUT      # mid-word: a consonant, and it must shut now
        else:
            tau = _TAU_REST      # speech is over; settle, don't snap
        self._mouth += (target - self._mouth) * _rate(dt, tau)
        if self._mouth < 0.002:
            self._mouth = 0.0

    def step(self, dt: float, amp: float, speaking: bool = False,
             muted: bool = False, state: str = "",
             v_open: float | None = None, v_wide: float = 0.0,
             v_level: float | None = None,
             v_seq: list | None = None, v_hop: float = 0.02) -> None:
        """Advance the animation.

        `amp` is the 0..1 display audio level. `v_open` / `v_wide` / `v_level`
        are the viseme schedule's shape and true level for this instant; passing
        None falls back to loudness-only articulation, which is what the
        microphone path uses. `v_seq` is every schedule frame the last rendered
        frame spanned, so no closure is lost when the paint rate drops.
        """
        dt = max(0.001, min(0.10, float(dt)))
        self._t += dt
        t = self._t
        amp = max(0.0, min(1.0, float(amp)))
        live = speaking and not muted

        # Idle sway. The phase is *integrated* rather than taken as
        # sin(t * rate * speed): multiplying absolute time by a speed that
        # changes when JARVIS starts or stops talking jumps the phase by
        # t * rate * delta, which after a minute of uptime is several radians
        # and visibly teleports the head the instant a sentence ends.
        speed = (1.0 if not muted else 0.55) * (1.25 if live else 1.0)
        self._sway += dt * speed
        s = self._sway
        self._yaw = 0.26 * math.sin(s * 0.31) + 0.09 * math.sin(s * 0.73 + 1.3)
        self._pitch = (0.060 * math.sin(s * 0.23 + 0.7)
                       + 0.024 * math.sin(s * 0.61))

        # Mouth. Which level is driving it matters more than any rate here.
        #
        # `v_level` is this 20 ms frame's own RMS, taken from the very audio
        # about to be heard, so its silences are real silences. `amp` is the
        # waveform display's level, and that one is a *peak hold*: it keeps the
        # loudest value it has seen and decays gently, on purpose, so the bars
        # do not stutter between audio chunks. Driving a mouth from a peak hold
        # is why the gaps between words never closed — the hold spans exactly
        # the consonant it was supposed to reveal. So the schedule drives the
        # jaw whenever there is one, and `amp` is left to the microphone path,
        # which has nothing better.
        # Advance the mouth once per *schedule* frame rather than once per
        # rendered frame. A bilabial closure lasts around 40 ms — two frames of
        # a 50 Hz schedule — and the HUD throttles its paint to 30 fps and to 20
        # when idle. Point-sampling at 20 fps steps 50 ms at a time, so a whole
        # closure can fall between two samples and simply never be seen; that is
        # information loss no smoothing constant can recover. Sub-stepping costs
        # a few float operations per frame and makes the mouth identical at 20,
        # 30 and 60 fps.
        # An empty list is meaningful and is not the same as None: it says a
        # schedule is playing but this tick landed inside a frame already
        # spoken. The mouth's clock is the schedule's, so the right thing then
        # is to do nothing. Re-stepping the same frame — which is what a
        # truthiness test here would do — advances the jaw twice for one 20 ms
        # of audio, and at 60 fps that alone made the mouth behave differently
        # than at 20.
        if v_seq is not None:
            for lv, op, _wd in v_seq:
                self._mouth_step(v_hop, amp, live, op, lv)
        else:
            self._mouth_step(dt, amp, live, v_open, v_level)

        # Syllable emphasis. Applied unconditionally: `_emph` decays to zero on
        # its own once the mouth closes, whereas gating it on `live` deleted the
        # whole offset in a single frame and snapped the head at sentence end.
        self._emph += (self._mouth - self._emph) * _rate(
            dt, 0.055 if self._mouth > self._emph else 0.32)
        self._pitch -= self._emph * 0.028
        self._yaw += 0.018 * math.sin(t * 1.7) * self._emph

        # Loudness envelope, deliberately lazier than the mouth: brows track the
        # shape of a phrase, not individual syllables.
        env = amp if live else 0.0
        self._amp_slow += (env - self._amp_slow) * _rate(
            dt, 0.16 if env > self._amp_slow else 0.36)

        if live:
            if t >= self._expr_at:
                self._expr_tgt = random.uniform(-0.35, 1.0)
                self._expr_at = t + 1.1 + 2.0 * random.random()
        else:
            self._expr_tgt = 0.0
            self._expr_at = t + 0.8
        self._expr += (self._expr_tgt - self._expr) * 0.075

        brow_t = 0.55 * self._amp_slow + 0.60 * self._expr + self._brow_bias
        self._brow += (max(-0.4, min(1.2, brow_t)) - self._brow) * 0.20

        # ── what the state does to the face ─────────────────────────────────
        st = (state or "").upper()
        thinking = st in ("THINKING", "PROCESSING")
        asleep = st in ("SLEEPING", "STANDBY", "OFFLINE")

        if thinking:
            # People look away to think, and hold it. The direction re-rolls
            # slowly so it reads as thought rather than as scanning.
            if t >= self._bias_at:
                self._bias_tgt = [random.choice((-1.0, 1.0)) * random.uniform(0.45, 0.8),
                                  random.uniform(0.25, 0.55)]
                self._bias_at = t + 1.4 + 1.6 * random.random()
            brow_bias, lid_tgt = -0.28, 0.94
        elif asleep:
            self._bias_tgt = [0.0, -0.25]
            brow_bias, lid_tgt = -0.05, 0.22
        else:
            # LISTENING / idle / speaking: eyes come back to the user.
            self._bias_tgt = [0.0, 0.0]
            self._bias_at = 0.0
            brow_bias = 0.10 if st == "LISTENING" else 0.0
            lid_tgt = 1.0

        for i in (0, 1):
            self._gaze_bias[i] += (self._bias_tgt[i] - self._gaze_bias[i]) * 0.06
        self._lids += (lid_tgt - self._lids) * 0.08
        self._brow_bias += (brow_bias - self._brow_bias) * 0.06

        # Gaze: saccades are near-instant jumps between fixations, and they get
        # more frequent when there is something to say. While thinking they slow
        # right down — a darting eye reads as nervous, not thoughtful.
        if t >= self._gaze_at:
            reach = 0.9 if live else (0.35 if thinking else 0.55)
            self._gaze_tgt = [random.uniform(-1.0, 1.0) * reach,
                              random.uniform(-1.0, 1.0) * reach * 0.55]
            if live:
                self._gaze_at = t + 0.55 + 1.7 * random.random()
            elif thinking:
                self._gaze_at = t + 1.8 + 2.4 * random.random()
            else:
                self._gaze_at = t + 1.3 + 2.8 * random.random()

        # A deliberate glance (something appeared on screen) overrides the
        # wandering for a moment, then hands control back.
        if self._glance is not None:
            gx, gy, until = self._glance
            if t < until:
                self._gaze_tgt = [gx, gy]
            else:
                self._glance = None

        for i, b in enumerate(self._gaze_bias):
            tgt = max(-1.0, min(1.0, self._gaze_tgt[i] + b))
            self._gaze[i] += (tgt - self._gaze[i]) * 0.30

        # Lips lead the jaw slightly in real speech, so they track a touch
        # faster; they also relax to neutral the moment the voice stops.
        wide_t = v_wide if (live and v_open is not None) else 0.0
        self._wide += (max(-1.0, min(1.0, wide_t)) - self._wide) * _rate(dt, 0.030)

        self._glow += ((0.0 if muted else amp) - self._glow) * (
            0.35 if (0.0 if muted else amp) > self._glow else 0.10)

        self._scan += dt * (0.55 + 1.5 * self._glow)
        if self._scan > 1.35:
            self._scan = -1.75

        if self._blink > 0.0:
            self._blink = max(0.0, self._blink - dt * 8.5)
        elif t >= self._blink_at:
            # Concentration suppresses blinking; a sleeping face has no need of
            # it at all, since the lids are already down.
            if asleep:
                self._blink_at = t + 6.0
            else:
                self._blink = 1.0
                gap = 5.5 if thinking else 3.4
                self._blink_at = t + gap + 3.1 * random.random()

    def glance(self, dx: float, dy: float, hold: float = 1.1) -> None:
        """Look deliberately somewhere for `hold` seconds, then wander again.

        Used when something appears on screen: a face that looks at what just
        showed up tells the user it landed, without a word being spoken.
        """
        self._glance = (max(-1.0, min(1.0, float(dx))),
                        max(-1.0, min(1.0, float(dy))),
                        self._t + max(0.1, float(hold)))

    # ── posing ──────────────────────────────────────────────────────────────

    def _pose(self):
        """Jaw drop, brow lift and head rotation, applied to the real geometry."""
        v = self._v
        np.copyto(v, self._v0)

        if self._brow > 0.004 or self._brow < -0.004:
            # The brow-to-eye gap is 0.198 head-half-heights and a real raise
            # moves a third of it. The old 0.045 — halved again by the landmark
            # weights, which average 0.5 — worked out to six pixels on a 250 px
            # head, which is to say invisible.
            v[:, 1] += self._brow_w * (self._brow * _BROW_LIFT)

        if abs(self._wide) > 0.01 and self._mouth > 0.0:
            # Spread pulls the corners out and flattens the lips back; rounding
            # draws them in and pushes them forward into a purse.
            k = self._lips_w * (self._wide * self._mouth)
            v[:, 0] += k * (v[:, 0] - self._lip_c[0]) * 0.55
            v[:, 1] += k * (v[:, 1] - self._lip_c[1]) * 0.30
            v[:, 2] -= k * 0.055

        if self._mouth > 0.004:
            px, py, pz = JAW_PIVOT
            ang = self._jaw * (self._mouth * JAW_MAX)
            ca, sa = np.cos(ang), np.sin(ang)
            dy = v[:, 1] - py
            dz = v[:, 2] - pz
            v[:, 1] = py + dy * ca - dz * sa
            v[:, 2] = pz + dy * sa + dz * ca

        cy, sy = math.cos(self._yaw), math.sin(self._yaw)
        cp, sp = math.cos(self._pitch), math.sin(self._pitch)
        m = np.array([
            [cy, 0.0, sy],
            [sp * sy, cp, -sp * cy],
            [-cp * sy, sp, cp * cy],
        ], dtype=np.float32)

        return v @ m.T, self._n0 @ m.T

    # ── rendering ───────────────────────────────────────────────────────────

    def _lut(self, bg: QColor, primary: QColor):
        """Cached ramp of opaque surface brushes from `bg` to `primary`."""
        key = (bg.rgb(), primary.rgb())
        if self._lut_key != key:
            self._lut_cache = [QBrush(_blend(bg, primary, 255.0 * (i + 0.5) / _LUT_N))
                               for i in range(_LUT_N)]
            self._lut_key = key
        return self._lut_cache

    def paint(self, p: QPainter, cx: float, cy: float, r: float,
              primary: QColor, accent: QColor, bg: QColor | None = None) -> None:
        """Draw the avatar with its head centre at (cx, cy).

        `r` is the head's half-height in pixels — the caller owns the layout, so
        the HUD can fit the head to whatever room the status line leaves it.
        """
        if bg is None:
            bg = QColor(0, 0, 0)
        amp = self._glow
        verts, norms = self._pose()

        if self.style == "dots":
            # Subtle holographic halo behind the point-cloud head
            ar = r * 1.95
            grad = QRadialGradient(cx, cy, ar)
            grad.setColorAt(0.00, _c(primary, 26 + 52 * amp))
            grad.setColorAt(0.42, _c(primary, 12 + 26 * amp))
            grad.setColorAt(1.00, _c(primary, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(grad))
            p.drawEllipse(QRectF(cx - ar, cy - ar, ar * 2, ar * 2))

            w = _CAM_D - verts[:, 2]
            np.maximum(w, 0.35, out=w)
            k = (_CAM_D / w) * r
            xs = cx + verts[:, 0] * k
            ys = cy - verts[:, 1] * k

            if self.profile == "male":
                self._paint_male_hair_ears(p, cx, cy, r, primary, amp)
                self._paint_dots(p, xs, ys, norms, verts, r, primary, bg, amp)
                self._paint_facial_hair_dots(p, xs, ys, norms, verts, r, primary, accent, amp)
                self._paint_dot_features(p, xs, ys, r, primary, accent, bg, amp)
                self._paint_dot_glasses(p, xs, ys, r, primary, accent, amp)
            else:
                self._paint_dots(p, xs, ys, norms, verts, r, primary, bg, amp)
                self._paint_dot_features(p, xs, ys, r, primary, accent, bg, amp)
            self._paint_motes(p, cx, cy, r, primary, accent, amp)
            return

        # ── aura ────────────────────────────────────────────────────────────
        ar = r * 1.95
        grad = QRadialGradient(cx, cy, ar)
        grad.setColorAt(0.00, _c(primary, 34 + 66 * amp))
        grad.setColorAt(0.38, _c(primary, 20 + 40 * amp))
        grad.setColorAt(1.00, _c(primary, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(cx - ar, cy - ar, ar * 2, ar * 2))

        # ── project ─────────────────────────────────────────────────────────
        w = _CAM_D - verts[:, 2]
        np.maximum(w, 0.35, out=w)
        k = (_CAM_D / w) * r
        xs = cx + verts[:, 0] * k
        ys = cy - verts[:, 1] * k

        if self.shaded:
            self._paint_surface(p, xs, ys, norms, verts, primary, bg, amp)
        self._paint_wire(p, xs, ys, norms, verts, primary, bg, amp)
        self._paint_features(p, xs, ys, norms, r, primary, accent, bg, amp)
        if self.glasses:
            self._paint_glasses(p, xs, ys, accent, amp)

    def _paint_dots(self, p: QPainter, xs, ys, norms, verts, r: float,
                    primary: QColor, bg: QColor, amp: float) -> None:
        """Render the head as a glowing 3D dot-matrix / point-cloud hologram."""
        ma, mb = self._mid_a, self._mid_b

        # Combine real vertices + triangle-edge midpoints for a dense, even
        # topographic dot grid that deforms with every jaw/brow/head motion.
        ax = np.concatenate([xs, 0.5 * (xs[ma] + xs[mb])])
        ay = np.concatenate([ys, 0.5 * (ys[ma] + ys[mb])])
        an = np.concatenate([norms[:, 2], 0.5 * (norms[ma, 2] + norms[mb, 2])])
        vy = np.concatenate([verts[:, 1], 0.5 * (verts[ma, 1] + verts[mb, 1])])
        fd = np.concatenate([self._fade, 0.5 * (self._fade[ma] + self._fade[mb])])

        # Depth + Fresnel rim lighting + gentle vertical energy sweep
        fres = np.abs(1.0 - np.abs(an)) ** 1.45
        sweep = np.exp(-((vy - self._scan) / 0.16) ** 2)
        alpha = np.where(an < -0.05, 0.10 + 0.24 * fres, 0.34 + 0.62 * fres)
        alpha += (0.30 + 0.22 * amp) * sweep
        alpha *= fd * (0.86 + 0.32 * amp)
        # Boost slightly near the front centre so facial structure reads clearly
        front_boost = np.clip(an, 0.0, 1.0) * 0.22
        alpha = np.clip(alpha + front_boost, 0.0, 1.0)

        keep = np.flatnonzero(alpha > 0.06)
        if keep.size == 0:
            return

        ax, ay, alpha = ax[keep], ay[keep], alpha[keep]
        # 5 brightness/size buckets, drawn dimmest → brightest (natural 3D layering)
        n_b = 5
        bucket = np.clip((alpha * n_b).astype(np.int32), 0, n_b - 1)
        order = np.argsort(bucket, kind="stable")
        ax, ay, bucket = ax[order], ay[order], bucket[order]
        bounds = np.searchsorted(bucket, np.arange(n_b + 1))

        scale = max(0.75, min(1.55, r / 135.0))
        pts_all = [QPointF(float(x), float(y)) for x, y in zip(ax.tolist(), ay.tolist())]

        p.setBrush(Qt.BrushStyle.NoBrush)
        # Soft glow pass behind the two brightest dot tiers
        for b in (3, 4):
            lo, hi = int(bounds[b]), int(bounds[b + 1])
            if hi <= lo:
                continue
            halo_sz = (4.0 if b == 3 else 5.8) * scale
            halo_col = _c(primary, (36 if b == 3 else 62) + 28 * amp)
            pen = QPen(halo_col, halo_sz, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPoints(pts_all[lo:hi])

        # Core luminous dot pass (fast pre-blended opaque colour on bg)
        dot_sizes = (1.15, 1.55, 2.0, 2.45, 3.05)
        dot_alphas = (55.0, 110.0, 168.0, 222.0, 255.0)
        for b in range(n_b):
            lo, hi = int(bounds[b]), int(bounds[b + 1])
            if hi <= lo:
                continue
            if b == 4:
                # Subtle white-hot core tint for the brightest rim/front dots
                col = QColor(
                    min(255, int(primary.red() * 0.68 + 255 * 0.32)),
                    min(255, int(primary.green() * 0.78 + 255 * 0.22)),
                    min(255, int(primary.blue() * 0.85 + 255 * 0.15)),
                )
            else:
                col = _blend(bg, primary, dot_alphas[b])
            pen = QPen(col, dot_sizes[b] * scale, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPoints(pts_all[lo:hi])

    def _paint_dot_features(self, p: QPainter, xs, ys, r: float,
                            primary: QColor, accent: QColor, bg: QColor,
                            amp: float) -> None:
        """Bright glowing eyes, dotted brows, and lip-synced glowing lips."""
        face = max(0.0, math.cos(self._yaw) * math.cos(self._pitch)) ** 1.6
        if face < 0.04:
            return
        scale = max(0.75, min(1.55, r / 135.0))
        lm = self._lm
        vis = (1.0 - self._blink) * self._lids

        # Speech glow intensity shared by both the eyes and the lips
        speak_glow = max(self._mouth, amp * 0.85 if self._mouth > 0.01 else 0.0)
        glow_col = QColor(
            int(primary.red() + (accent.red() - primary.red()) * min(1.0, speak_glow * 1.2)),
            int(primary.green() + (accent.green() - primary.green()) * min(1.0, speak_glow * 1.2)),
            int(primary.blue() + (accent.blue() - primary.blue()) * min(1.0, speak_glow * 1.2)),
        )
        glow_hot = QColor(
            min(255, int(glow_col.red() * 0.55 + 255 * 0.45)),
            min(255, int(glow_col.green() * 0.60 + 255 * 0.40)),
            min(255, int(glow_col.blue() * 0.65 + 255 * 0.35)),
        )

        # ── eyes: dark almond slit with luminous lids that glow when speaking
        for key in ("eye_l", "eye_r"):
            idx = lm[key]
            ex, ey = xs[idx], ys[idx]
            mid_y = float(ey.mean())
            if vis < 0.999:
                ey = mid_y + (ey - mid_y) * max(0.08, vis)
            poly = QPolygonF([QPointF(float(a), float(b)) for a, b in zip(ex, ey)])
            pts = [QPointF(float(a), float(b)) for a, b in zip(ex, ey)]

            # Soft dark socket interior so the glowing eyes pop
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(_c(bg, 225 * face)))
            p.drawPolygon(poly)

            # Outer glowing aura along eyelid ring (intensifies while talking)
            p.setBrush(Qt.BrushStyle.NoBrush)
            if speak_glow > 0.04:
                p.setPen(QPen(_c(glow_col, (50 + 100 * speak_glow) * face),
                              (7.8 + 4.8 * speak_glow) * scale,
                              Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolygon(poly)
            p.setPen(QPen(_c(glow_col, (75 + 115 * speak_glow) * face),
                          (4.8 + 2.0 * speak_glow) * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolygon(poly)

            # Crisp bright eyelid dots
            p.setPen(QPen(_c(glow_hot if speak_glow > 0.08 else primary,
                             (200 + 55 * speak_glow) * face),
                          (2.3 + 0.8 * speak_glow) * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints(pts)

            # Corner flares that brighten dynamically while speaking
            c0 = QPointF(float(ex[0]), float(ey[0]))
            c1 = QPointF(float(ex[8]), float(ey[8]))
            p.setPen(Qt.PenStyle.NoPen)
            for corner in (c0, c1):
                gr = (6.2 + 4.2 * speak_glow) * scale
                rg = QRadialGradient(corner, gr)
                rg.setColorAt(0.0, _c(QColor(235, 252, 255), (165 + 85 * speak_glow) * face))
                rg.setColorAt(0.42, _c(glow_col, (85 + 90 * speak_glow) * face))
                rg.setColorAt(1.0, _c(glow_col, 0))
                p.setBrush(QBrush(rg))
                p.drawEllipse(corner, gr, gr)

            # Gaze iris shimmer when open (glows warmly with speech)
            if vis > 0.35:
                br = poly.boundingRect()
                gx = br.center().x() + self._gaze[0] * br.width() * 0.14
                gy = br.center().y() + self._gaze[1] * br.height() * 0.16
                cpt = QPointF(gx, gy)
                rad = min(br.height() * 0.44, br.width() * 0.14)
                p.setBrush(QBrush(_c(glow_col, (65 + 115 * speak_glow) * face * vis)))
                p.drawEllipse(cpt, rad, rad * max(0.35, vis))

        # ── brows: clean refined luminous dot arcs ──────────────────────────
        for key in ("brow_l", "brow_r"):
            idx = lm[key]
            pts = [QPointF(float(x), float(y)) for x, y in zip(xs[idx], ys[idx])]
            p.setPen(QPen(_c(primary, 48 * face), 4.6 * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints(pts)
            p.setPen(QPen(_c(primary, 190 * face), 2.3 * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints(pts)

        # ── mouth: vivid speech-driven glow that lights up when talking ─────
        lips_in_idx = lm["lips_in"]
        lips_out_idx = lm["lips_out"]
        inner = self._ring(xs, ys, lips_in_idx)
        outer = self._ring(xs, ys, lips_out_idx)
        in_pts = [QPointF(float(x), float(y)) for x, y in zip(xs[lips_in_idx], ys[lips_in_idx])]
        out_pts = [QPointF(float(x), float(y)) for x, y in zip(xs[lips_out_idx], ys[lips_out_idx])]

        speak_glow = max(self._mouth, amp * 0.85 if self._mouth > 0.01 else 0.0)
        lip_col = QColor(
            int(primary.red() + (accent.red() - primary.red()) * min(1.0, speak_glow * 1.2)),
            int(primary.green() + (accent.green() - primary.green()) * min(1.0, speak_glow * 1.2)),
            int(primary.blue() + (accent.blue() - primary.blue()) * min(1.0, speak_glow * 1.2)),
        )
        lip_hot = QColor(
            min(255, int(lip_col.red() * 0.55 + 255 * 0.45)),
            min(255, int(lip_col.green() * 0.60 + 255 * 0.40)),
            min(255, int(lip_col.blue() * 0.65 + 255 * 0.35)),
        )

        if self._mouth > 0.02:
            # Soft radiant interior glow when mouth opens during speech
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(_blend(bg, lip_col, 28 + 110 * self._mouth)))
            p.drawPolygon(inner)

        # Wide soft bloom halo behind both lip rings when speaking
        p.setBrush(Qt.BrushStyle.NoBrush)
        if speak_glow > 0.04:
            p.setPen(QPen(_c(lip_col, (55 + 110 * speak_glow) * face), (8.0 + 5.5 * speak_glow) * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolygon(outer)
        p.setPen(QPen(_c(lip_col, (75 + 130 * speak_glow) * face), (4.8 + 2.4 * speak_glow) * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolygon(inner)

        # Crisp luminous outer & inner lip contours
        p.setPen(QPen(_c(lip_col, (145 + 95 * speak_glow) * face), (1.9 + 0.8 * speak_glow) * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPoints(out_pts)

        p.setPen(QPen(_c(lip_hot if speak_glow > 0.08 else primary, (200 + 55 * speak_glow) * face),
                      (2.4 + 1.0 * speak_glow) * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPoints(in_pts)

        # Bright mouth-corner flares that intensify as the lips speak
        for ci in (lips_in_idx[0], lips_in_idx[10]):
            cpt = QPointF(float(xs[ci]), float(ys[ci]))
            gr = (5.5 + 5.0 * speak_glow) * scale
            rg = QRadialGradient(cpt, gr)
            rg.setColorAt(0.0, _c(QColor(235, 252, 255), (155 + 95 * speak_glow) * face))
            rg.setColorAt(0.42, _c(lip_col, (85 + 95 * speak_glow) * face))
            rg.setColorAt(1.0, _c(lip_col, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(rg))
            p.drawEllipse(cpt, gr, gr)

    def _paint_motes(self, p: QPainter, cx: float, cy: float, r: float,
                     primary: QColor, accent: QColor, amp: float) -> None:
        """Delicate floating holographic particles around the crown & temples."""
        t = self._t
        scale = max(0.75, min(1.55, r / 135.0))
        cy_rot, sy_rot = math.cos(self._yaw * 0.55), math.sin(self._yaw * 0.55)
        p.setPen(Qt.PenStyle.NoPen)
        for mx, my, mz, phase, spd, sz in self._motes:
            # Slight drift upward & pulse
            drift = 0.04 * math.sin(t * spd + phase)
            rx = mx * cy_rot + mz * sy_rot
            rz = -mx * sy_rot + mz * cy_rot
            w = max(0.6, _CAM_D - rz)
            k = (_CAM_D / w) * r
            px = cx + rx * k
            py = cy - (my + drift) * k
            twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * (spd * 1.4) + phase))
            a = int((75 + 95 * amp) * twinkle)
            if a < 12:
                continue
            rad = sz * scale * (0.85 + 0.25 * amp)
            col = accent if (amp > 0.35 and twinkle > 0.8) else primary
            p.setBrush(QBrush(_c(col, a)))
            p.drawEllipse(QPointF(px, py), rad, rad * 0.68)

    def _paint_male_hair_ears(self, p: QPainter, cx: float, cy: float, r: float,
                              primary: QColor, amp: float) -> None:
        """Draw textured dot-matrix hair cap and sculpted ears for the LATOEL
        male profile (projected in real 3D with the head's yaw/pitch)."""
        scale = max(0.75, min(1.55, r / 135.0))
        cy_rot, sy_rot = math.cos(self._yaw), math.sin(self._yaw)
        cp_rot, sp_rot = math.cos(self._pitch), math.sin(self._pitch)

        def _proj(pts_3d):
            rx = pts_3d[:, 0] * cy_rot + pts_3d[:, 2] * sy_rot
            rz0 = -pts_3d[:, 0] * sy_rot + pts_3d[:, 2] * cy_rot
            ry = pts_3d[:, 1] * cp_rot - rz0 * sp_rot
            rz = pts_3d[:, 1] * sp_rot + rz0 * cp_rot
            w = np.maximum(0.45, _CAM_D - rz)
            k = (_CAM_D / w) * r
            return cx + rx * k, cy - ry * k, rz

        if not hasattr(self, "_male_hair_pts"):
            rng = random.Random(108)
            hair = []
            hair_arcs = []
            # Sleek crown/top hair dome with subtle side-part volume
            for ring in range(8):
                t = ring / 7.0
                lat = math.radians(20.0 + 66.0 * t)
                ry = 0.21 + 0.84 * math.sin(lat)
                rad_x = 0.71 * math.cos(lat) + 0.12 * (1.0 - t)
                rad_z = 0.77 * math.cos(lat) + 0.09 * (1.0 - t)
                count = max(10, int(40 * math.cos(lat)))
                arc_pts = []
                for i in range(count):
                    phi = math.tau * i / count + ring * 0.16
                    # Gentle side-part lift on the right/left side of crown
                    part_lift = 0.045 * math.exp(-((math.cos(phi) - 0.35) / 0.55) ** 2) * (1.0 - 0.4 * t)
                    px = rad_x * math.cos(phi) + rng.uniform(-0.015, 0.015)
                    pz = -0.10 + rad_z * math.sin(phi) + rng.uniform(-0.015, 0.015)
                    # Leave forehead opening clear on front lower rings
                    if pz > 0.32 and ry < 0.74:
                        continue
                    py = ry + part_lift + rng.uniform(-0.012, 0.015)
                    hair.append((px, py, pz))
                    if pz > -0.15:
                        arc_pts.append((px, py, pz))
                if len(arc_pts) >= 3:
                    arc_pts.sort(key=lambda pt: pt[0])
                    hair_arcs.append(np.array(arc_pts, dtype=np.float32))
            # Neat side-burn taper along temples
            for side in (-1.0, 1.0):
                for j in range(18):
                    u = j / 17.0
                    py = 0.54 - u * 0.68
                    px = side * (0.68 - 0.06 * u + rng.uniform(-0.015, 0.015))
                    pz = -0.16 + rng.uniform(-0.20, 0.12)
                    hair.append((px, py, pz))
            self._male_hair_pts = np.array(hair, dtype=np.float32)
            self._male_hair_arcs = hair_arcs

            ears = []
            ear_arcs = []
            for side in (-1.0, 1.0):
                # Outer ear helix arc + inner antihelix dots
                outer = []
                for i in range(20):
                    ang = math.radians(-115.0 + 230.0 * (i / 19.0))
                    ex = side * (0.71 + 0.12 * math.cos(ang))
                    ey = -0.07 + 0.21 * math.sin(ang)
                    ez = -0.16 - 0.07 * math.cos(ang)
                    ears.append((ex, ey, ez))
                    outer.append((ex, ey, ez))
                ear_arcs.append(np.array(outer, dtype=np.float32))
                for i in range(11):
                    ang = math.radians(-92.0 + 184.0 * (i / 10.0))
                    ex = side * (0.69 + 0.065 * math.cos(ang))
                    ey = -0.07 + 0.125 * math.sin(ang)
                    ez = -0.14 - 0.045 * math.cos(ang)
                    ears.append((ex, ey, ez))
            self._male_ear_pts = np.array(ears, dtype=np.float32)
            self._male_ear_arcs = ear_arcs

        # Subtle hairline wireframe arcs (echoes the structured mesh look)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c(primary, 38 + 18 * amp), 0.9 * scale))
        for arc in getattr(self, "_male_hair_arcs", ()):
            ax, ay, _az = _proj(arc)
            p.drawPolyline(QPolygonF([QPointF(float(x), float(y)) for x, y in zip(ax, ay)]))

        # Draw hair dots (dimmer in back, crisp cyan along crown/sides)
        hx, hy, hz = _proj(self._male_hair_pts)
        back = [QPointF(float(x), float(y)) for x, y, z in zip(hx, hy, hz) if z <= -0.05]
        front = [QPointF(float(x), float(y)) for x, y, z in zip(hx, hy, hz) if z > -0.05]
        if back:
            p.setPen(QPen(_c(primary, 62 + 20 * amp), 1.55 * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints(back)
        if front:
            p.setPen(QPen(_c(primary, 40 + 18 * amp), 4.0 * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints(front)
            p.setPen(QPen(_c(primary, 170 + 45 * amp), 2.0 * scale,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints(front)

        # Draw sculpted ears with faint contour line
        p.setPen(QPen(_c(primary, 52 + 18 * amp), 1.0 * scale))
        for ear_arc in getattr(self, "_male_ear_arcs", ()):
            ex_a, ey_a, _ez_a = _proj(ear_arc)
            p.drawPolyline(QPolygonF([QPointF(float(x), float(y)) for x, y in zip(ex_a, ey_a)]))
        ex, ey, ez = _proj(self._male_ear_pts)
        ear_pts = [QPointF(float(x), float(y)) for x, y in zip(ex, ey)]
        p.setPen(QPen(_c(primary, 46 + 22 * amp), 4.2 * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPoints(ear_pts)
        p.setPen(QPen(_c(primary, 195 + 40 * amp), 2.05 * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPoints(ear_pts)

    def _paint_facial_hair_dots(self, p: QPainter, xs, ys, norms, verts, r: float,
                                primary: QColor, accent: QColor, amp: float) -> None:
        """Accentuate the mustache and goatee region from posed dot vertices so
        the beard silhouette moves naturally with speech and head turns."""
        face = max(0.0, math.cos(self._yaw) * math.cos(self._pitch)) ** 1.4
        if face < 0.05:
            return
        scale = max(0.75, min(1.55, r / 135.0))
        lips_out = self._lm["lips_out"]
        v_raw = self._v0
        lip_cx = float(v_raw[lips_out, 0].mean())
        lip_top = float(v_raw[lips_out, 1].max())
        lip_bot = float(v_raw[lips_out, 1].min())

        ma, mb = self._mid_a, self._mid_b
        rx = np.concatenate([v_raw[:, 0], 0.5 * (v_raw[ma, 0] + v_raw[mb, 0])])
        ry = np.concatenate([v_raw[:, 1], 0.5 * (v_raw[ma, 1] + v_raw[mb, 1])])
        rz = np.concatenate([v_raw[:, 2], 0.5 * (v_raw[ma, 2] + v_raw[mb, 2])])
        px = np.concatenate([xs, 0.5 * (xs[ma] + xs[mb])])
        py = np.concatenate([ys, 0.5 * (ys[ma] + ys[mb])])
        nz = np.concatenate([norms[:, 2], 0.5 * (norms[ma, 2] + norms[mb, 2])])

        dx = np.abs(rx - lip_cx)
        front = (rz > 0.35) & (nz > 0.05)
        # Tightly sculpted mustache arch framing upper lip
        stache = front & (dx < 0.25) & (ry > lip_top - 0.015) & (ry < lip_top + 0.12)
        # Defined goatee / chin beard connected below lower lip
        goatee = front & (dx < 0.23) & (ry < lip_bot + 0.015) & (ry > -1.03)
        keep = np.flatnonzero(stache | goatee)
        if keep.size == 0:
            return
        pts = [QPointF(float(px[i]), float(py[i])) for i in keep.tolist()]
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c(primary, 48 * face), 4.8 * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPoints(pts)
        p.setPen(QPen(_c(primary, 180 * face), 2.15 * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPoints(pts)

    def _paint_dot_glasses(self, p: QPainter, xs, ys, r: float,
                           primary: QColor, accent: QColor, amp: float) -> None:
        """Sleek smooth double-rim oval holographic glasses centered on each eye."""
        face = max(0.0, math.cos(self._yaw) * math.cos(self._pitch)) ** 1.6
        if face < 0.05:
            return
        scale = max(0.75, min(1.55, r / 135.0))
        lm = self._lm
        g = self._glasses_lm

        el_x, el_y = float(xs[lm["eye_l"]].mean()), float(ys[lm["eye_l"]].mean())
        er_x, er_y = float(xs[lm["eye_r"]].mean()), float(ys[lm["eye_r"]].mean())
        eye_dist = math.hypot(er_x - el_x, er_y - el_y)
        if eye_dist < 8.0:
            return
        tilt = math.atan2(er_y - el_y, er_x - el_x)
        ct, st = math.cos(tilt), math.sin(tilt)
        yaw_fx = max(0.55, abs(math.cos(self._yaw)))
        rx = eye_dist * 0.35 * yaw_fx
        ry = eye_dist * 0.27

        def _oval_poly(cx: float, cy: float, k: float = 1.0, n: int = 36) -> QPolygonF:
            pts = []
            for i in range(n):
                a = math.tau * i / n
                lx = rx * k * math.cos(a)
                ly = ry * k * math.sin(a)
                pts.append(QPointF(cx + lx * ct - ly * st, cy + lx * st + ly * ct))
            return QPolygonF(pts)

        lens_l = _oval_poly(el_x, el_y, 1.0)
        lens_r = _oval_poly(er_x, er_y, 1.0)
        lens_l_in = _oval_poly(el_x, el_y, 0.89)
        lens_r_in = _oval_poly(er_x, er_y, 0.89)

        # Gentle arched nose bridge between inner lens rims
        b_lx = el_x + rx * ct
        b_ly = el_y + rx * st - ry * 0.12
        b_rx = er_x - rx * ct
        b_ry = er_y - rx * st - ry * 0.12
        b_mx = 0.5 * (b_lx + b_rx)
        b_my = 0.5 * (b_ly + b_ry) - ry * 0.24
        bridge = QPolygonF([QPointF(b_lx, b_ly), QPointF(b_mx, b_my), QPointF(b_rx, b_ry)])

        tl_x, tl_y = el_x - rx * ct, el_y - rx * st - ry * 0.10
        tr_x, tr_y = er_x + rx * ct, er_y + rx * st - ry * 0.10
        tl_end = QPointF(float(xs[g["temple_l"][-1]]), float(ys[g["temple_l"][-1]]))
        tr_end = QPointF(float(xs[g["temple_r"][-1]]), float(ys[g["temple_r"][-1]]))

        speak_glow = max(self._mouth, amp * 0.85 if self._mouth > 0.01 else 0.0)
        glass_col = QColor(
            int(primary.red() + (accent.red() - primary.red()) * min(1.0, speak_glow * 1.15)),
            int(primary.green() + (accent.green() - primary.green()) * min(1.0, speak_glow * 1.15)),
            int(primary.blue() + (accent.blue() - primary.blue()) * min(1.0, speak_glow * 1.15)),
        )

        p.setBrush(Qt.BrushStyle.NoBrush)
        # Outer bloom intensifies alongside lips while speaking
        p.setPen(QPen(_c(glass_col, (52 + 95 * speak_glow) * face), (4.2 + 3.2 * speak_glow) * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolygon(lens_l)
        p.drawPolygon(lens_r)
        p.drawPolyline(bridge)
        # Crisp luminous outer oval rim
        p.setPen(QPen(_c(glass_col, (185 + 70 * speak_glow) * face), (1.75 + 0.65 * speak_glow) * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolygon(lens_l)
        p.drawPolygon(lens_r)
        p.drawPolyline(bridge)
        # Delicate inner double-rim ring matching reference wireframe glasses
        p.setPen(QPen(_c(glass_col, (95 + 55 * speak_glow) * face), 0.9 * scale,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolygon(lens_l_in)
        p.drawPolygon(lens_r_in)
        # Temple arms softly track the same glow
        p.setPen(QPen(_c(glass_col, (125 + 60 * speak_glow) * face), 1.35 * scale))
        p.drawLine(QPointF(tl_x, tl_y), tl_end)
        p.drawLine(QPointF(tr_x, tr_y), tr_end)

    def _paint_surface(self, p: QPainter, xs, ys, norms, verts,
                       primary: QColor, bg: QColor, amp: float) -> None:
        """Fill the camera-facing triangles so the head reads as a lit volume."""
        a, b, c = self._fa, self._fb, self._fc

        # Flat normals, taken from each triangle's own posed geometry — NOT the
        # averaged vertex normals. Averaging smears the nose, lips and brow
        # relief into their neighbours and renders the face as a blank egg;
        # per-facet normals are exactly what makes the anatomy visible.
        fn = np.cross(verts[b] - verts[a], verts[c] - verts[a])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)

        # Point them outwards by agreeing with the vertex normals, which were
        # oriented at build time. Flipping on the sign of n_z instead would
        # negate x and y as well and scramble the lighting into moiré.
        ref = norms[a] + norms[b] + norms[c]
        fn *= np.sign((fn * ref).sum(1))[:, None]

        nz = fn[:, 2]
        area = np.abs((xs[b] - xs[a]) * (ys[c] - ys[a])
                      - (xs[c] - xs[a]) * (ys[b] - ys[a]))
        vis = np.flatnonzero((nz > 0.015) & (area > 3.0))
        if vis.size == 0:
            return
        fn = fn[vis]
        nz = nz[vis]

        ax, ay = xs[a][vis], ys[a][vis]
        bx, by = xs[b][vis], ys[b][vis]
        cxx, cyy = xs[c][vis], ys[c][vis]

        # A rim term for the glass edge plus a key light high on the left. The
        # light leans off-axis on purpose: weight it towards the camera and
        # every front-facing facet returns the same value, which is a flat mask.
        fres = np.clip(1.0 - nz, 0.0, 2.0) ** 1.7
        lam = np.clip(fn[:, 0] * -0.55 + fn[:, 1] * 0.50 + nz * 0.52, 0.0, 1.0)
        bright = 0.26 + 0.20 * fres + 0.66 * lam ** 1.05
        bright *= (self._fade[a][vis] + self._fade[b][vis] + self._fade[c][vis]) / 3.0
        bright *= 0.88 + 0.24 * amp

        idx = np.clip((bright * _LUT_N).astype(np.int32), 0, _LUT_N - 1)

        # Far facets first: the neck passes behind the jaw and the head is not
        # convex around the chin.
        # Sort far-to-near, but group first: neck facets all draw before head
        # facets, because the two meshes interpenetrate and a pure depth sort
        # interleaves them into a torn seam.
        fz = (verts[a, 2][vis] + verts[b, 2][vis] + verts[c, 2][vis]) * (1.0 / 3.0)
        order = np.argsort(self._fgroup[vis] * 1000.0 + fz, kind="stable")
        tris = np.stack([ax, ay, bx, by, cxx, cyy], axis=1)[order].tolist()
        shade = idx[order].tolist()
        lut = self._lut(bg, primary)

        # Aliased fills: adjacent antialiased polygons leave hairline seams, and
        # the interior of a tiled surface has no silhouette worth smoothing —
        # the antialiased wireframe drawn afterwards covers the outline.
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        p.setPen(Qt.PenStyle.NoPen)
        for q, sh in zip(tris, shade):
            p.setBrush(lut[sh])
            p.drawPolygon(QPolygonF([QPointF(q[0], q[1]), QPointF(q[2], q[3]),
                                     QPointF(q[4], q[5])]))
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    def _paint_wire(self, p: QPainter, xs, ys, norms, verts,
                    primary: QColor, bg: QColor, amp: float) -> None:
        nz = norms[:, 2]
        fres = np.abs(1.0 - np.abs(nz)) ** 1.5
        if self.shaded:
            # The lit surface underneath is opaque, so back-facing edges would
            # float on top of the face — cull them and let the wire read as
            # structure lines over skin.
            front = nz > -0.05
            va = np.where(front, 0.10 + 0.42 * fres, 0.0)
            va += 0.30 * np.exp(-((verts[:, 1] - self._scan) / 0.13) ** 2) * front
        else:
            va = np.where(nz < 0.0, 0.13 + 0.26 * fres, 0.28 + 0.72 * fres)
            va += 0.42 * np.exp(-((verts[:, 1] - self._scan) / 0.13) ** 2)
        va *= self._fade * (0.80 + 0.45 * amp)

        ea = 0.5 * (va[self._e0] + va[self._e1])
        keep = np.flatnonzero(ea > _MIN_ALPHA)
        if keep.size == 0:
            return

        # Sort by opacity bucket once so each bucket is a contiguous *slice* of
        # one QLineF list; masking and rebuilding per bucket cost more than the
        # drawing itself.
        bucket = np.clip((ea[keep] * _BUCKETS).astype(np.int32), 0, _BUCKETS - 1)
        order = np.argsort(bucket, kind="stable")
        keep = keep[order]
        bounds = np.searchsorted(bucket[order], np.arange(_BUCKETS + 1))

        e0, e1 = self._e0[keep], self._e1[keep]
        quad = np.stack([xs[e0], ys[e0], xs[e1], ys[e1]], axis=1).tolist()
        lines = [QLineF(q[0], q[1], q[2], q[3]) for q in quad]

        skin = _blend(bg, primary, 132) if self.shaded else bg
        p.setBrush(Qt.BrushStyle.NoBrush)
        for b in range(_BUCKETS):
            lo, hi = int(bounds[b]), int(bounds[b + 1])
            if hi <= lo:
                continue
            seg = lines[lo:hi]
            a = 255.0 * min(1.0, (b + 0.5) / _BUCKETS)
            if self.shaded:
                # These sit on lit skin, so pre-mix against a representative
                # *skin* tone rather than the background — same fast opaque
                # path, and the lines still read as highlights over the face.
                p.setPen(QPen(_blend(skin, primary, a * 0.75), 1.0))
            else:
                p.setPen(QPen(_blend(bg, primary, a), 1.0))
            p.drawLines(seg)

    # ── face ────────────────────────────────────────────────────────────────

    def _ring(self, xs, ys, idx) -> QPolygonF:
        return QPolygonF([QPointF(float(x), float(y))
                          for x, y in zip(xs[idx], ys[idx])])

    def _paint_glasses(self, p: QPainter, xs, ys, accent: QColor,
                       amp: float) -> None:
        """Light polygon eyewear over the real landmark rings.

        The rims are drawn in the accent colour so they read as an object on
        the face rather than more skin wire, and they fade with the same
        head-turn factor as the other features — a frame seen edge-on would
        otherwise float past the silhouette.
        """
        face = max(0.0, math.cos(self._yaw) * math.cos(self._pitch)) ** 2
        if face < 0.02:
            return
        g = self._glasses_lm
        col = _c(accent, (165 + 60 * amp) * face)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(col, 1.6))
        for key in ("lens_l", "lens_r"):
            p.drawPolygon(self._ring(xs, ys, g[key]))
        p.drawPolyline(self._ring(xs, ys, g["bridge"]))
        p.setPen(QPen(col, 1.2))
        for key in ("temple_l", "temple_r"):
            p.drawPolyline(self._ring(xs, ys, g[key]))

    def _paint_features(self, p: QPainter, xs, ys, norms, r: float,
                        primary: QColor, accent: QColor, bg: QColor,
                        amp: float) -> None:
        """Eyes, brows and the mouth cavity, drawn from the real landmark rings.

        The canonical model's eyes and lips are closed skin — the geometry gives
        the *shape* of the lids and mouth but no opening, so the openings are
        painted here, exactly on the landmarks that bound them.
        """
        face = max(0.0, math.cos(self._yaw) * math.cos(self._pitch)) ** 2
        if face < 0.02:
            return

        lm = self._lm
        vis = 1.0 - self._blink

        # ── eyes ────────────────────────────────────────────────────────────
        for key in ("eye_l", "eye_r"):
            idx = lm[key]
            ex, ey = xs[idx], ys[idx]
            mid_y = float(ey.mean())
            if vis < 0.999:
                ey = mid_y + (ey - mid_y) * max(0.04, vis)
            poly = QPolygonF([QPointF(float(a), float(b)) for a, b in zip(ex, ey)])

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(_blend(bg, primary, 22)))       # socket shadow
            p.drawPolygon(poly)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_c(primary, 210 * face), 1.3))      # lid line
            p.drawPolygon(poly)

            if vis > 0.35:
                br = poly.boundingRect()
                gx = br.center().x() + self._gaze[0] * br.width() * 0.16
                gy = br.center().y() + self._gaze[1] * br.height() * 0.20
                cpt = QPointF(gx, gy)
                rad = min(br.height() * 0.62, br.width() * 0.20)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(_c(accent, (70 + 60 * amp) * face * vis)))
                p.drawEllipse(cpt, rad, rad * vis)            # iris
                p.setBrush(QBrush(_c(accent, 245 * face * vis)))
                p.drawEllipse(cpt, rad * 0.42, rad * 0.42 * vis)   # pupil

        # ── brows ───────────────────────────────────────────────────────────
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c(primary, 150 * face), 1.7))
        for key in ("brow_l", "brow_r"):
            idx = lm[key]
            p.drawPolyline(self._ring(xs, ys, idx))

        # ── mouth ───────────────────────────────────────────────────────────
        inner = self._ring(xs, ys, lm["lips_in"])
        open_h = inner.boundingRect().height()

        p.setPen(Qt.PenStyle.NoPen)
        if self._mouth > 0.02:
            # The cavity is dark but never pure black — a black oval on a glowing
            # head reads as a hole, not a mouth. Tinting it with the theme keeps
            # it part of the hologram.
            p.setBrush(QBrush(_blend(bg, primary, 16 + 26 * self._mouth)))
            p.drawPolygon(inner)

            # Upper teeth: a bright strip hanging from the upper lip. It is the
            # single cheapest thing that makes an open mouth look like speech.
            ux, uy = xs[self._lip_up], ys[self._lip_up]
            th = open_h * 0.30
            pts = [QPointF(float(x), float(y)) for x, y in zip(ux, uy)]
            pts += [QPointF(float(x), float(y) + th)
                    for x, y in zip(ux[::-1], uy[::-1])]
            p.setBrush(QBrush(_blend(bg, primary, 150 + 60 * self._mouth)))
            p.drawPolygon(QPolygonF(pts))

            # A warm pool at the back of the throat, strongest when wide open.
            p.setBrush(QBrush(_c(accent, 40 * self._mouth * face)))
            p.drawPolygon(inner)

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c(primary, (150 + 70 * self._mouth) * face), 1.3))
        p.drawPolygon(inner)                       # lip edge
        p.setPen(QPen(_c(primary, 110 * face), 1.1))
        p.drawPolygon(self._ring(xs, ys, lm["lips_out"]))
