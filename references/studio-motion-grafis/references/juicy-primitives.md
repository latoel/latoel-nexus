# Juicy primitives (Motion v3) - Remotion motion kit synced to active Brand Theme

Production-ready Remotion 4 (`1080×1920`, `60 fps` default; halve frame counts for `30 fps`) motion graphics kit designed for:
- **True Script-Adaptive Visual Storytelling** (theme-adaptive Dark Studio + AD v2 visual DNA, modular content-driven metaphors—NEVER blind scene cloning),
- **Single-Camera Continuous Flow (`<JmWorldCamera>`)** spanning the WHOLE video (background, objects, text and widgets share one rig),
- **True Container Morphing & Zero Ternary Hard Cuts** (unified carried shapes, radial aperture reveals, SVG curve-to-capsule morphs),
- **Generous Optical-Flow Curves & Anti-Rush Readability** (`32–46f` MOVE S-curves with ~70% crisp travel in the center and silky 12–16f tails, `≥ 0.25s/word + 0.5s` visible holds),
- **Dense Autonomous Micro-Animations** on every interactive card, icon, cursor, text block, aurora header, wave crest, and toggle switch.

> **Usage note (`faceless-explainer` Motion v3).** Copy only the component blocks you need into `src/faceless-explainer/<slug>/primitives.tsx` alongside `theme.ts` and `juicy-theme.ts`. Every colour, gradient, border, and glow automatically inherits from `JM_COLORS` (synced to the user's `state/brand-theme.json`). Shutter blur samples capped at **8**, MOVE capped at **41 f** (`690 ms`). Author new timings in ms with `ms()`.

---

## 1. Sacred Visual Tokens, Optical Curves, Velocity Blur & Morph Helpers (`theme.ts`)

```tsx
import {Easing, interpolate} from 'remotion';

export type JmEase = (t: number) => number;

import {JM_COLORS, JM_EASINGS, JM_FONTS} from './juicy-theme'; // tokens live in templates/juicy-theme.template.ts.txt

export const CLAMP = {
  extrapolateLeft: 'clamp' as const,
  extrapolateRight: 'clamp' as const,
};



export const aeEase = (outInfluence: number, inInfluence: number): JmEase =>
  Easing.bezier(
    Math.max(0, Math.min(1, outInfluence / 100)),
    0,
    1 - Math.max(0, Math.min(1, inInfluence / 100)),
    1,
  );

export const easeInOutJuicyBounce = (
  localFrame: number,
  durationFrames: number,
  overshoot = 1.048,
): number => {
  if (localFrame <= 0) return 0;
  if (localFrame >= durationFrames) return 1;
  const peakFrame = durationFrames * 0.62;
  if (localFrame <= peakFrame) {
    return interpolate(localFrame, [0, peakFrame], [0, overshoot], {
      ...CLAMP,
      easing: JM_EASINGS.juicyBounceIn,
    });
  }
  return interpolate(localFrame, [peakFrame, durationFrames], [overshoot, 1.0], {
    ...CLAMP,
    easing: JM_EASINGS.juicySettle,
  });
};

export const getSmoothExit = (
  frame: number,
  exitStartFrame?: number,
  exitDurationFrames = 20,
  handOff = false,
): number => {
  if (exitStartFrame === undefined || frame <= exitStartFrame) return 0;
  return interpolate(
    frame,
    [exitStartFrame, exitStartFrame + exitDurationFrames],
    [0, 1],
    {
      ...CLAMP,
      easing: handOff ? JM_EASINGS.exit : JM_EASINGS.moveSoft,
    },
  );
};

export const getAmbientFloat = (
  frame: number,
  seed = 0,
  ampY = 4.0,
  ampDeg = 0.45,
) => ({
  y: Math.sin((frame + seed * 17) * 0.048) * ampY,
  x: Math.cos((frame + seed * 13) * 0.033) * (ampY * 0.45),
  rotate: Math.cos((frame + seed * 11) * 0.038) * ampDeg,
});

export const computeVelocityBlur = ({
  vx = 0,
  vy = 0,
  vScalePx = 0,
  deadZonePx = 6,
  shutterFactor = 0.40,
  maxBlurPx = 42,
  realShutterActive = false,
}: {
  vx?: number;
  vy?: number;
  vScalePx?: number;
  deadZonePx?: number;
  shutterFactor?: number;
  maxBlurPx?: number;
  realShutterActive?: boolean;
}) => {
  if (realShutterActive) return {bx: 0, by: 0, active: false};
  const dz = (v: number) => Math.max(0, Math.abs(v) - deadZonePx);
  const bx = Math.min(maxBlurPx, (dz(vx) + dz(vScalePx)) * shutterFactor);
  const by = Math.min(maxBlurPx, (dz(vy) + dz(vScalePx)) * shutterFactor);
  return {bx, by, active: bx > 0.35 || by > 0.35};
};

/**
 * Offset-Property Juicy Motion:
 * - Opacity finishes by 30%
 * - Focus-pull blur clears by 65%
 * - Translation completes at 100%
 * - Scale & rotation cushion +3f later through juicy settle
 */
export const getJuicyBounceMotion = ({
  frame,
  startFrame,
  durationFrames = 26,
  exitStartFrame,
  exitDurationFrames = 20,
  handOffExit = false,
  fromScale = 0.80,
  fromRotateDeg = -3.8,
  toRotateDeg = 0,
  fromY = 28,
  fromX = 0,
  maxBlurPx = 8,
  floatSeed = 0,
  overshoot = 1.048,
}: {
  frame: number;
  startFrame: number;
  durationFrames?: number;
  exitStartFrame?: number;
  exitDurationFrames?: number;
  handOffExit?: boolean;
  fromScale?: number;
  fromRotateDeg?: number;
  toRotateDeg?: number;
  fromY?: number;
  fromX?: number;
  maxBlurPx?: number;
  floatSeed?: number;
  overshoot?: number;
}) => {
  const local = frame - startFrame;
  const posProg = interpolate(local, [0, durationFrames], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.enterSnap,
  });
  const scaleBounce = easeInOutJuicyBounce(local, durationFrames + 4, overshoot);
  const exit = getSmoothExit(frame, exitStartFrame, exitDurationFrames, handOffExit);
  const floatWeight =
    interpolate(local, [durationFrames * 0.45, durationFrames], [0, 1], CLAMP) *
    (1 - exit);
  const float = getAmbientFloat(frame, floatSeed);

  const scale = (fromScale + (1 - fromScale) * scaleBounce) * (1 - 0.08 * exit);
  const rotate =
    fromRotateDeg +
    (toRotateDeg - fromRotateDeg) * scaleBounce +
    float.rotate * floatWeight;
  const tx = fromX * (1 - posProg) + float.x * floatWeight;
  const ty = fromY * (1 - posProg) + float.y * floatWeight + (handOffExit ? -18 : 16) * exit;

  const blur =
    maxBlurPx *
      interpolate(local, [0, durationFrames * 0.65], [1, 0], {
        ...CLAMP,
        easing: JM_EASINGS.enterSnap,
      }) +
    6 * exit;
  const opacity =
    interpolate(local, [0, Math.max(5, durationFrames * 0.30)], [0, 1], CLAMP) *
    (1 - exit);

  return {
    opacity,
    transform: `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg) rotate(${rotate.toFixed(2)}deg) scale(${scale.toFixed(4)})`,
    filter: blur > 0.3 ? `blur(${blur.toFixed(2)}px)` : undefined,
  };
};
```

---

## 2. Film-Shutter Sub-Frame Motion Blur (`ShutterBlur.tsx`)

Wrap vector/UI motion overlays inside `<JmShutterBlur>` while keeping the background layers (and optionally raw `OffthreadVideo` if needed for speed) OUTSIDE so gradients never 8-bit band and UI cards smear organically along their true velocity arc.

```tsx
import React, {createContext, useContext} from 'react';
import {AbsoluteFill, Freeze, useCurrentFrame} from 'remotion';

const JmAccumContext = createContext(false);
export const useJmAccum = () => useContext(JmAccumContext);

export interface ShutterBoostTier {
  samples: number;
  windows: Array<[number, number]>;
}

export const JmShutterBlur: React.FC<{
  samples?: number;
  boost?: ShutterBoostTier[];
  enableBoost?: boolean;
  shutter?: number;
  children: React.ReactNode;
}> = ({samples = 1, boost = [], enableBoost = false, shutter = 180, children}) => {
  const frame = useCurrentFrame();

  let n = samples;
  if (samples > 1 || enableBoost) {
    for (const tier of boost) {
      if (tier.windows.some(([a, b]) => frame >= a && frame <= b)) {
        n = Math.max(n, tier.samples);
      }
    }
  }

  if (n <= 1) {
    return (
      <JmAccumContext.Provider value={false}>{children}</JmAccumContext.Provider>
    );
  }

  const shutterFrac = shutter / 360;

  return (
    <AbsoluteFill style={{isolation: 'isolate'}}>
      {Array.from({length: n}).map((_, i) => {
        const subOffset = shutterFrac * ((i + 0.5) / n - 0.5);
        return (
          <AbsoluteFill
            key={i}
            style={{
              mixBlendMode: 'plus-lighter',
              filter: `opacity(${(1 / n).toFixed(4)})`,
            }}
          >
            <Freeze frame={frame + subOffset}>
              <JmAccumContext.Provider value={true}>
                {children}
              </JmAccumContext.Provider>
            </Freeze>
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};
```

---

## 3. Unified Single-Camera Rig (`camera.ts` + `<JmWorldCamera>`)

CRITICAL: Use `evaluateJmCameraRig()` for the parallax layers (far 0.3 / mid 1 / near 1.6, fixed per beat) **and** `<JmWorldCamera>` for the rig wrapper, so the entire video breathes and travels inside ONE continuous operated camera (the camera track in `timeline.ts`, `art-direction-v3.md` section 1).

```tsx
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';

export interface JmCameraKeyframe {
  frame: number;
  scale: number;
  x: number;
  y: number;
  easing?: JmEase;
}

export interface JmCameraMove {
  at: number;
  dur: number;
  x?: number;
  y?: number;
  zoom?: number;
  rot?: number;
  ease?: JmEase;
}

export interface JmCameraPunch {
  at: number;
  zoomBoost?: number; // e.g., 0.045
  inFrames?: number;  // e.g., 4
  outFrames?: number; // e.g., 22
}

export interface JmCameraOptions {
  moves?: JmCameraMove[];
  punches?: JmCameraPunch[];
  breathAmpPx?: number;
  leanFactor?: number;
  clampOverscan?: boolean;
}

const sampleBaseCamera = (
  frame: number,
  keyframes: JmCameraKeyframe[],
  moves: JmCameraMove[] = [],
  punches: JmCameraPunch[] = [],
) => {
  let base: {scale: number; x: number; y: number} = keyframes[0] ?? {
    scale: 1.04,
    x: 0,
    y: 0,
  };
  if (frame <= (keyframes[0]?.frame ?? 0)) {
    base = keyframes[0] ?? base;
  } else if (frame >= (keyframes[keyframes.length - 1]?.frame ?? 0)) {
    base = keyframes[keyframes.length - 1] ?? base;
  } else {
    for (let i = 0; i < keyframes.length - 1; i++) {
      const a = keyframes[i];
      const b = keyframes[i + 1];
      if (frame >= a.frame && frame <= b.frame) {
        const t = interpolate(frame, [a.frame, b.frame], [0, 1], {
          ...CLAMP,
          easing: b.easing ?? JM_EASINGS.moveSoft,
        });
        base = {
          scale: Math.exp(
            Math.log(a.scale) + (Math.log(b.scale) - Math.log(a.scale)) * t,
          ),
          x: a.x + (b.x - a.x) * t,
          y: a.y + (b.y - a.y) * t,
        };
        break;
      }
    }
  }

  let addX = 0;
  let addY = 0;
  let addRot = 0;
  let logZoom = 0;
  for (const m of moves) {
    if (frame <= m.at) continue;
    const u = Math.max(0, Math.min(1, (frame - m.at) / Math.max(1, m.dur)));
    const e = (m.ease ?? JM_EASINGS.move)(u);
    addX += (m.x ?? 0) * e;
    addY += (m.y ?? 0) * e;
    addRot += (m.rot ?? 0) * e;
    logZoom += Math.log(m.zoom ?? 1) * e;
  }

  for (const p of punches) {
    if (frame <= p.at) continue;
    const inF = p.inFrames ?? 5;
    const outF = p.outFrames ?? 22;
    const boost = p.zoomBoost ?? 0.04;
    if (frame <= p.at + inF) {
      const t = JM_EASINGS.enterSnap((frame - p.at) / inF);
      logZoom += Math.log(1 + boost * t);
    } else if (frame <= p.at + inF + outF) {
      const t = JM_EASINGS.moveSoft((frame - p.at - inF) / outF);
      logZoom += Math.log(1 + boost * (1 - t));
    }
  }

  return {
    scale: base.scale * Math.exp(logZoom),
    x: base.x + addX,
    y: base.y + addY,
    addRot,
  };
};

export const evaluateJmCameraState = (
  frame: number,
  keyframes: JmCameraKeyframe[],
  parallax = 1.0,
  options: JmCameraOptions = {},
) => {
  const {
    moves = [],
    punches = [],
    breathAmpPx = 2.0,
    leanFactor = 0.055,
    clampOverscan = true,
  } = options;
  const cur = sampleBaseCamera(frame, keyframes, moves, punches);
  const prev = sampleBaseCamera(frame - 1, keyframes, moves, punches);

  const breathX =
    breathAmpPx *
    (Math.sin(frame * 0.026) + 0.5 * Math.sin(frame * 0.045 + 1.1));
  const breathY =
    breathAmpPx *
    (Math.sin(frame * 0.021 + 2.0) + 0.45 * Math.sin(frame * 0.051));

  const rawScale = 1 + (cur.scale - 1) * parallax;
  const scale = clampOverscan
    ? parallax >= 1
      ? Math.max(1.04, rawScale)
      : Math.max(1.0, rawScale)
    : rawScale;

  let x = (cur.x + breathX) * parallax;
  let y = (cur.y + breathY) * parallax;
  if (clampOverscan) {
    const maxX = Math.max(0, (scale - 1) * 440);
    const maxY = Math.max(0, (scale - 1) * 740);
    x = Math.max(-maxX, Math.min(maxX, x));
    y = Math.max(-maxY, Math.min(maxY, y));
  }

  const vx = cur.x - prev.x;
  const roll =
    Math.max(-0.65, Math.min(0.65, -vx * leanFactor * parallax)) +
    cur.addRot * parallax;

  return {x, y, scale, roll};
};

export const evaluateJmCameraRig = (
  frame: number,
  keyframes: JmCameraKeyframe[],
  parallax = 1.0,
  options: JmCameraOptions = {},
): string => {
  const {x, y, scale, roll} = evaluateJmCameraState(
    frame,
    keyframes,
    parallax,
    options,
  );
  return `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0) perspective(2400px) rotateX(0.01deg) rotate(${roll.toFixed(3)}deg) scale(${scale.toFixed(5)})`;
};

/**
 * Wraps ANY dark-mode MG UI stage inside the unified operated camera so even off-white
 * UI segments have continuous living push-ins, panning momentum, operator lean & punches.
 */
export const JmWorldCamera: React.FC<{
  keyframes: JmCameraKeyframe[];
  options?: JmCameraOptions;
  parallax?: number;
  children: React.ReactNode;
}> = ({keyframes, options, parallax = 1.0, children}) => {
  const frame = useCurrentFrame();
  const transform = evaluateJmCameraRig(frame, keyframes, parallax, {
    clampOverscan: false,
    ...options,
  });
  return (
    <AbsoluteFill
      style={{
        transform,
        transformOrigin: '50% 50%',
        pointerEvents: 'none',
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
```

---

## 5. Adaptive Vector Icons, Micro-Animations, Cursor, Sparkles & Rolling Numbers (`JmMicroKit.tsx`)

These lightweight helpers guarantee **zero bland static UI boxes** and **100% topic-adaptive iconography**.

```tsx
export type JmIconKind =
  | 'spark'
  | 'brain'
  | 'battery'
  | 'heart'
  | 'sun'
  | 'leaf'
  | 'clock'
  | 'target'
  | 'play'
  | 'pause'
  | 'shield'
  | 'chat'
  | 'bookmark'
  | 'copy'
  | 'pin'
  | 'check'
  | 'x'
  | 'bolt';

export const JmVectorIcon: React.FC<{
  kind: JmIconKind;
  size?: number;
  color?: string;
  secondaryColor?: string;
  animatePhase?: number;
}> = ({
  kind,
  size = 56,
  color = '#FFFFFC',
  secondaryColor = JM_COLORS.accentCore,
  animatePhase = 0,
}) => {
  const pulse = 1 + Math.sin(animatePhase * 0.12) * 0.04;
  switch (kind) {
    case 'spark':
      return (
        <svg
          width={size}
          height={size}
          viewBox="0 0 64 64"
          fill="none"
          style={{transform: `scale(${pulse.toFixed(4)})`}}
        >
          <path
            d="M32 6L37.5 26.5L58 32L37.5 37.5L32 58L26.5 37.5L6 32L26.5 26.5L32 6Z"
            fill={color}
          />
          <circle cx={49} cy={15} r={4} fill={color} opacity={0.8} />
        </svg>
      );
    case 'battery':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <rect x={8} y={18} width={42} height={28} rx={7} stroke={color} strokeWidth={4} />
          <rect x={52} y={26} width={5} height={12} rx={2.5} fill={color} />
          <path d="M29 23L23 33H30L27 41L35 30H28L29 23Z" fill={color} />
        </svg>
      );
    case 'brain':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path
            d="M24 14C17 14 13 19.5 13 25.5C13 27.5 13.7 29.3 14.8 30.8C12.8 32.5 11.5 35 11.5 38C11.5 43.5 16 48 21.5 48H29V18.5C29 16 26.8 14 24 14Z"
            stroke={color}
            strokeWidth={3.8}
            strokeLinejoin="round"
          />
          <path
            d="M40 14C47 14 51 19.5 51 25.5C51 27.5 50.3 29.3 49.2 30.8C51.2 32.5 52.5 35 52.5 38C52.5 43.5 48 48 42.5 48H35V18.5C35 16 37.2 14 40 14Z"
            stroke={color}
            strokeWidth={3.8}
            strokeLinejoin="round"
          />
          <path d="M21 26C23 26 24.5 27.5 24.5 29.5" stroke={color} strokeWidth={3.4} strokeLinecap="round" />
          <path d="M43 26C41 26 39.5 27.5 39.5 29.5" stroke={color} strokeWidth={3.4} strokeLinecap="round" />
        </svg>
      );
    case 'heart':
      return (
        <svg
          width={size}
          height={size}
          viewBox="0 0 64 64"
          fill="none"
          style={{transform: `scale(${pulse.toFixed(4)})`}}
        >
          <path
            d="M32 52C32 52 10 38 10 22.5C10 15.6 15.5 11 21.5 11C25.8 11 29.6 13.4 32 17C34.4 13.4 38.2 11 42.5 11C48.5 11 54 15.6 54 22.5C54 38 32 52 32 52Z"
            fill={color}
          />
        </svg>
      );
    case 'sun':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <circle cx={32} cy={32} r={11} fill={color} />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => (
            <line
              key={deg}
              x1={32}
              y1={8}
              x2={32}
              y2={14}
              stroke={color}
              strokeWidth={4}
              strokeLinecap="round"
              transform={`rotate(${deg + Math.sin(animatePhase * 0.05) * 6} 32 32)`}
            />
          ))}
        </svg>
      );
    case 'leaf':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path
            d="M49 14C28 14 14 26 14 45C14 47.5 16.5 50 19 50C38 50 50 36 49 14Z"
            stroke={color}
            strokeWidth={4}
            strokeLinejoin="round"
          />
          <path d="M16 48C24 38 32 30 43 21" stroke={color} strokeWidth={3.8} strokeLinecap="round" />
        </svg>
      );
    case 'clock':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <circle cx={32} cy={32} r={21} stroke={color} strokeWidth={4} />
          <path d="M32 19V33L41 38" stroke={color} strokeWidth={4.2} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case 'target':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <circle cx={32} cy={32} r={21} stroke={color} strokeWidth={3.8} />
          <circle cx={32} cy={32} r={12} stroke={color} strokeWidth={3.8} />
          <circle cx={32} cy={32} r={4.5} fill={color} />
        </svg>
      );
    case 'pause':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <rect x={18} y={14} width={9} height={36} rx={4.5} fill={color} />
          <rect x={37} y={14} width={9} height={36} rx={4.5} fill={color} />
        </svg>
      );
    case 'play':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <rect x={10} y={16} width={44} height={32} rx={9} fill={color} />
          <path d="M28 24L40 32L28 40V24Z" fill={secondaryColor} />
        </svg>
      );
    case 'shield':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path
            d="M32 8L51 15V31C51 43.5 42.5 52 32 56C21.5 52 13 43.5 13 31V15L32 8Z"
            stroke={color}
            strokeWidth={4}
            strokeLinejoin="round"
          />
          <path d="M23 32L29.5 38.5L42 26" stroke={color} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case 'chat':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path
            d="M12 16C12 12.7 14.7 10 18 10H46C49.3 10 52 12.7 52 16V38C52 41.3 49.3 44 46 44H26L14 54V44H18C14.7 44 12 41.3 12 38V16Z"
            stroke={color}
            strokeWidth={4}
            strokeLinejoin="round"
          />
          <circle cx={24} cy={27} r={3} fill={color} />
          <circle cx={32} cy={27} r={3} fill={color} />
          <circle cx={40} cy={27} r={3} fill={color} />
        </svg>
      );
    case 'bookmark':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path
            d="M18 12C18 10.3 19.3 9 21 9H43C44.7 9 46 10.3 46 12V53L32 43L18 53V12Z"
            stroke={color}
            strokeWidth={4}
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'pin':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path
            d="M32 8C22 8 15 15 15 25C15 37.5 32 56 32 56C32 56 49 37.5 49 25C49 15 42 8 32 8Z"
            stroke={color}
            strokeWidth={4}
          />
          <circle cx={32} cy={25} r={6} fill={color} />
        </svg>
      );
    case 'check':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <circle cx={32} cy={32} r={22} stroke={color} strokeWidth={4} />
          <path d="M21 32.5L28.5 40L44 24.5" stroke={color} strokeWidth={4.5} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case 'x':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path d="M18 18L46 46M46 18L18 46" stroke={color} strokeWidth={5} strokeLinecap="round" />
        </svg>
      );
    case 'bolt':
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <path d="M36 8L14 35H30L26 56L50 28H34L36 8Z" fill={color} />
        </svg>
      );
    case 'copy':
    default:
      return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
          <rect x={23} y={12} width={27} height={35} rx={7} stroke={color} strokeWidth={4} />
          <rect
            x={14}
            y={20}
            width={27}
            height={35}
            rx={7}
            fill={secondaryColor}
            stroke={color}
            strokeWidth={4}
          />
        </svg>
      );
  }
};

export const SparkleCluster: React.FC<{
  frame: number;
  startFrame: number;
  color?: string;
  size?: number;
}> = ({frame, startFrame, color = JM_COLORS.accentBright, size = 34}) => {
  const stars = [
    {dx: -42, dy: -22, delay: 0, s: 1.0},
    {dx: 38, dy: -32, delay: 5, s: 0.72},
    {dx: 48, dy: 24, delay: 9, s: 0.56},
  ];
  return (
    <>
      {stars.map((st, idx) => {
        const local = frame - (startFrame + st.delay);
        if (local < 0) return null;
        const pop = easeInOutJuicyBounce(local, 18, 1.12);
        const twinkle = 0.72 + Math.sin((frame + idx * 14) * 0.14) * 0.28;
        const rot = Math.sin((frame + idx * 9) * 0.06) * 18;
        return (
          <svg
            key={idx}
            width={size * st.s}
            height={size * st.s}
            viewBox="0 0 32 32"
            style={{
              position: 'absolute',
              left: st.dx,
              top: st.dy,
              opacity: pop * twinkle,
              transform: `scale(${(0.35 + 0.65 * pop).toFixed(3)}) rotate(${rot.toFixed(1)}deg)`,
              pointerEvents: 'none',
            }}
          >
            <path
              d="M16 1L19.5 12.5L31 16L19.5 19.5L16 31L12.5 19.5L1 16L12.5 12.5L16 1Z"
              fill={color}
            />
          </svg>
        );
      })}
    </>
  );
};

/**
 * Curved-arc animated pointer with tactile press dip & expanding cyan click ripple.
 */
export const AnimatedJmCursor: React.FC<{
  fromX: number;
  fromY: number;
  toX: number;
  toY: number;
  arriveStart: number;
  arriveEnd: number;
  clickFrame: number;
  hideFrame?: number;
  bendPx?: number;
  rippleColor?: string;
}> = ({
  fromX,
  fromY,
  toX,
  toY,
  arriveStart,
  arriveEnd,
  clickFrame,
  hideFrame,
  bendPx = 65,
  rippleColor = JM_COLORS.accentCore,
}) => {
  const frame = useCurrentFrame();
  if (frame < arriveStart) return null;
  if (hideFrame !== undefined && frame > hideFrame + 16) return null;

  const moveT = interpolate(frame, [arriveStart, arriveEnd], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.move,
  });
  // Quadratic Bezier curved arc
  const midX = (fromX + toX) * 0.5 + bendPx;
  const midY = (fromY + toY) * 0.5 - Math.abs(bendPx) * 0.6;
  const inv = 1 - moveT;
  const curX = inv * inv * fromX + 2 * inv * moveT * midX + moveT * moveT * toX;
  const curY = inv * inv * fromY + 2 * inv * moveT * midY + moveT * moveT * toY;

  const pressScale =
    frame >= clickFrame && frame < clickFrame + 16
      ? interpolate(
          frame,
          [clickFrame, clickFrame + 4, clickFrame + 10, clickFrame + 16],
          [1, 0.80, 1.06, 1],
          CLAMP,
        )
      : 1;

  const rippleT = interpolate(frame, [clickFrame + 2, clickFrame + 22], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.enterSnap,
  });

  const fadeIn = interpolate(frame, [arriveStart, arriveStart + 8], [0, 1], CLAMP);
  const fadeOut =
    hideFrame !== undefined
      ? interpolate(frame, [hideFrame, hideFrame + 14], [1, 0], {
          ...CLAMP,
          easing: JM_EASINGS.moveSoft,
        })
      : 1;

  const opacity = fadeIn * fadeOut;
  if (opacity <= 0.01) return null;

  return (
    <>
      {rippleT > 0.01 && rippleT < 0.99 && (
        <div
          style={{
            position: 'absolute',
            left: toX,
            top: toY,
            width: 84,
            height: 84,
            borderRadius: 999,
            border: `4px solid ${rippleColor}`,
            opacity: (1 - rippleT) * 0.82 * opacity,
            transform: `translate(-50%, -50%) scale(${(0.45 + 1.35 * rippleT).toFixed(3)})`,
            pointerEvents: 'none',
            zIndex: 48,
          }}
        />
      )}
      <svg
        width={48}
        height={48}
        viewBox="0 0 32 32"
        style={{
          position: 'absolute',
          left: curX,
          top: curY,
          opacity,
          transform: `translate(-4px, -4px) scale(${pressScale.toFixed(3)})`,
          filter: 'drop-shadow(0 8px 16px rgba(16, 28, 46, 0.34))',
          pointerEvents: 'none',
          zIndex: 50,
        }}
      >
        <path
          d="M5 3L25 13.5L15.5 16.5L11.5 26L5 3Z"
          fill={JM_COLORS.white}
          stroke={JM_COLORS.inkDark}
          strokeWidth={2.2}
          strokeLinejoin="round"
        />
      </svg>
    </>
  );
};

export interface WordCue {
  text: string;
  at: number;
  highlight?: boolean;
}

/**
 * Word-by-word kinetic phrase locked to real spoken word timestamps.
 * Each word rises smoothly with subtle horizontal skew + clearing focus blur.
 */
export const WordRiseSequence: React.FC<{
  words: WordCue[];
  exitStartFrame?: number;
  fontSize?: number;
  highlightColor?: string;
  color?: string;
  maxWidth?: number;
}> = ({
  words,
  exitStartFrame,
  fontSize = 58,
  highlightColor = JM_COLORS.accentBright,
  color = JM_COLORS.white,
  maxWidth = 880,
}) => {
  const frame = useCurrentFrame();
  const exit = getSmoothExit(frame, exitStartFrame, 18, false);
  if (exit >= 0.995) return null;

  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: 'center',
        alignItems: 'baseline',
        gap: '10px 18px',
        maxWidth,
        opacity: 1 - exit,
        transform: `translate3d(0, ${(16 * exit).toFixed(2)}px, 0) scale(${(1 - 0.06 * exit).toFixed(4)})`,
        filter: exit > 0.05 ? `blur(${(6 * exit).toFixed(2)}px)` : undefined,
      }}
    >
      {words.map((w, idx) => {
        const local = frame - w.at;
        if (local < 0) {
          return (
            <span
              key={`${w.text}-${idx}`}
              style={{
                opacity: 0,
                fontSize: w.highlight ? fontSize * 1.24 : fontSize,
                fontWeight: w.highlight ? 900 : 700,
              }}
            >
              {w.text}
            </span>
          );
        }
        const dur = 20;
        const pos = interpolate(local, [0, dur], [0, 1], {
          ...CLAMP,
          easing: JM_EASINGS.enterSnap,
        });
        const sc = easeInOutJuicyBounce(local, dur + 4, w.highlight ? 1.08 : 1.03);
        const op = interpolate(local, [0, 6], [0, 1], CLAMP);
        const blur = 9 * interpolate(local, [0, dur * 0.65], [1, 0], CLAMP);
        const ty = 24 * (1 - pos);
        const skew = -7 * (1 - pos);
        const wordScale = (w.highlight ? 0.84 : 0.92) + (w.highlight ? 0.16 : 0.08) * sc;

        return (
          <span
            key={`${w.text}-${idx}`}
            style={{
              display: 'inline-block',
              fontSize: w.highlight ? fontSize * 1.26 : fontSize,
              fontWeight: w.highlight ? 900 : 700,
              lineHeight: 1.08,
              letterSpacing: w.highlight ? '-0.03em' : '-0.015em',
              color: w.highlight ? highlightColor : color,
              textShadow: '0 4px 18px rgba(10, 16, 28, 0.72), 0 1px 5px rgba(10, 16, 28, 0.56)',
              opacity: op,
              transform: `translate3d(0, ${ty.toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg) skewX(${skew.toFixed(2)}deg) scale(${wordScale.toFixed(4)})`,
              filter: blur > 0.3 ? `blur(${blur.toFixed(2)}px)` : undefined,
            }}
          >
            {w.text}
          </span>
        );
      })}
    </div>
  );
};
```

---

## 6. Opening Kinetic Hook & Multi-Layer Liquid Wipe (`HookPrimitives.tsx`)

- Cursor tags actually glide onto frame cleanly instead of popping statically.
- Hero text supports **per-word animated highlights**, subtle animated corner handles (`pulse`), twinkling `SparkleCluster`, and animated SVG arc draw (`swoosh_draw`).
- `LiquidAccentWipe` uses multi-layered cyan + warm cream splashes + flying cyan droplet spheres sweeping diagonally with velocity blur (`42f` generous MOVE curve).

```tsx
export const CursorWatermarkBadge: React.FC<{
  handle: string;
  x: number;
  y: number;
  startFrame: number;
  exitStartFrame?: number;
  pointerSide?: 'left' | 'right';
}> = ({handle, x, y, startFrame, exitStartFrame, pointerSide = 'left'}) => {
  const frame = useCurrentFrame();
  if (frame < startFrame) return null;

  const fromX = pointerSide === 'left' ? -56 : 56;
  const motion = getJuicyBounceMotion({
    frame,
    startFrame,
    durationFrames: 26,
    exitStartFrame,
    exitDurationFrames: 18,
    handOffExit: true,
    fromScale: 0.70,
    fromRotateDeg: pointerSide === 'left' ? -9 : 9,
    fromX,
    fromY: 24,
    floatSeed: x * 0.01,
  });
  if (motion.opacity <= 0.005) return null;

  // Micro-click nudge 8f after badge lands
  const tapLocal = frame - (startFrame + 16);
  const tapSquish =
    tapLocal >= 0 && tapLocal <= 14
      ? interpolate(tapLocal, [0, 5, 14], [1, 0.91, 1], CLAMP)
      : 1;

  return (
    <div
      style={{
        position: 'absolute',
        left: x,
        top: y,
        display: 'flex',
        flexDirection: 'column',
        alignItems: pointerSide === 'left' ? 'flex-start' : 'flex-end',
        gap: 4,
        fontFamily: JM_FONTS.ui,
        pointerEvents: 'none',
        ...motion,
      }}
    >
      <svg
        width={30}
        height={30}
        viewBox="0 0 24 24"
        style={{
          transform: `${pointerSide === 'right' ? 'scaleX(-1)' : ''} scale(${tapSquish.toFixed(3)})`,
          filter: 'drop-shadow(0 5px 12px rgba(0,0,0,0.28))',
        }}
      >
        <path
          d="M4 3L20 11.2L12.6 13.6L9.4 20.5L4 3Z"
          fill={JM_COLORS.accentGold}
          stroke={JM_COLORS.white}
          strokeWidth={1.9}
          strokeLinejoin="round"
        />
      </svg>
      <div
        style={{
          background: `linear-gradient(135deg, ${JM_COLORS.accentCore}, ${JM_COLORS.accentMid})`,
          color: JM_COLORS.white,
          fontWeight: 800,
          fontSize: 23,
          padding: '7px 18px',
          borderRadius: 14,
          letterSpacing: '0.01em',
          boxShadow: `0 10px 24px rgba(${JM_COLORS.accentRgb}, 0.36)`,
          transform: `scale(${tapSquish.toFixed(3)})`,
        }}
      >
        {handle}
      </div>
    </div>
  );
};

export const OpeningKineticHook: React.FC<{
  kickerPill: string;
  lines: string[];
  highlightLastLine?: boolean;
  startFrame: number;
  exitStartFrame?: number;
  topPx?: number;
}> = ({
  kickerPill,
  lines,
  highlightLastLine = true,
  startFrame,
  exitStartFrame,
  topPx = 985,
}) => {
  const frame = useCurrentFrame();
  if (frame < startFrame) return null;

  const pillMotion = getJuicyBounceMotion({
    frame,
    startFrame,
    durationFrames: 26,
    exitStartFrame,
    exitDurationFrames: 18,
    handOffExit: true,
    fromScale: 0.74,
    fromRotateDeg: -6,
    toRotateDeg: -2,
    fromY: 26,
    floatSeed: 1,
  });

  const swooshProgress = interpolate(
    frame,
    [startFrame + 18, startFrame + 40],
    [0, 1],
    {
      ...CLAMP,
      easing: JM_EASINGS.enterSnap,
    },
  );
  const exit = getSmoothExit(frame, exitStartFrame, 18, true);
  if (exit >= 0.995) return null;

  const cornerPulse = 1 + Math.sin(frame * 0.12) * 0.09;

  return (
    <div
      style={{
        position: 'absolute',
        top: topPx,
        left: 60,
        right: 60,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 12,
        fontFamily: JM_FONTS.display,
        pointerEvents: 'none',
        opacity: 1 - exit,
      }}
    >
      <div style={{position: 'relative', display: 'inline-flex'}}>
        <div
          style={{
            background: `linear-gradient(135deg, ${JM_COLORS.accentCore}, ${JM_COLORS.accentMid})`,
            color: JM_COLORS.white,
            fontSize: 42,
            fontWeight: 800,
            padding: '10px 36px',
            borderRadius: 999,
            boxShadow: `0 12px 30px rgba(${JM_COLORS.accentRgb}, 0.42)`,
            ...pillMotion,
          }}
        >
          {kickerPill}
        </div>
        <SparkleCluster
          frame={frame}
          startFrame={startFrame + 6}
          color={JM_COLORS.accentBright}
          size={32}
        />
      </div>

      {lines.map((line, i) => {
        const isLast = i === lines.length - 1;
        const m = getJuicyBounceMotion({
          frame,
          startFrame: startFrame + 8 + i * 8,
          durationFrames: 24,
          exitStartFrame,
          exitDurationFrames: 18,
          handOffExit: true,
          fromScale: 0.80,
          fromRotateDeg: i % 2 === 0 ? -3 : 3,
          fromY: 26,
          floatSeed: i + 3,
        });
        return (
          <div
            key={`${line}-${i}`}
            style={{
              position: 'relative',
              fontSize: isLast ? 76 : 58,
              fontWeight: 900,
              lineHeight: 1.06,
              color: JM_COLORS.white,
              letterSpacing: '-0.025em',
              textAlign: 'center',
              padding: isLast && highlightLastLine ? '10px 28px' : '0 8px',
              border:
                isLast && highlightLastLine
                  ? `3.5px solid ${JM_COLORS.accentBright}`
                  : undefined,
              borderRadius: 12,
              background:
                isLast && highlightLastLine
                  ? `rgba(${JM_COLORS.accentRgb}, 0.16)`
                  : undefined,
              textShadow: '0 5px 20px rgba(15, 20, 30, 0.38)',
              ...m,
            }}
          >
            {line}
            {isLast && highlightLastLine && (
              <>
                {[
                  {left: -8, top: -8},
                  {right: -8, top: -8},
                  {left: -8, bottom: -8},
                  {right: -8, bottom: -8},
                ].map((pos, idx) => (
                  <div
                    key={idx}
                    style={{
                      position: 'absolute',
                      width: 14,
                      height: 14,
                      background: JM_COLORS.white,
                      border: `2.5px solid ${JM_COLORS.accentGold}`,
                      borderRadius: 3,
                      transform: `scale(${cornerPulse.toFixed(3)})`,
                      ...pos,
                    }}
                  />
                ))}
              </>
            )}
          </div>
        );
      })}

      <svg width={540} height={46} viewBox="0 0 540 46" style={{marginTop: -6}}>
        <path
          d="M 24 28 Q 270 2 516 22"
          fill="none"
          stroke={JM_COLORS.accentBright}
          strokeWidth={9}
          strokeLinecap="round"
          strokeDasharray={520}
          strokeDashoffset={520 * (1 - swooshProgress)}
        />
      </svg>
    </div>
  );
};

const sampleWipePose = (local: number, durationFrames: number) => {
  const progress = interpolate(local, [0, durationFrames], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.move,
  });
  return {
    tx: interpolate(progress, [0, 0.5, 1], [1280, 0, -1280]),
    ty: interpolate(progress, [0, 0.5, 1], [1560, 0, -1560]),
    scale: interpolate(progress, [0, 0.5, 1], [0.92, 1.44, 0.96]),
  };
};

export const LiquidAccentWipe: React.FC<{
  startFrame: number;
  durationFrames?: number;
}> = ({startFrame, durationFrames = 42}) => {
  const frame = useCurrentFrame();
  const realShutter = useJmAccum();
  const filterId = 'jm-wipe-' + useId().replace(/[^a-zA-Z0-9]/g, '');
  const local = frame - startFrame;
  if (local < 0 || local > durationFrames) return null;

  const cur = sampleWipePose(local, durationFrames);
  const prev = sampleWipePose(local - 1, durationFrames);
  const vBlur = computeVelocityBlur({
    vx: cur.tx - prev.tx,
    vy: cur.ty - prev.ty,
    deadZonePx: 8,
    shutterFactor: 0.34,
    maxBlurPx: 36,
    realShutterActive: realShutter,
  });

  return (
    <AbsoluteFill style={{pointerEvents: 'none', overflow: 'hidden'}}>
      {vBlur.active && (
        <svg width={0} height={0} style={{position: 'absolute'}}>
          <defs>
            <filter id={filterId} x="-25%" y="-25%" width="150%" height="150%">
              <feGaussianBlur
                stdDeviation={`${vBlur.bx.toFixed(2)} ${vBlur.by.toFixed(2)}`}
              />
            </filter>
          </defs>
        </svg>
      )}
      <svg
        width={1080}
        height={1920}
        viewBox="0 0 1080 1920"
        style={{
          overflow: 'visible',
          filter: vBlur.active ? `url(#${filterId})` : undefined,
          transform: `translate3d(${cur.tx.toFixed(2)}px, ${cur.ty.toFixed(2)}px, 0) scale(${cur.scale.toFixed(4)})`,
          transformOrigin: '50% 50%',
        }}
      >
        <path
          d="M -260 -180 C 120 -360 440 -140 780 -260 C 1180 -390 1440 -60 1340 420 C 1240 880 1460 1280 1240 1760 C 1020 2220 560 2020 180 2140 C -220 2260 -420 1820 -300 1320 C -180 820 -520 280 -260 -180 Z"
          fill={JM_COLORS.accentCore}
          transform="translate(38, 32) scale(1.06)"
        />
        <path
          d="M -200 -140 C 150 -290 420 -80 730 -180 C 1080 -290 1300 10 1210 420 C 1130 830 1320 1190 1130 1620 C 930 2020 530 1860 190 1960 C -170 2060 -340 1680 -230 1240 C -130 800 -420 280 -200 -140 Z"
          fill={JM_COLORS.canvasTop}
          stroke={JM_COLORS.accentGold}
          strokeWidth={22}
        />
        <path
          d="M -320 1240 C 60 980 340 1120 620 860 C 880 620 1090 420 1380 240"
          fill="none"
          stroke={JM_COLORS.accentCore}
          strokeWidth={84}
          strokeLinecap="round"
        />
        <path
          d="M -260 1420 C 160 1160 420 1260 720 1010 C 960 800 1180 620 1420 440"
          fill="none"
          stroke={JM_COLORS.accentMid}
          strokeWidth={34}
          strokeLinecap="round"
        />
        <circle cx={290} cy={760} r={44} fill={JM_COLORS.accentCore} />
        <circle cx={810} cy={1210} r={34} fill={JM_COLORS.accentGold} />
      </svg>
    </AbsoluteFill>
  );
};
```

---

## 7. Social Post Lift → Seamless Content-Preloaded Card Deck (`SocialToFocusDeck.tsx`)

CRITICAL FIXES over v2:
1. **No empty blank slab between IG and CardDeck:** The peeking sky card behind IG ALREADY displays subtle ghosted header/preview at `opacity: interpolate(expand, [0.12, 0.55], [0, 1])` AND matches the EXACT `(900×1480, r=48)` dock of `AdaptiveCardDeck` at `deckEnterStart`!
2. **Micro-animated Social Chrome:** IG heart pulses & flips red on animated cursor tap (`heartClickFrame`), like counter rolls +1 (`WaveNumber` feel), and comment pills slide in softly with stagger!
3. **Script-Adaptive `AdaptiveCardDeck`:** Supports `actionMode: 'focus-filter' | 'myth-truth' | 'tinder'` (never forces Tinder buttons onto non-dating topics!), animated typing search/prompt pill with blinking caret, Ken Burns gentle scale float inside card media, cursor press & ripple before swipe-drop, and **continuous container morph shrink** (`900×1480 → 640×640, r=72`) straight into the next glass stage (zero bare opacity cut!).

```tsx
export interface IgCommentItem {
  author: string;
  verified?: boolean;
  text: string;
}

export const SocialPostToFocusLift: React.FC<{
  avatarBadge: string;
  headerTitle: string;
  likesCountBase: number;
  likesSuffix: string;
  comments: IgCommentItem[];
  dateLabel: string;
  nextCardPreviewPill?: string;
  nextCardBg?: string;
  heartClickFrame: number;
  liftStartFrame: number;
  exitStartFrame: number;
  children: React.ReactNode;
}> = ({
  avatarBadge,
  headerTitle,
  likesCountBase,
  likesSuffix,
  comments,
  dateLabel,
  nextCardPreviewPill = '',
  nextCardBg = `linear-gradient(180deg, ${JM_COLORS.swipeSkyTop} 0%, ${JM_COLORS.swipeSkyBottom} 100%)`,
  heartClickFrame,
  liftStartFrame,
  exitStartFrame,
  children,
}) => {
  const frame = useCurrentFrame();
  const realShutter = useJmAccum();
  const blurId = 'jm-ig-' + useId().replace(/[^a-zA-Z0-9]/g, '');

  const sampleCardX = (f: number) => {
    const l = interpolate(f, [liftStartFrame, liftStartFrame + 34], [0, 1], {
      ...CLAMP,
      easing: JM_EASINGS.move,
    });
    const out = interpolate(f, [exitStartFrame, exitStartFrame + 30], [0, 1], {
      ...CLAMP,
      easing: JM_EASINGS.move,
    });
    return {l, out, x: interpolate(l, [0, 1], [0, 108]) + out * 1160};
  };

  const cur = sampleCardX(frame);
  const prev = sampleCardX(frame - 1);
  const vBlur = computeVelocityBlur({
    vx: cur.x - prev.x,
    deadZonePx: 6,
    shutterFactor: 0.38,
    maxBlurPx: 38,
    realShutterActive: realShutter,
  });

  const float = getAmbientFloat(frame, 4, 3.2, 0.35);
  const chromeOpacity = interpolate(cur.l, [0, 0.6], [1, 0], CLAMP);
  const chromeBlur = cur.l * 10;
  const cardWidth = interpolate(cur.l, [0, 1], [860, 600]);
  const cardHeight = interpolate(cur.l, [0, 1], [760, 1100]);
  const cardRadius = interpolate(cur.l, [0, 1], [24, 46]);
  const cardRotate = interpolate(cur.l, [0, 1], [0, -2.5]) + float.rotate;

  const peekOpacity = interpolate(cur.l, [0.22, 0.78], [0, 1], CLAMP);
  const peekX =
    interpolate(cur.l, [0.22, 1], [-80, -145], {
      ...CLAMP,
      easing: JM_EASINGS.enterSnap,
    }) *
    (1 - cur.out);

  const heartTapped = frame >= heartClickFrame;
  const heartBump = heartTapped
    ? interpolate(
        frame,
        [heartClickFrame, heartClickFrame + 5, heartClickFrame + 14],
        [1, 1.38, 1.06],
        CLAMP,
      )
    : 1;
  const displayedLikes = (
    likesCountBase + (heartTapped ? 1 : 0)
  ).toLocaleString('id-ID');

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'center',
        alignItems: 'center',
        fontFamily: JM_FONTS.ui,
      }}
    >
      {vBlur.active && (
        <svg width={0} height={0} style={{position: 'absolute'}}>
          <defs>
            <filter id={blurId} x="-25%" y="-10%" width="150%" height="120%">
              <feGaussianBlur stdDeviation={`${vBlur.bx.toFixed(2)} 0`} />
            </filter>
          </defs>
        </svg>
      )}

      {/* Peeking next card carrying directly into AdaptiveCardDeck exact 900x1480 geometry */}
      {peekOpacity > 0.01 && (
        <div
          style={{
            position: 'absolute',
            width: interpolate(cur.out, [0, 1], [580, 900]),
            height: interpolate(cur.out, [0, 1], [1040, 1480]),
            borderRadius: interpolate(cur.out, [0, 1], [42, 48]),
            background: nextCardBg,
            opacity: peekOpacity,
            transform: `translate3d(${peekX.toFixed(2)}px, ${(float.y * (1 - cur.out)).toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg) rotate(${(-3.2 * (1 - cur.out)).toFixed(2)}deg)`,
            boxShadow: `0 24px 52px ${JM_COLORS.cardShadow}`,
            display: 'flex',
            justifyContent: 'center',
            paddingTop: 52,
          }}
        >
          {nextCardPreviewPill && (
            <div
              style={{
                width: '100%',
                height: '100%',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: 46,
                opacity: interpolate(cur.l, [0.35, 0.9], [0.25, 0.92], CLAMP),
              }}
            >
              <div
                style={{
                  height: 54,
                  padding: '10px 26px',
                  borderRadius: 999,
                  background: `rgba(${JM_COLORS.surfaceRgb}, 0.92)`,
                  border: `2px solid ${JM_COLORS.border}`,
                  color: JM_COLORS.accentGold,
                  fontSize: 26,
                  fontWeight: 800,
                }}
              >
                {nextCardPreviewPill}
              </div>
              <div
                style={{
                  width: 680,
                  height: 440,
                  borderRadius: 32,
                  background: 'rgba(255,255,255,0.22)',
                  border: '2px solid rgba(255,255,255,0.35)',
                }}
              />
              <div style={{display: 'flex', gap: 36}}>
                {[0, 1, 2].map((dot) => (
                  <div
                    key={dot}
                    style={{
                      width: 86,
                      height: 86,
                      borderRadius: 999,
                      background: dot === 2 ? JM_COLORS.waGreen : JM_COLORS.accentGold,
                      opacity: 0.72,
                    }}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Instagram post chrome with interactive cursor tap & comment stagger */}
      <div
        style={{
          position: 'absolute',
          width: 860,
          opacity: chromeOpacity,
          filter: chromeBlur > 0.3 ? `blur(${chromeBlur.toFixed(1)}px)` : undefined,
          transform: `translate3d(0, ${(float.y * 0.4).toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg)`,
        }}
      >
        <div style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: 20}}>
          <div
            style={{
              width: 64,
              height: 64,
              borderRadius: 999,
              background: `linear-gradient(135deg, ${JM_COLORS.accentCore}, ${JM_COLORS.accentMid})`,
              color: JM_COLORS.white,
              fontWeight: 800,
              fontSize: 26,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: `0 8px 18px rgba(${JM_COLORS.accentRgb}, 0.25)`,
            }}
          >
            {avatarBadge}
          </div>
          <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
            <span style={{fontSize: 30, fontWeight: 700, color: JM_COLORS.inkDark}}>
              {headerTitle}
            </span>
            <span
              style={{
                width: 26,
                height: 26,
                borderRadius: 999,
                background: JM_COLORS.verifiedBlue,
                color: JM_COLORS.white,
                fontSize: 16,
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 800,
              }}
            >
              ✓
            </span>
          </div>
        </div>
        <div style={{height: 780}} />
        <div style={{marginTop: 22, display: 'flex', flexDirection: 'column', gap: 12}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 24, fontSize: 38}}>
            <span
              style={{
                display: 'inline-block',
                color: heartTapped ? JM_COLORS.alertRed : JM_COLORS.inkDark,
                transform: `scale(${heartBump.toFixed(3)})`,
              }}
            >
              {heartTapped ? '♥' : '♡'}
            </span>
            <span style={{color: JM_COLORS.inkDark}}>◯</span>
            <span style={{color: JM_COLORS.inkDark}}>➤</span>
          </div>
          <div style={{fontSize: 24, fontWeight: 700, color: JM_COLORS.inkDark}}>
            Disukai oleh {displayedLikes} {likesSuffix}
          </div>
          {comments.map((c, idx) => {
            const cSlide = interpolate(
              frame - (liftStartFrame - 34 + idx * 9),
              [0, 16],
              [0, 1],
              {...CLAMP, easing: JM_EASINGS.enterSnap},
            );
            return (
              <div
                key={idx}
                style={{
                  fontSize: 24,
                  color: JM_COLORS.inkMuted,
                  lineHeight: 1.35,
                  opacity: cSlide,
                  transform: `translate3d(0, ${(14 * (1 - cSlide)).toFixed(2)}px, 0)`,
                }}
              >
                <strong style={{color: JM_COLORS.inkDark}}>{c.author}</strong>
                {c.verified && (
                  <span style={{color: JM_COLORS.verifiedBlue, marginLeft: 6}}>
                    ✔
                  </span>
                )}{' '}
                {c.text}
              </div>
            );
          })}
          <div style={{fontSize: 20, color: JM_COLORS.inkMuted, marginTop: 4}}>
            {dateLabel}
          </div>
        </div>
      </div>

      {/* Animated cursor gliding to tap the heart right on beat */}
      <AnimatedJmCursor
        fromX={760}
        fromY={1480}
        toX={130}
        toY={1326}
        arriveStart={heartClickFrame - 22}
        arriveEnd={heartClickFrame - 4}
        clickFrame={heartClickFrame}
        hideFrame={liftStartFrame - 4}
        rippleColor={JM_COLORS.alertRed}
      />

      {/* Live talking-head video lifting cleanly into rounded floating frame */}
      <div
        style={{
          position: 'relative',
          width: cardWidth,
          height: cardHeight,
          borderRadius: cardRadius,
          overflow: 'hidden',
          filter: vBlur.active ? `url(#${blurId})` : undefined,
          boxShadow: `0 28px 60px rgba(15, 23, 42, ${(0.18 + cur.l * 0.16).toFixed(3)})`,
          transform: `translate3d(${cur.x.toFixed(2)}px, ${(-36 * (1 - cur.l) + float.y).toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg) rotate(${cardRotate.toFixed(2)}deg)`,
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};

export interface AdaptiveDeckCardItem {
  id: string;
  variant: 'sky' | 'navy' | 'custom';
  title: string;
  subtitle?: string;
  pillTag?: string;
  imageSrc?: string;
  iconKind?: JmIconKind;
  enterFrame?: number;
  swipeFrame: number;
}

const sampleSwipeDrop = (f: number, swipeFrame: number) => {
  const t = interpolate(f, [swipeFrame, swipeFrame + 32], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.move,
  });
  return {t, x: -200 * t, y: 1620 * t, rot: -10 * t};
};

export const AdaptiveCardDeck: React.FC<{
  brandHandle: string;
  actionMode?: 'focus-filter' | 'myth-truth' | 'tinder';
  cards: AdaptiveDeckCardItem[];
  enterStartFrame: number;
  shrinkToFolderFrame: number;
}> = ({
  brandHandle,
  actionMode = 'focus-filter',
  cards,
  enterStartFrame,
  shrinkToFolderFrame,
}) => {
  const frame = useCurrentFrame();
  const realShutter = useJmAccum();
  const baseId = 'jm-deck-' + useId().replace(/[^a-zA-Z0-9]/g, '');

  const contentReveal = interpolate(
    frame,
    [enterStartFrame - 4, enterStartFrame + 14],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.enterSnap},
  );
  // Continuous geometric morph shrink -> Frosted iOS Folder (640x640 rounded container)
  const shrink = interpolate(
    frame,
    [shrinkToFolderFrame, shrinkToFolderFrame + 24],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );
  if (shrink >= 0.995) return null;

  const boxW = interpolate(shrink, [0, 1], [900, 640]);
  const boxH = interpolate(shrink, [0, 1], [1480, 560]);
  const boxR = interpolate(shrink, [0, 1], [48, 72]);

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'center',
        alignItems: 'center',
        fontFamily: JM_FONTS.ui,
        opacity: 1 - interpolate(shrink, [0.55, 1], [0, 1], CLAMP),
        pointerEvents: 'none',
      }}
    >
      {[...cards].reverse().map((card, revIdx) => {
        const cur = sampleSwipeDrop(frame, card.swipeFrame);
        const prev = sampleSwipeDrop(frame - 1, card.swipeFrame);
        if (cur.t >= 0.995) return null;

        const vBlur = computeVelocityBlur({
          vx: cur.x - prev.x,
          vy: cur.y - prev.y,
          deadZonePx: 6,
          shutterFactor: 0.36,
          maxBlurPx: 40,
          realShutterActive: realShutter,
        });
        const cardFilterId = `${baseId}-${revIdx}`;
        const triggerDip = interpolate(
          frame,
          [card.swipeFrame - 10, card.swipeFrame - 4, card.swipeFrame + 4, card.swipeFrame + 16],
          [0, 0.88, 1.18, 0.96],
          CLAMP,
        );

        const isLight = card.variant === 'custom';
        const bg =
          card.variant === 'sky'
            ? `linear-gradient(180deg, ${JM_COLORS.swipeSkyTop} 0%, ${JM_COLORS.swipeSkyBottom} 100%)`
            : card.variant === 'navy'
              ? `linear-gradient(180deg, ${JM_COLORS.swipeNavyTop} 0%, ${JM_COLORS.swipeNavyBottom} 100%)`
              : JM_COLORS.surface;

        const float = getAmbientFloat(frame, revIdx + 12, 3.2, 0.32);
        const cardStart = card.enterFrame ?? enterStartFrame;
        const typeProg = interpolate(frame - cardStart, [2, 26], [0, 1], CLAMP);
        const shownChars = Math.max(
          1,
          Math.floor(card.title.length * (0.28 + 0.72 * typeProg)),
        );
        const kenBurns = 1 + 0.045 * interpolate(frame - cardStart, [0, 70], [0, 1], CLAMP);
        const isLastRemaining = revIdx === 0;
        const cardContentOpacity =
          (revIdx === cards.length - 1 ? contentReveal : 1) *
          (isLastRemaining ? 1 - interpolate(shrink, [0, 0.45], [0, 1], CLAMP) : 1);

        const actionGlyphs =
          actionMode === 'tinder'
            ? ['↺', '✕', '★', '♥', '⚡']
            : actionMode === 'myth-truth'
              ? ['✕', '✓']
              : ['✕', '•', '✓'];

        return (
          <React.Fragment key={card.id}>
            {vBlur.active && (
              <svg width={0} height={0} style={{position: 'absolute'}}>
                <defs>
                  <filter id={cardFilterId} x="-15%" y="-25%" width="130%" height="150%">
                    <feGaussianBlur
                      stdDeviation={`${vBlur.bx.toFixed(2)} ${vBlur.by.toFixed(2)}`}
                    />
                  </filter>
                </defs>
              </svg>
            )}
            <div
              style={{
                position: 'absolute',
                width: revIdx === 0 ? boxW : 900,
                height: revIdx === 0 ? boxH : 1480,
                borderRadius: revIdx === 0 ? boxR : 48,
                background: bg,
                overflow: 'hidden',
                filter: vBlur.active ? `url(#${cardFilterId})` : undefined,
                boxShadow: `0 28px 64px ${JM_COLORS.cardShadow}`,
                transform: `translate3d(${cur.x.toFixed(2)}px, ${(cur.y + float.y * (1 - cur.t)).toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg) rotate(${(cur.rot + float.rotate * (1 - cur.t)).toFixed(2)}deg)`,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                padding: 48,
              }}
            >
              <div style={{display: 'flex', justifyContent: 'center', marginTop: 10, opacity: cardContentOpacity}}>
                {card.pillTag && (
                  <div
                    style={{
                      padding: '12px 30px',
                      borderRadius: 999,
                      background:
                        card.variant === 'navy'
                          ? `linear-gradient(135deg, ${JM_COLORS.accentCore} 0%, ${JM_COLORS.swipeMagenta} 55%, ${JM_COLORS.swipeViolet} 100%)`
                          : card.variant === 'custom'
                            ? JM_COLORS.alertRed
                            : JM_COLORS.white,
                      color: card.variant === 'sky' ? JM_COLORS.accentBright : JM_COLORS.white,
                      fontSize: 28,
                      fontWeight: 800,
                      boxShadow: '0 12px 26px rgba(0,0,0,0.14)',
                    }}
                  >
                    {card.pillTag}
                  </div>
                )}
              </div>

              <div
                style={{
                  flex: 1,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 28,
                  opacity: cardContentOpacity,
                }}
              >
                {card.imageSrc && (
                  <div
                    style={{
                      width: 720,
                      height: 520,
                      borderRadius: 34,
                      overflow: 'hidden',
                      boxShadow: '0 22px 46px rgba(15, 23, 42, 0.24)',
                      border: isLight
                        ? `2px solid ${JM_COLORS.border}`
                        : '3px solid rgba(255,255,255,0.45)',
                    }}
                  >
                    <Img
                      src={card.imageSrc}
                      style={{
                        width: '100%',
                        height: '100%',
                        objectFit: 'cover',
                        transform: `scale(${kenBurns.toFixed(4)})`,
                      }}
                    />
                  </div>
                )}

                <div
                  style={{
                    background: isLight ? JM_COLORS.surface : `rgba(${JM_COLORS.bgRgb}, 0.72)`,
                    borderRadius: 28,
                    padding: '24px 38px',
                    minWidth: 640,
                    color: JM_COLORS.inkDark,
                    fontSize: 34,
                    fontWeight: 700,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 16,
                    boxShadow: '0 12px 30px rgba(0,0,0,0.08)',
                  }}
                >
                  <JmVectorIcon
                    kind={card.iconKind ?? 'spark'}
                    size={36}
                    color={JM_COLORS.accentCore}
                    animatePhase={frame}
                  />
                  <span>{card.title.slice(0, shownChars)}</span>
                  {typeProg < 0.98 && (
                    <span
                      style={{
                        width: 3,
                        height: 36,
                        background: JM_COLORS.accentCore,
                        opacity: frame % 28 < 16 ? 1 : 0.15,
                      }}
                    />
                  )}
                </div>

                {card.subtitle && (
                  <div
                    style={{
                      fontSize: 28,
                      fontWeight: 600,
                      color: isLight ? JM_COLORS.inkMuted : 'rgba(255,255,255,0.92)',
                      textAlign: 'center',
                    }}
                  >
                    {card.subtitle}
                  </div>
                )}
              </div>

              <div style={{opacity: cardContentOpacity}}>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12,
                    marginBottom: 24,
                    color: isLight ? JM_COLORS.inkDark : JM_COLORS.white,
                    fontSize: 38,
                    fontWeight: 800,
                  }}
                >
                  <span>{brandHandle}</span>
                  <span
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: 999,
                      background: JM_COLORS.verifiedBlue,
                      color: JM_COLORS.white,
                      fontSize: 20,
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    ✓
                  </span>
                </div>

                <div
                  style={{
                    display: 'flex',
                    justifyContent: actionGlyphs.length <= 3 ? 'center' : 'space-between',
                    gap: actionGlyphs.length <= 3 ? 44 : 0,
                    alignItems: 'center',
                  }}
                >
                  {actionGlyphs.map((sym) => {
                    const isReject = sym === '✕';
                    const activeReject = isReject && triggerDip > 0.05;
                    return (
                      <div
                        key={sym}
                        style={{
                          width: actionGlyphs.length <= 3 ? 124 : 112,
                          height: actionGlyphs.length <= 3 ? 124 : 112,
                          borderRadius: 999,
                          background: activeReject
                            ? JM_COLORS.white
                            : sym === '✓'
                              ? JM_COLORS.waGreen
                              : JM_COLORS.accentCore,
                          color: activeReject ? JM_COLORS.accentGold : JM_COLORS.white,
                          fontSize: 46,
                          fontWeight: 900,
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          transform: activeReject
                            ? `scale(${triggerDip.toFixed(3)})`
                            : undefined,
                          boxShadow: `0 12px 26px rgba(${JM_COLORS.accentRgb}, 0.30)`,
                        }}
                      >
                        {sym}
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
            {cur.t < 0.02 && (
              <AnimatedJmCursor
                fromX={760}
                fromY={1320}
                toX={actionGlyphs.length <= 3 ? (isLastRemaining ? 690 : 390) : 410}
                toY={1548}
                arriveStart={cardStart + 26}
                arriveEnd={card.swipeFrame - 12}
                clickFrame={card.swipeFrame - 6}
                hideFrame={card.swipeFrame + 6}
                rippleColor={isLastRemaining ? JM_COLORS.waGreen : JM_COLORS.accentCore}
              />
            )}
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};
```

---

## 8. Frosted Glass Folder → Floating iPhone → Unified Carried Symbol Interstitial (`GlassFolderCarry.tsx`)

CRITICAL FIX: **No broken ghost-bubble crossfade!** ONE persistent `<CarriedSymbolPill>` morphs smoothly (`opacity: 1`!) from top-right floating thought bubble (`210×136`, label/icon) straight into Beat's centered square-squircle hero showcase (`260×260`), wrapped by rotating cyan smear arcs & `SparkleCluster`! Also supports ANY topic `<JmIconKind>` (`'spark'`, `'brain'`, `'battery'`, `'leaf'`, `'heart'`, `'copy'`, etc.).

```tsx
export interface FolderAppItem {
  label: string;
  imageSrc?: string;
  iconKind?: JmIconKind;
  accentBg?: string;
}

export const GlassFolderAndCarriedSymbol: React.FC<{
  folderTitle: string;
  apps: FolderAppItem[];
  carriedIcon: JmIconKind;
  carriedLabel?: string;
  enterFrame: number;
  zoomOutFrame: number;
  slideAwayFrame: number;
  thoughtBubbleFrame: number;
  whipLeftFrame: number;
  symbolDissolveFrame: number;
  liveVideoNode: React.ReactNode;
}> = ({
  folderTitle,
  apps,
  carriedIcon,
  carriedLabel,
  enterFrame,
  zoomOutFrame,
  slideAwayFrame,
  thoughtBubbleFrame,
  whipLeftFrame,
  symbolDissolveFrame,
  liveVideoNode,
}) => {
  const frame = useCurrentFrame();
  const realShutter = useJmAccum();
  const whipId = 'jm-whip-' + useId().replace(/[^a-zA-Z0-9]/g, '');

  const folderGrow = easeInOutJuicyBounce(frame - enterFrame, 22, 1.03);
  const zoomOut = interpolate(frame, [zoomOutFrame, zoomOutFrame + 40], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.move,
  });
  const phoneSlideRight = interpolate(
    frame,
    [slideAwayFrame, slideAwayFrame + 32],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );

  const sampleWhipX = (f: number) =>
    -1180 *
    interpolate(f, [whipLeftFrame, whipLeftFrame + 28], [0, 1], {
      ...CLAMP,
      easing: JM_EASINGS.move,
    });
  const whipX = sampleWhipX(frame);
  const whipBlur = computeVelocityBlur({
    vx: whipX - sampleWhipX(frame - 1),
    deadZonePx: 8,
    shutterFactor: 0.42,
    maxBlurPx: 44,
    realShutterActive: realShutter,
  });

  // Floating previous-beat content card morph (1080x1920 -> 740x1340 rounded card)
  const cardMorph = interpolate(
    frame,
    [slideAwayFrame - 6, slideAwayFrame + 26],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );

  // Unified ONE-PIECE carry: bubble pops at (790, 270) -> glides & morphs to center (540, 960)
  const bubblePop = easeInOutJuicyBounce(frame - thoughtBubbleFrame, 20, 1.07);
  const carryT = interpolate(
    frame,
    [whipLeftFrame - 4, whipLeftFrame + 26],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );
  const exitSurge = interpolate(
    frame,
    [symbolDissolveFrame - 10, symbolDissolveFrame + 6],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.exit},
  );
  const symbolFade = interpolate(
    frame,
    [symbolDissolveFrame, symbolDissolveFrame + 6],
    [1, 0],
    {...CLAMP, easing: JM_EASINGS.moveSoft},
  );
  if (symbolFade <= 0.01) return null;

  const cx = interpolate(carryT, [0, 1], [810, 540]);
  const cy = interpolate(carryT, [0, 1], [290, 960]);
  const pillW = interpolate(carryT, [0, 1], [216, 268]);
  const pillH = interpolate(carryT, [0, 1], [140, 268]);
  const pillR = interpolate(carryT, [0, 1], [70, 66]);
  const iconSize = interpolate(carryT, [0, 1], [62, 126]);
  const smearOpacity = interpolate(
    carryT,
    [0.35, 0.85],
    [0, 1],
    CLAMP,
  ) * (1 - exitSurge * 0.7);
  const float = getAmbientFloat(frame, 19, 8, 2.2);
  const sheenPos = ((frame - enterFrame) * 3.5) % 240;

  return (
    <AbsoluteFill style={{fontFamily: JM_FONTS.ui, pointerEvents: 'none'}}>
      {whipBlur.active && (
        <svg width={0} height={0} style={{position: 'absolute'}}>
          <defs>
            <filter id={whipId} x="-30%" y="-5%" width="160%" height="110%">
              <feGaussianBlur stdDeviation={`${whipBlur.bx.toFixed(2)} 0`} />
            </filter>
          </defs>
        </svg>
      )}

      {/* Previous-beat content smoothly framing into vertical card & whipping left */}
      {cardMorph > 0.01 && whipX > -1170 && (
        <AbsoluteFill
          style={{
            justifyContent: 'center',
            alignItems: 'center',
            filter: whipBlur.active ? `url(#${whipId})` : undefined,
            transform: `translate3d(${whipX.toFixed(2)}px, 0, 0)`,
          }}
        >
          <div
            style={{
              position: 'relative',
              width: interpolate(cardMorph, [0, 1], [1080, 740]),
              height: interpolate(cardMorph, [0, 1], [1920, 1340]),
              borderRadius: interpolate(cardMorph, [0, 1], [0, 56]),
              overflow: 'hidden',
              boxShadow: `0 28px 60px rgba(15, 23, 42, ${(0.24 * cardMorph).toFixed(3)})`,
            }}
          >
            {liveVideoNode}
          </div>
        </AbsoluteFill>
      )}

      {/* Frosted iOS glass folder screen zooming out into floating phone */}
      {phoneSlideRight < 0.995 && (
        <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
          <div
            style={{
              position: 'relative',
              width: interpolate(zoomOut, [0, 1], [1080, 740]),
              height: interpolate(zoomOut, [0, 1], [1920, 1340]),
              borderRadius: interpolate(zoomOut, [0, 1], [0, 62]),
              overflow: 'hidden',
              background:
                `linear-gradient(155deg, ${JM_COLORS.accentCore} 0%, ${JM_COLORS.accentMid} 48%, ${JM_COLORS.accentGold} 100%)`,
              transform: `translate3d(${(1160 * phoneSlideRight).toFixed(2)}px, 0, 0) perspective(2000px) rotateX(0.01deg) scale(${(0.72 + 0.28 * folderGrow).toFixed(4)})`,
              opacity: interpolate(folderGrow, [0, 0.35], [0, 1], CLAMP),
              boxShadow: zoomOut > 0.08 ? '0 32px 72px rgba(10, 20, 40, 0.36)' : undefined,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 34,
            }}
          >
            {/* Blurred ambient home-screen app grid */}
            <div
              style={{
                position: 'absolute',
                inset: 0,
                pointerEvents: 'none',
                opacity: 0.42,
                filter: 'blur(22px)',
                display: 'grid',
                gridTemplateColumns: 'repeat(4, 140px)',
                gap: 44,
                justifyContent: 'center',
                alignContent: 'space-between',
                padding: '140px 70px',
              }}
            >
              {[
                JM_COLORS.accentGold, JM_COLORS.ivory, JM_COLORS.accentMid, JM_COLORS.accentBright,
                JM_COLORS.accentCore, JM_COLORS.accentGold, JM_COLORS.ivory, JM_COLORS.accentMid,
                JM_COLORS.accentBright, JM_COLORS.accentGold, JM_COLORS.ivory, JM_COLORS.accentMid,
              ].map((col, idx) => (
                <div
                  key={idx}
                  style={{width: 132, height: 132, borderRadius: 32, background: col}}
                />
              ))}
            </div>

            <div
              style={{
                position: 'relative',
                zIndex: 2,
                fontSize: 64,
                fontWeight: 700,
                color: JM_COLORS.white,
                textShadow: '0 4px 16px rgba(0, 0, 0, 0.16)',
              }}
            >
              {folderTitle}
            </div>

            <div
              style={{
                position: 'relative',
                zIndex: 2,
                width: 650,
                minHeight: 540,
                borderRadius: 72,
                padding: 46,
                background: 'rgba(255, 255, 255, 0.38)',
                backdropFilter: 'blur(30px)',
                border: '2px solid rgba(255, 255, 255, 0.56)',
                boxShadow: 'inset 0 2px 18px rgba(255,255,255,0.45)',
                overflow: 'hidden',
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: 30,
                alignContent: 'start',
              }}
            >
              {/* Animated glass sheen sweep across folder surface */}
              <div
                style={{
                  position: 'absolute',
                  top: -120,
                  left: `${sheenPos - 60}%`,
                  width: '45%',
                  height: '160%',
                  background:
                    'linear-gradient(105deg, transparent 0%, rgba(255,255,255,0.28) 50%, transparent 100%)',
                  transform: 'rotate(16deg)',
                  pointerEvents: 'none',
                }}
              />
              {apps.map((app, i) => {
                const m = getJuicyBounceMotion({
                  frame,
                  startFrame: enterFrame + 6 + i * 4,
                  durationFrames: 20,
                  fromScale: 0.55,
                  fromRotateDeg: -6,
                  fromY: 22,
                  floatSeed: i + 30,
                });
                return (
                  <div
                    key={`${app.label}-${i}`}
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      gap: 10,
                      ...m,
                    }}
                  >
                    <div
                      style={{
                        width: 148,
                        height: 148,
                        borderRadius: 36,
                        overflow: 'hidden',
                        background:
                          app.accentBg ??
                          `linear-gradient(145deg, ${JM_COLORS.accentMid}, ${JM_COLORS.accentCore})`,
                        boxShadow: '0 14px 28px rgba(15, 23, 42, 0.2)',
                        border: '2px solid rgba(255,255,255,0.68)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                      }}
                    >
                      {app.imageSrc ? (
                        <Img
                          src={app.imageSrc}
                          style={{width: '100%', height: '100%', objectFit: 'cover'}}
                        />
                      ) : (
                        <JmVectorIcon
                          kind={app.iconKind ?? 'spark'}
                          size={70}
                          color={JM_COLORS.white}
                          animatePhase={frame + i * 7}
                        />
                      )}
                    </div>
                    <span
                      style={{
                        fontSize: 22,
                        fontWeight: 700,
                        color: JM_COLORS.white,
                        textShadow: '0 2px 8px rgba(0,0,0,0.22)',
                      }}
                    >
                      {app.label}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* ONE UNIFIED CARRIED SYMBOL: 100% opaque throughout! Thought bubble -> Center showcase */}
      {frame >= thoughtBubbleFrame && (
        <div
          style={{
            position: 'absolute',
            left: cx,
            top: cy,
            opacity: interpolate(bubblePop, [0, 0.28], [0, 1], CLAMP) * symbolFade,
            transform: `translate(-50%, -50%) translate3d(0, ${float.y.toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg) rotate(${(-5 * (1 - carryT) + float.rotate * 1.4).toFixed(2)}deg) scale(${((0.4 + 0.6 * bubblePop) * (1 + 0.36 * exitSurge)).toFixed(4)})`,
          }}
        >
          {/* Ambient radial aura halo */}
          {carryT > 0.25 && (
            <div
              style={{
                position: 'absolute',
                left: '50%',
                top: '50%',
                width: 480,
                height: 480,
                borderRadius: 999,
                transform: `translate(-50%, -50%) scale(${(0.92 + Math.sin(frame * 0.14) * 0.1).toFixed(3)})`,
                background: `radial-gradient(circle, rgba(${JM_COLORS.accentRgb}, ${(0.28 * carryT).toFixed(3)}) 0%, transparent 70%)`,
              }}
            />
          )}

          {/* Swirling cyan smear arcs rotating smoothly around center */}
          {smearOpacity > 0.02 && (
            <svg
              width={440}
              height={440}
              viewBox="0 0 440 440"
              style={{
                position: 'absolute',
                left: '50%',
                top: '50%',
                opacity: smearOpacity,
                transform: `translate(-50%, -50%) rotate(${((frame - whipLeftFrame) * 3.8).toFixed(1)}deg)`,
                pointerEvents: 'none',
              }}
            >
              <path
                d="M 65 220 A 155 155 0 0 1 340 105"
                fill="none"
                stroke={JM_COLORS.accentMid}
                strokeWidth={26}
                strokeLinecap="round"
              />
              <path
                d="M 375 215 A 145 145 0 0 1 135 355"
                fill="none"
                stroke={JM_COLORS.accentGold}
                strokeWidth={16}
                strokeLinecap="round"
              />
            </svg>
          )}

          <div
            style={{
              width: pillW,
              height: pillH,
              borderRadius: pillR,
              background: `linear-gradient(145deg, ${JM_COLORS.accentMid}, ${JM_COLORS.accentCore})`,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8,
              boxShadow: `0 26px 56px rgba(${JM_COLORS.accentRgb}, 0.36)`,
              border: '2px solid rgba(255,255,255,0.45)',
            }}
          >
            <JmVectorIcon
              kind={carriedIcon}
              size={iconSize}
              color={JM_COLORS.white}
              animatePhase={frame}
            />
            {carriedLabel && carryT > 0.65 && (
              <span
                style={{
                  fontSize: 28,
                  fontWeight: 800,
                  color: JM_COLORS.white,
                  opacity: interpolate(carryT, [0.65, 1], [0, 1], CLAMP),
                }}
              >
                {carriedLabel}
              </span>
            )}
          </div>

          {carryT < 0.4 && (
            <div
              style={{
                width: 32,
                height: 32,
                borderRadius: 999,
                background: JM_COLORS.accentCore,
                marginLeft: 26,
                marginTop: 8,
                opacity: 1 - carryT * 2.5,
              }}
            />
          )}

          {carryT > 0.6 && (
            <SparkleCluster
              frame={frame}
              startFrame={whipLeftFrame + 16}
              color={JM_COLORS.accentGold}
              size={38}
            />
          )}
        </div>
      )}
    </AbsoluteFill>
  );
};
```

---

## 9. Adaptive Pause Bar (`PauseBar.tsx`)

- `AdaptivePauseBar`: Smooth progress sweep + mini waveform micro-bars + smooth physics tumble/gravity drop (`gravityFall`).

```tsx
export const AdaptivePauseBar: React.FC<{
  mode?: 'pause-routine' | 'media-scrubber';
  pillText?: string;
  icons?: JmIconKind[];
  startFrame: number;
  pauseFrame: number;
  dropStartFrame: number;
  endFrame: number;
  topPx?: number;
}> = ({
  mode = 'pause-routine',
  pillText = 'Rutinitas Harian',
  icons = ['clock', 'target', 'pause', 'bolt', 'spark'],
  startFrame,
  pauseFrame,
  dropStartFrame,
  endFrame,
  topPx = 1285,
}) => {
  const frame = useCurrentFrame();
  if (frame < startFrame || frame > endFrame) return null;

  const enter = easeInOutJuicyBounce(frame - startFrame, 22, 1.04);
  const progress =
    frame < pauseFrame
      ? interpolate(frame, [startFrame, pauseFrame], [0.08, 0.54], CLAMP)
      : 0.54 +
        0.16 *
          interpolate(frame, [pauseFrame, dropStartFrame], [0, 1], {
            ...CLAMP,
            easing: JM_EASINGS.moveSoft,
          });

  const barFade = interpolate(frame, [dropStartFrame + 22, endFrame], [1, 0], {
    ...CLAMP,
    easing: JM_EASINGS.moveSoft,
  });

  return (
    <div
      style={{
        position: 'absolute',
        top: topPx,
        left: 95,
        right: 95,
        opacity: enter * barFade,
        transform: `translate3d(0, ${((1 - enter) * 28).toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg)`,
        pointerEvents: 'none',
        fontFamily: JM_FONTS.ui,
      }}
    >
      {mode === 'pause-routine' && pillText && (
        <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14}}>
          <div
            style={{
              background: 'rgba(20, 27, 36, 0.56)',
              backdropFilter: 'blur(14px)',
              border: '1.5px solid rgba(255,255,255,0.28)',
              padding: '8px 20px',
              borderRadius: 999,
              color: JM_COLORS.white,
              fontSize: 22,
              fontWeight: 700,
              display: 'flex',
              alignItems: 'center',
              gap: 10,
            }}
          >
            <span
              style={{
                width: 10,
                height: 10,
                borderRadius: 999,
                background: frame >= dropStartFrame ? JM_COLORS.accentGold : JM_COLORS.waGreen,
                boxShadow: '0 0 10px currentColor',
              }}
            />
            <span>{pillText}</span>
          </div>
          <div style={{color: JM_COLORS.white, fontSize: 22, fontWeight: 700, opacity: 0.88}}>
            {frame >= dropStartFrame ? 'PAUSED' : '00:0' + Math.min(9, Math.max(1, Math.floor((frame - startFrame) / 36)))}
          </div>
        </div>
      )}

      {/* Glowing progress scrubber rail */}
      <div
        style={{
          position: 'relative',
          height: 10,
          borderRadius: 999,
          background: 'rgba(255,255,255,0.42)',
          boxShadow: '0 6px 14px rgba(0,0,0,0.2)',
        }}
      >
        <div
          style={{
            width: `${(progress * 100).toFixed(2)}%`,
            height: '100%',
            borderRadius: 999,
            background: `linear-gradient(90deg, ${JM_COLORS.accentBright}, ${JM_COLORS.white})`,
          }}
        />
        <div
          style={{
            position: 'absolute',
            left: `${(progress * 100).toFixed(2)}%`,
            top: -8,
            width: 26,
            height: 26,
            borderRadius: 999,
            background: JM_COLORS.accentGold,
            border: '3px solid #FFFFFC',
            transform: 'translateX(-50%)',
            boxShadow: `0 0 16px rgba(${JM_COLORS.accentRgb}, 0.85)`,
          }}
        />
      </div>

      {/* Glass pill tokens detaching with gravity stagger */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginTop: 26,
          padding: '0 14px',
        }}
      >
        {icons.map((icon, i) => {
          const offsetF = [0, 5, 10, 15, 21][i] ?? i * 5;
          const fall = interpolate(
            frame,
            [dropStartFrame + offsetF, dropStartFrame + offsetF + 30],
            [0, 1],
            {...CLAMP, easing: JM_EASINGS.gravityFall},
          );
          const isCenter = i === Math.floor(icons.length / 2);
          return (
            <div
              key={`${icon}-${i}`}
              style={{
                width: isCenter ? 84 : 66,
                height: isCenter ? 84 : 66,
                borderRadius: isCenter ? 26 : 20,
                background: isCenter
                  ? `linear-gradient(135deg, ${JM_COLORS.accentMid}, ${JM_COLORS.accentCore})`
                  : 'rgba(20, 27, 36, 0.56)',
                backdropFilter: 'blur(12px)',
                border: '1.5px solid rgba(255,255,255,0.4)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                boxShadow: '0 10px 22px rgba(0,0,0,0.28)',
                opacity: 1 - fall * 0.92,
                transform: `translate3d(${((i - 2) * 32 * fall).toFixed(2)}px, ${(560 * fall).toFixed(2)}px, 0) rotate(${((i % 2 === 0 ? 1 : -1) * 44 * fall).toFixed(2)}deg) scale(${(1 - 0.18 * fall).toFixed(3)})`,
              }}
            >
              <JmVectorIcon
                kind={icon}
                size={isCenter ? 42 : 32}
                color={JM_COLORS.white}
                animatePhase={frame + i * 6}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
};

```

---

## 10. Adaptive Mid-Film Stage + Continuous `2160px` Panoramic Wave Ride & SVG-to-Capsule Morph (`AdaptiveStages.tsx`)

Choose ONE adaptive bridge inside `ContinuousStageToWavePan` (`x: 0..1080` → `x: 1080..2160`) based on script meaning:
- **`CalmFocusToEnergyStage`** (Mental Health, Productivity, Habits, Wellness, Fitness, Performance):
  - 3D-tilted Frosted Focus Card (`"Momen Tenang"`) floats softly, cursor/halo triggers, its glowing radial Apple ring **expands smoothly (`clipPath: circle(...)`)** into a **Juicy Cyan Liquid Energy Gauge (`22% → 92%`)** with bubbling droplets & rising `WaveNumber`, pulls back into a vertical Apple card, and hands off horizontally into `ContinuousWaveLandscape`!
- **`CalendarToMapRadarStage`** (Schedules, Travel, Delivery, Deadlines, Local Business, Strategy):
  - 3D Calendar's active red date badge **expands radially (`clipPath: circle(...)`)** into the Map Radar (ZERO bare fade!), and the 2.5D cyan box **cross-morphs smoothly** (`morphOverlap: 12f`) into the red target reticle (ZERO ternary instant swap!).
- **CRITICAL CONTINUITY IN `ContinuousWaveLandscape`:**
  - Camera pans X AND **rides gently along Y** following the wave curve crests!
  - Glowing orb tracer glides smoothly along the SVG Bezier crest lighting up each **script-adaptive `<JmVectorIcon>` milestone** (`sun`, `heart`, `clock`, `target`, `battery`, `play`, etc.)!
  - At `waveCollapseFrame`, the actual wave SVG path **flattens smoothly to `y=960` and shrinks horizontally to `440px` while color-cross-fading into the dark rounded capsule** (ZERO floating detached black bar over semi-transparent cyan curve!).

```tsx
export interface WaveNodeItem {
  x: number;
  y: number;
  word: string;
  iconKind?: JmIconKind;
  showBadge?: boolean;
}

const evalCubicWaveY = (x: number, s1: number, s2: number, s3: number): number => {
  // Smooth continuous terrain height aligned with panoramic wave path
  const u = Math.max(0, Math.min(1, (x + 60) / 1220));
  if (u < 0.42) {
    const t = u / 0.42;
    return 540 + s1 + (580 - s1 * 2) * (t * t * (3 - 2 * t));
  }
  const t = (u - 0.42) / 0.58;
  return 1120 - s1 + (-300 + s2) * Math.sin(t * Math.PI * 0.9) + s3 * 0.4;
};

export const ContinuousWaveLandscape: React.FC<{
  leftStage: React.ReactNode;
  waveNodes: WaveNodeItem[];
  panStartFrame: number;
  panDurationFrames?: number;
  waveCollapseFrame: number;
}> = ({
  leftStage,
  waveNodes,
  panStartFrame,
  panDurationFrames = 60,
  waveCollapseFrame,
}) => {
  const frame = useCurrentFrame();
  const realShutter = useJmAccum();
  const panBlurId = 'jm-wave-pan-' + useId().replace(/[^a-zA-Z0-9]/g, '');

  const sampleWorldX = (f: number) =>
    -1080 *
    interpolate(f, [panStartFrame, panStartFrame + panDurationFrames], [0, 1], {
      ...CLAMP,
      easing: JM_EASINGS.move,
    });

  const worldX = sampleWorldX(frame);
  const panProg = -worldX / 1080;
  // Subtle cinematic Y camera ride dipping into crest & rising onto payoff
  const worldY = Math.sin(panProg * Math.PI) * -58;

  const panBlur = computeVelocityBlur({
    vx: worldX - sampleWorldX(frame - 1),
    deadZonePx: 8,
    shutterFactor: 0.36,
    maxBlurPx: 36,
    realShutterActive: realShutter,
  });

  const collapse = interpolate(
    frame,
    [waveCollapseFrame, waveCollapseFrame + 24],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );
  const flatT = interpolate(collapse, [0, 0.72], [0, 1], CLAMP);

  // Morph SVG control points smoothly into horizontal flat baseline at y = 960 ahead of dark capsule
  const m = (val: number, flat = 960) => val + (flat - val) * flatT;
  const waveSway1 = Math.sin(frame * 0.062) * 32 * (1 - flatT);
  const waveSway2 = Math.cos(frame * 0.052) * 36 * (1 - flatT);
  const waveSway3 = Math.sin(frame * 0.070 + 1.4) * 28 * (1 - flatT);

  const pathD = `M -60 ${m(540 + waveSway1).toFixed(1)} C 140 ${m(240 - waveSway2).toFixed(1)} 240 ${m(1180 + waveSway3).toFixed(1)} 440 ${m(1120 - waveSway1).toFixed(1)} C 640 ${m(1060 + waveSway2).toFixed(1)} 720 ${m(620 - waveSway3).toFixed(1)} 920 ${m(820 + waveSway1).toFixed(1)} C 1020 ${m(920 - waveSway2).toFixed(1)} 1100 ${m(1240 + waveSway3).toFixed(1)} 1160 ${m(1320 - waveSway1).toFixed(1)}`;
  const areaD = `${pathD} L 1160 ${m(1940, 978).toFixed(1)} L -60 ${m(1940, 978).toFixed(1)} Z`;

  // Animated glowing crest tracer orb traveling along wave
  const tracerX = interpolate(
    frame,
    [panStartFrame + 16, waveCollapseFrame - 6],
    [60, 980],
    CLAMP,
  );
  const tracerY = m(evalCubicWaveY(tracerX, waveSway1, waveSway2, waveSway3));

  return (
    <AbsoluteFill style={{pointerEvents: 'none', overflow: 'hidden'}}>
      {panBlur.active && (
        <svg width={0} height={0} style={{position: 'absolute'}}>
          <defs>
            <filter id={panBlurId} x="-15%" y="0%" width="130%" height="100%">
              <feGaussianBlur stdDeviation={`${panBlur.bx.toFixed(2)} 0`} />
            </filter>
          </defs>
        </svg>
      )}

      <div
        style={{
          position: 'absolute',
          inset: 0,
          width: 2160,
          height: 1920,
          filter: panBlur.active ? `url(#${panBlurId})` : undefined,
          transform: `translate3d(${worldX.toFixed(2)}px, ${worldY.toFixed(2)}px, 0)`,
          fontFamily: JM_FONTS.ui,
        }}
      >
        {/* STAGE A (x: 0..1080): Script-Adaptive Left Stage */}
        <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}}>
          {leftStage}
        </div>

        {/* STAGE B (x: 1080..2160): Glowing Cyan Wave Landscape + Adaptive Nodes */}
        <div
          style={{
            position: 'absolute',
            left: 1080,
            top: 0,
            width: 1080,
            height: 1920,
            overflow: 'hidden',
          }}
        >
          {/* SVG wave physically flattens & narrows horizontally straight into the Dark Pill Anchor */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              opacity: 1 - interpolate(collapse, [0.65, 1], [0, 1], CLAMP),
              transform: `scaleX(${interpolate(collapse, [0, 1], [1, 0.40]).toFixed(4)})`,
              transformOrigin: '50% 50%',
            }}
          >
            <svg
              width={1080}
              height={1920}
              viewBox="0 0 1080 1920"
              style={{
                maskImage: 'linear-gradient(90deg, transparent 0%, black 12%, black 100%)',
                WebkitMaskImage: 'linear-gradient(90deg, transparent 0%, black 12%, black 100%)',
              }}
            >
              <defs>
                <linearGradient id="jm-wave-fill-v3" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={JM_COLORS.accentCore} stopOpacity={0.88 * (1 - collapse * 0.7)} />
                  <stop offset="62%" stopColor={JM_COLORS.accentMid} stopOpacity={0.44 * (1 - collapse)} />
                  <stop offset="100%" stopColor={JM_COLORS.canvasMid} stopOpacity={0} />
                </linearGradient>
              </defs>
              <path d={areaD} fill="url(#jm-wave-fill-v3)" />
              <path
                d={pathD}
                fill="none"
                stroke={JM_COLORS.accentCore}
                strokeWidth={interpolate(collapse, [0, 1], [10, 36])}
                strokeLinecap="round"
              />
              {collapse < 0.45 && (
                <circle
                  cx={tracerX}
                  cy={tracerY}
                  r={14}
                  fill={JM_COLORS.white}
                  stroke={JM_COLORS.accentCore}
                  strokeWidth={6}
                  opacity={1 - collapse * 2.2}
                />
              )}
            </svg>

            {waveNodes.map((node, idx) => {
              const nodeMotion = getJuicyBounceMotion({
                frame,
                startFrame: panStartFrame + 24 + idx * 20,
                durationFrames: 24,
                exitStartFrame: waveCollapseFrame - 6,
                exitDurationFrames: 12,
                fromScale: 0.7,
                fromRotateDeg: idx % 2 === 0 ? -4 : 4,
                fromY: 26,
                floatSeed: idx + 40,
              });
              if (nodeMotion.opacity <= 0.01) return null;
              return (
                <div
                  key={`${node.word}-${idx}`}
                  style={{
                    position: 'absolute',
                    left: node.x,
                    top: node.y,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    gap: 14,
                    ...nodeMotion,
                  }}
                >
                  {node.showBadge && (
                    <div
                      style={{
                        width: 112,
                        height: 112,
                        borderRadius: 30,
                        background: `linear-gradient(145deg, ${JM_COLORS.accentMid}, ${JM_COLORS.accentCore})`,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        boxShadow: `0 18px 36px rgba(${JM_COLORS.accentRgb}, 0.34)`,
                        border: '2px solid rgba(255,255,255,0.48)',
                      }}
                    >
                      <JmVectorIcon
                        kind={node.iconKind ?? 'spark'}
                        size={54}
                        color={JM_COLORS.white}
                        animatePhase={frame + idx * 9}
                      />
                    </div>
                  )}
                  <div
                    style={{
                      fontSize: 42,
                      fontWeight: 800,
                      color: JM_COLORS.inkWarm,
                      letterSpacing: '-0.02em',
                    }}
                  >
                    {node.word}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Seamless color-blending capsule spawned right as SVG curve flattens at (540, 960) */}
          {collapse > 0.62 && (
            <div
              style={{
                position: 'absolute',
                left: 540,
                top: 960,
                width: interpolate(collapse, [0.62, 1], [480, 440], CLAMP),
                height: interpolate(collapse, [0.62, 1], [24, 42], CLAMP),
                borderRadius: 999,
                background: `linear-gradient(90deg, ${JM_COLORS.widgetBgTop}, ${JM_COLORS.widgetBgBottom})`,
                boxShadow: `0 0 ${(22 * (1 - collapse * 0.7)).toFixed(1)}px ${JM_COLORS.accentCore}`,
                transform: 'translate(-50%, -50%)',
                opacity: interpolate(collapse, [0.62, 0.92], [0, 1], CLAMP),
              }}
            />
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/**
 * Adaptive Energy/Calm Apple Stage for wellness, mindset, battery, focus & productivity scripts.
 * Morphs radially from a 3D Frosted Focus Card into an animated Cyan Energy Ring & Liquid Gauge!
 */
export const CalmFocusToEnergyStage: React.FC<{
  focusPill: string;
  focusTitle: string;
  weekdaysOrSteps: string[];
  activeStepIdx?: number;
  energyTitle: string;
  targetPercent?: number;
  statusTags?: string[];
  cardStartFrame: number;
  energyRevealFrame: number;
  pullbackFrame: number;
}> = ({
  focusPill,
  focusTitle,
  weekdaysOrSteps,
  activeStepIdx = 2,
  energyTitle,
  targetPercent = 92,
  statusTags = ['Tenang', 'Fokus', 'Terisi'],
  cardStartFrame,
  energyRevealFrame,
  pullbackFrame,
}) => {
  const frame = useCurrentFrame();
  const calEnter = easeInOutJuicyBounce(frame - cardStartFrame, 30, 1.04);
  const irisT = interpolate(frame, [energyRevealFrame, energyRevealFrame + 28], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.move,
  });
  const fillT = interpolate(
    frame,
    [energyRevealFrame + 8, pullbackFrame + 28],
    [0, 1],
    {
      ...CLAMP,
      easing: JM_EASINGS.moveSoft,
    },
  );
  const pullback = interpolate(frame, [pullbackFrame, pullbackFrame + 32], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.move,
  });

  const float = getAmbientFloat(frame, 29, 8, 1.2);
  const pct = Math.round(18 + (targetPercent - 18) * fillT);
  const gaugeCirc = 2 * Math.PI * 190;
  const gaugeDash = gaugeCirc * (1 - (pct / 100));
  const stepSwept = Math.min(
    activeStepIdx,
    Math.max(
      0,
      Math.floor(
        interpolate(
          frame,
          [cardStartFrame + 14, energyRevealFrame - 12],
          [0, activeStepIdx + 0.99],
          CLAMP,
        ),
      ),
    ),
  );
  const ringOrbit = (frame - energyRevealFrame) * 0.9;

  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', fontFamily: JM_FONTS.ui}}>
      <div
        style={{
          position: 'relative',
          width: interpolate(pullback, [0, 1], [1080, 740]),
          height: interpolate(pullback, [0, 1], [1920, 1340]),
          borderRadius: interpolate(pullback, [0, 1], [0, 56]),
          overflow: 'hidden',
          boxShadow: pullback > 0.05 ? `0 30px 64px rgba(18, 28, 42, ${(0.32 * pullback).toFixed(3)})` : undefined,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        {/* Base Layer 1: 3D-tilted Apple Focus / Pause Card */}
        {irisT < 0.98 && (
          <div
            style={{
              position: 'relative',
              width: 600,
              padding: '44px 46px',
              borderRadius: 46,
              background: JM_COLORS.surfaceHi,
              border: `2px solid ${JM_COLORS.border}`,
              boxShadow: '0 26px 56px rgba(0, 0, 0, 0.42)',
              opacity: calEnter,
              transform: `translate3d(0, ${float.y.toFixed(2)}px, 0) perspective(1000px) rotateY(${(-12 * (1 - irisT) + float.rotate * 2).toFixed(2)}deg) rotateX(${(7 * (1 - irisT)).toFixed(2)}deg) scale(${((0.86 + 0.14 * calEnter) * (1 + 0.35 * irisT)).toFixed(4)})`,
            }}
          >
            <div style={{color: JM_COLORS.accentGold, fontWeight: 800, fontSize: 22, letterSpacing: '0.06em'}}>
              {focusPill}
            </div>
            <div style={{color: JM_COLORS.inkDark, fontWeight: 800, fontSize: 58, margin: '8px 0 22px'}}>
              {focusTitle}
            </div>
            <div style={{display: 'flex', justifyContent: 'space-between', fontSize: 24, fontWeight: 700}}>
              {weekdaysOrSteps.map((s, idx) => (
                <span
                  key={`${s}-${idx}`}
                  style={{
                    padding: '8px 15px',
                    borderRadius: 999,
                    background: idx === stepSwept ? JM_COLORS.accentCore : 'rgba(255, 255, 252, 0.08)',
                    color: idx === stepSwept ? JM_COLORS.white : JM_COLORS.inkMuted,
                    transform: idx === stepSwept ? 'scale(1.08)' : undefined,
                  }}
                >
                  {s}
                </span>
              ))}
            </div>
          </div>
        )}

        {irisT < 0.95 && (
          <AnimatedJmCursor
            fromX={840}
            fromY={1260}
            toX={540}
            toY={1028}
            arriveStart={cardStartFrame + 22}
            arriveEnd={energyRevealFrame - 10}
            clickFrame={energyRevealFrame - 6}
            hideFrame={energyRevealFrame + 4}
          />
        )}

        {/* Base Layer 2: Radial Iris Expansion into Cyan Apple Energy Ring Gauge */}
        {irisT > 0.01 && (
          <AbsoluteFill
            style={{
              background: `linear-gradient(165deg, ${JM_COLORS.canvasTop} 0%, ${JM_COLORS.canvasMid} 45%, ${JM_COLORS.canvasBottom} 100%)`,
              clipPath: `circle(${(irisT * 125).toFixed(2)}% at 50% 50%)`,
              justifyContent: 'center',
              alignItems: 'center',
              gap: 34,
            }}
          >
            {[0, 1, 2, 3, 4].map((pIdx) => {
              const px = 180 + pIdx * 175 + Math.sin(frame * 0.04 + pIdx) * 28;
              const py = 1580 - (((frame - energyRevealFrame) * (2.6 + pIdx * 0.35) + pIdx * 240) % 1280);
              return (
                <div
                  key={pIdx}
                  style={{
                    position: 'absolute',
                    left: px,
                    top: py,
                    width: 16 + (pIdx % 3) * 8,
                    height: 16 + (pIdx % 3) * 8,
                    borderRadius: 999,
                    background: pIdx % 2 === 0 ? JM_COLORS.accentGold : JM_COLORS.accentCore,
                    opacity: 0.16,
                  }}
                />
              );
            })}
            <div
              style={{
                background: `rgba(${JM_COLORS.accentRgb}, 0.12)`,
                color: JM_COLORS.accentGold,
                fontSize: 34,
                fontWeight: 800,
                padding: '12px 32px',
                borderRadius: 999,
                transform: `scale(${(0.85 + 0.15 * irisT).toFixed(4)})`,
              }}
            >
              {energyTitle}
            </div>

            <div style={{position: 'relative', width: 440, height: 440, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              {/* Ambient radar pulse ring */}
              <div
                style={{
                  position: 'absolute',
                  width: 440,
                  height: 440,
                  borderRadius: 999,
                  border: `3px solid rgba(${JM_COLORS.accentRgb}, 0.25)`,
                  transform: `scale(${(1.0 + Math.sin(frame * 0.1) * 0.08).toFixed(4)})`,
                }}
              />
              <svg width={440} height={440} viewBox="0 0 440 440" style={{transform: `rotate(${(-90 + ringOrbit).toFixed(2)}deg)`}}>
                <defs>
                  <linearGradient id="jm-energy-ring" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor={JM_COLORS.accentGold} />
                    <stop offset="100%" stopColor={JM_COLORS.accentCore} />
                  </linearGradient>
                </defs>
                <circle cx={220} cy={220} r={190} fill="none" stroke={`rgba(${JM_COLORS.accentRgb}, 0.14)`} strokeWidth={32} />
                <circle
                  cx={220}
                  cy={220}
                  r={190}
                  fill="none"
                  stroke="url(#jm-energy-ring)"
                  strokeWidth={32}
                  strokeLinecap="round"
                  strokeDasharray={gaugeCirc}
                  strokeDashoffset={gaugeDash}
                />
              </svg>
              <div style={{position: 'absolute', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6}}>
                <JmVectorIcon kind="battery" size={56} color={JM_COLORS.accentGold} animatePhase={frame} />
                <div style={{fontSize: 96, fontWeight: 900, color: JM_COLORS.inkDark, letterSpacing: '-0.04em', lineHeight: 1}}>
                  {pct}%
                </div>
              </div>
            </div>

            <div style={{display: 'flex', gap: 16}}>
              {statusTags.map((tag, i) => {
                const tagPop = easeInOutJuicyBounce(frame - (energyRevealFrame + 18 + i * 10), 20, 1.06);
                return (
                  <div
                    key={tag}
                    style={{
                      padding: '10px 24px',
                      borderRadius: 999,
                      background: i === statusTags.length - 1 ? JM_COLORS.waGreen : JM_COLORS.white,
                      color: i === statusTags.length - 1 ? JM_COLORS.white : JM_COLORS.inkDark,
                      fontSize: 26,
                      fontWeight: 700,
                      boxShadow: '0 10px 24px rgba(16, 28, 46, 0.1)',
                      opacity: tagPop,
                      transform: `scale(${(0.75 + 0.25 * tagPop).toFixed(3)})`,
                    }}
                  >
                    {tag}
                  </div>
                );
              })}
            </div>
          </AbsoluteFill>
        )}
      </div>
    </AbsoluteFill>
  );
};
```

---

## 11. Dark Aurora Payoff Card (`DarkAuroraPayoffCard.tsx`)

CRITICAL FIXES:
1. **Animated 3-zone Aurora mesh gradient** inside the header (`accentCore / accentGold / ivory` slowly breathing & shimmering instead of static stripes!).
2. **Micro-animated pointer** clicking sequentially down the toggle list + **squish-and-stretch iOS toggle thumbs** (thumb widens gracefully mid-slide!).
3. **Aperture reveal of the NEXT beat:** UI rows blur & clear in the first `12f` of `portalZoom` while the dark glass aperture zooms outward and reveals `nextBeatNode` (the next beat's content, already laid out); there is no host studio in faceless-explainer.

```tsx
export interface TogglePayoffRow {
  label: string;
  accentColor: string;
  toggleOnFrame: number;
  isChevron?: boolean;
}

export const DarkAuroraPayoffCard: React.FC<{
  headerTitle: string;
  rows: TogglePayoffRow[];
  startFrame: number;
  portalZoomFrame: number;
  nextBeatNode?: React.ReactNode;
}> = ({headerTitle, rows, startFrame, portalZoomFrame, nextBeatNode}) => {
  const frame = useCurrentFrame();
  const local = frame - startFrame;
  if (local < 0) return null;

  const expand = easeInOutJuicyBounce(local, 28, 1.03);
  const contentIn = interpolate(local, [10, 24], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.enterSnap,
  });

  const portal = interpolate(
    frame,
    [portalZoomFrame, portalZoomFrame + 36],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );
  if (frame > portalZoomFrame + 37) return null;

  // Rows clear smoothly inside first 24% of portal so the next-beat aperture never double-ghosts the card
  const uiFadeOut = interpolate(portal, [0, 0.24], [1, 0], CLAMP);
  const uiBlurOut = interpolate(portal, [0, 0.24], [0, 12], CLAMP);
  const nextReveal = interpolate(
    frame,
    [portalZoomFrame + 10, portalZoomFrame + 28],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.moveSoft},
  );

  const float = getAmbientFloat(frame, 31, 4.0, 0.35);
  const floatWeight = 1 - portal;

  const baseW = interpolate(expand, [0, 1], [440, 690]);
  const baseH = interpolate(expand, [0, 1], [42, 676]);
  const baseR = interpolate(expand, [0, 1], [21, 64]);

  const cardW = interpolate(portal, [0, 1], [baseW, 1080]);
  const cardH = interpolate(portal, [0, 1], [baseH, 1920]);
  const cardR = interpolate(portal, [0, 1], [baseR, 0]);
  const pad = interpolate(portal, [0, 1], [36, 0]);

  const auroraShiftX = Math.sin(frame * 0.04) * 32;
  const auroraShiftY = Math.cos(frame * 0.032) * 18;

  // Sequential click cursor traveling down right-hand switch column
  const firstClick = rows[0]?.toggleOnFrame ?? startFrame + 32;
  const lastClick = rows[rows.length - 1]?.toggleOnFrame ?? portalZoomFrame - 12;
  const activeIdx = Math.min(
    rows.length - 1,
    Math.max(0, rows.filter((r) => frame >= r.toggleOnFrame - 8).length - 1),
  );
  const targetCursorY = 1005 + activeIdx * 84;

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'center',
        alignItems: 'center',
        fontFamily: JM_FONTS.ui,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          position: 'relative',
          width: cardW,
          height: cardH,
          borderRadius: cardR,
          background: `linear-gradient(180deg, ${JM_COLORS.widgetBgTop} 0%, ${JM_COLORS.widgetBgBottom} 100%)`,
          boxShadow: `0 36px 76px rgba(15, 23, 38, ${(0.36 * (1 - portal)).toFixed(3)})`,
          border: portal < 0.3 ? '1.5px solid rgba(255,255,255,0.16)' : undefined,
          overflow: 'hidden',
          padding: pad,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          transform: `translate3d(0, ${(float.y * floatWeight).toFixed(2)}px, 0) perspective(2000px) rotateX(0.01deg) rotate(${(float.rotate * floatWeight).toFixed(2)}deg)`,
        }}
      >
        {nextBeatNode && nextReveal > 0.01 && (
          <AbsoluteFill
            style={{
              opacity: nextReveal,
              transform: `scale(${(1.10 - 0.10 * nextReveal).toFixed(4)})`,
              filter: nextReveal < 0.9 ? `blur(${(8 * (1 - nextReveal)).toFixed(2)}px)` : undefined,
              pointerEvents: 'none',
            }}
          >
            {nextBeatNode}
          </AbsoluteFill>
        )}

        {/* Animated 3-zone aurora purple-cyan-mint glass header */}
        <div
          style={{
            position: 'relative',
            zIndex: 2,
            height: 224,
            borderRadius: 36,
            background: JM_COLORS.widgetBgBottom,
            overflow: 'hidden',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            opacity: contentIn * uiFadeOut,
            filter: uiBlurOut > 0.3 ? `blur(${uiBlurOut.toFixed(1)}px)` : undefined,
            transform: `scale(${(1 - 0.08 * portal).toFixed(4)})`,
            boxShadow: '0 14px 38px rgba(77, 237, 133, 0.24)',
          }}
        >
          <div
            style={{
              position: 'absolute',
              inset: -40,
              background: `
                radial-gradient(circle at ${(22 + auroraShiftX * 0.25).toFixed(1)}% ${(45 + auroraShiftY * 0.2).toFixed(1)}%, ${JM_COLORS.widgetPurple} 0%, transparent 55%),
                radial-gradient(circle at ${(52 - auroraShiftX * 0.2).toFixed(1)}% ${(55 - auroraShiftY * 0.25).toFixed(1)}%, ${JM_COLORS.widgetCyan} 0%, transparent 55%),
                radial-gradient(circle at ${(82 + auroraShiftX * 0.15).toFixed(1)}% ${(48 + auroraShiftY * 0.3).toFixed(1)}%, ${JM_COLORS.widgetMint} 0%, transparent 55%)
              `,
              filter: 'blur(12px)',
            }}
          />
          <span
            style={{
              position: 'relative',
              zIndex: 2,
              fontSize: 64,
              fontWeight: 800,
              color: JM_COLORS.white,
              textShadow: '0 4px 18px rgba(0,0,0,0.22)',
            }}
          >
            {headerTitle}
          </span>
        </div>

        {/* 4 sequential glowing squish-thumb toggles */}
        <div
          style={{
            position: 'relative',
            zIndex: 2,
            display: 'flex',
            flexDirection: 'column',
            gap: 22,
            opacity: contentIn * uiFadeOut,
            filter: uiBlurOut > 0.3 ? `blur(${uiBlurOut.toFixed(1)}px)` : undefined,
            transform: `translate3d(0, ${(22 * portal).toFixed(2)}px, 0)`,
          }}
        >
          {rows.map((row) => {
            const onProgress = interpolate(
              frame,
              [row.toggleOnFrame, row.toggleOnFrame + 14],
              [0, 1],
              {...CLAMP, easing: JM_EASINGS.move},
            );
            // Mid-glide thumb stretch
            const squishW = 40 + Math.sin(onProgress * Math.PI) * 14;
            const thumbX = 46 * onProgress - Math.sin(onProgress * Math.PI) * 7;

            return (
              <div
                key={row.label}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                }}
              >
                <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
                  <div
                    style={{
                      width: 22,
                      height: 22,
                      borderRadius: 999,
                      background: row.accentColor,
                      boxShadow: onProgress > 0.2 ? `0 0 18px ${row.accentColor}` : undefined,
                      transform: `scale(${(0.9 + 0.18 * onProgress).toFixed(3)})`,
                    }}
                  />
                  <span
                    style={{
                      fontSize: 34,
                      fontWeight: 600,
                      color: JM_COLORS.white,
                      opacity: 0.72 + 0.28 * onProgress,
                    }}
                  >
                    {row.label}
                  </span>
                </div>

                {row.isChevron ? (
                  <div
                    style={{
                      fontSize: 42,
                      fontWeight: 700,
                      color: JM_COLORS.white,
                      opacity: 0.45 + 0.55 * onProgress,
                      transform: `translateX(${(8 * onProgress).toFixed(2)}px) scale(${(1 + 0.15 * onProgress).toFixed(3)})`,
                    }}
                  >
                    ›
                  </div>
                ) : (
                  <div
                    style={{
                      width: 96,
                      height: 50,
                      borderRadius: 999,
                      background:
                        onProgress > 0.35 ? row.accentColor : 'rgba(255,255,255,0.16)',
                      padding: 5,
                      display: 'flex',
                      alignItems: 'center',
                      boxShadow:
                        onProgress > 0.5 ? `0 0 18px ${row.accentColor}55` : undefined,
                    }}
                  >
                    <div
                      style={{
                        width: squishW,
                        height: 40,
                        borderRadius: 999,
                        background: JM_COLORS.white,
                        transform: `translateX(${thumbX.toFixed(2)}px)`,
                        boxShadow: '0 4px 10px rgba(0,0,0,0.28)',
                      }}
                    />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Interactive pointer tapping rows before portal */}
      <AnimatedJmCursor
        fromX={840}
        fromY={1260}
        toX={775}
        toY={targetCursorY}
        arriveStart={firstClick - 22}
        arriveEnd={firstClick - 4}
        clickFrame={rows[activeIdx]?.toggleOnFrame ?? firstClick}
        hideFrame={lastClick + 4}
      />
    </AbsoluteFill>
  );
};

```

---

## 12. Calendar → Radial Map Radar + Smooth Morph Box Stage (`CalendarMapRadar.tsx`)

Use `CalendarToMapRadarStage` as `leftStage` inside `ContinuousWaveLandscape` **when the script specifically discusses dates, schedules, routines over days, navigation, or delivery** (for wellness, focus, or battery metaphors use `CalmFocusToEnergyStage` instead!). Features smooth **radial iris clip-path expansion** from calendar to map and **smooth cross-morph overlap** from 3D box into reticle pin (zero ternary swaps!).

```tsx
export const CalendarToMapRadarStage: React.FC<{
  calendarDay: string;
  calendarDate: string;
  weekdays: string[];
  mapImageSrc: string;
  boxLabel: string;
  mapHeadline: string;
  calendarStartFrame: number;
  mapRevealFrame: number;
  reticleSnapFrame: number;
  cardPullbackFrame: number;
}> = ({
  calendarDay,
  calendarDate,
  weekdays,
  mapImageSrc,
  boxLabel,
  mapHeadline,
  calendarStartFrame,
  mapRevealFrame,
  reticleSnapFrame,
  cardPullbackFrame,
}) => {
  const frame = useCurrentFrame();
  const calEnter = easeInOutJuicyBounce(frame - calendarStartFrame, 30, 1.04);
  const irisT = interpolate(frame, [mapRevealFrame, mapRevealFrame + 28], [0, 1], {
    ...CLAMP,
    easing: JM_EASINGS.move,
  });
  const boxRise = easeInOutJuicyBounce(frame - (mapRevealFrame + 6), 26, 1.05);
  const morphT = interpolate(
    frame,
    [reticleSnapFrame, reticleSnapFrame + 20],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );
  const pullback = interpolate(
    frame,
    [cardPullbackFrame, cardPullbackFrame + 32],
    [0, 1],
    {...CLAMP, easing: JM_EASINGS.move},
  );

  const calFloat = getAmbientFloat(frame, 29, 8, 1.3);
  const radarPulse = ((frame - mapRevealFrame) % 48) / 48;
  const boxOutOpacity = 1 - interpolate(morphT, [0.15, 0.72], [0, 1], CLAMP);
  const pinInOpacity = interpolate(morphT, [0.25, 0.85], [0, 1], CLAMP);

  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', fontFamily: JM_FONTS.ui}}>
      <div
        style={{
          position: 'relative',
          width: interpolate(pullback, [0, 1], [1080, 740]),
          height: interpolate(pullback, [0, 1], [1920, 1340]),
          borderRadius: interpolate(pullback, [0, 1], [0, 54]),
          overflow: 'hidden',
          boxShadow: pullback > 0.05 ? `0 30px 64px rgba(18, 28, 42, ${(0.32 * pullback).toFixed(3)})` : undefined,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        {/* Layer A: Tilted 3D Apple Calendar expanding out into the map */}
        {irisT < 0.98 && (
          <div
            style={{
              position: 'relative',
              width: 560,
              padding: '38px 42px',
              borderRadius: 42,
              background: JM_COLORS.surfaceHi,
              border: `2px solid ${JM_COLORS.border}`,
              boxShadow: '0 24px 52px rgba(0, 0, 0, 0.42)',
              opacity: calEnter * (1 - irisT * 0.4),
              transform: `translate3d(0, ${calFloat.y.toFixed(2)}px, 0) perspective(950px) rotateY(${(-14 * (1 - irisT) + calFloat.rotate * 2).toFixed(2)}deg) rotateX(${(8 * (1 - irisT)).toFixed(2)}deg) scale(${((0.86 + 0.14 * calEnter) * (1 + 0.42 * irisT)).toFixed(4)})`,
            }}
          >
            <div style={{color: JM_COLORS.alertRed, fontWeight: 800, fontSize: 22}}>{calendarDay}</div>
            <div style={{color: JM_COLORS.inkDark, fontWeight: 800, fontSize: 64, marginBottom: 18}}>
              {calendarDate}
            </div>
            <div style={{display: 'flex', justifyContent: 'space-between', fontSize: 24, fontWeight: 600, color: JM_COLORS.inkMuted}}>
              {weekdays.map((d, idx) => (
                <span
                  key={`${d}-${idx}`}
                  style={{
                    padding: '6px 13px',
                    borderRadius: 999,
                    background: idx === 3 ? JM_COLORS.alertRed : 'transparent',
                    color: idx === 3 ? JM_COLORS.white : JM_COLORS.inkMuted,
                  }}
                >
                  {d}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Layer B: Radial Iris Map Expansion + Continuous Morphing Target Pin */}
        {irisT > 0.01 && (
          <AbsoluteFill
            style={{
              clipPath: `circle(${(irisT * 125).toFixed(2)}% at 50% 50%)`,
              justifyContent: 'center',
              alignItems: 'center',
            }}
          >
            <Img
              src={mapImageSrc}
              style={{
                position: 'absolute',
                inset: 0,
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                transform: `scale(${(1.04 + 0.08 * irisT).toFixed(4)})`,
              }}
            />
            <div
              style={{
                position: 'absolute',
                inset: 0,
                background: `radial-gradient(circle, rgba(255,255,255,0.22) 0%, rgba(16,24,36,${(0.2 + 0.44 * pullback).toFixed(3)}) 100%)`,
              }}
            />
            <div
              style={{
                position: 'absolute',
                width: 520,
                height: 520,
                borderRadius: 999,
                border: `3px solid ${morphT > 0.5 ? 'rgba(239,68,68,0.48)' : `rgba(${JM_COLORS.accentRgb}, 0.45)`}`,
                opacity: 1 - radarPulse,
                transform: `scale(${(0.35 + 1.05 * radarPulse).toFixed(3)})`,
              }}
            />

            <div style={{position: 'relative', zIndex: 4, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 28}}>
              <div
                style={{
                  fontSize: 44,
                  fontWeight: 800,
                  color: JM_COLORS.white,
                  background: 'rgba(20, 28, 40, 0.58)',
                  backdropFilter: 'blur(14px)',
                  padding: '12px 32px',
                  borderRadius: 999,
                  boxShadow: '0 10px 26px rgba(0,0,0,0.22)',
                }}
              >
                {mapHeadline}
              </div>

              <div style={{position: 'relative', width: 280, height: 220, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                {boxOutOpacity > 0.01 && (
                  <div
                    style={{
                      position: 'absolute',
                      width: 260,
                      height: 190,
                      borderRadius: interpolate(morphT, [0, 0.72], [24, 999], CLAMP),
                      background: `linear-gradient(150deg, ${JM_COLORS.accentMid}, ${JM_COLORS.accentCore})`,
                      border: '3px solid rgba(255,255,255,0.72)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: 56,
                      fontWeight: 900,
                      color: JM_COLORS.white,
                      opacity: boxOutOpacity,
                      transform: `translate3d(0, ${((1 - boxRise) * 240).toFixed(2)}px, 0) scale(${(boxRise * (1 - morphT * 0.62)).toFixed(4)})`,
                      boxShadow: `0 24px 44px rgba(${JM_COLORS.accentRgb}, 0.42)`,
                    }}
                  >
                    {boxLabel}
                  </div>
                )}

                {pinInOpacity > 0.01 && (
                  <div
                    style={{
                      position: 'relative',
                      width: 220,
                      height: 220,
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 10,
                      opacity: pinInOpacity,
                      transform: `scale(${(0.7 + 0.3 * pinInOpacity).toFixed(4)})`,
                    }}
                  >
                    <div style={{color: JM_COLORS.alertRed, fontSize: 42}}>▲</div>
                    <div
                      style={{
                        width: 82,
                        height: 82,
                        borderRadius: 999,
                        background: JM_COLORS.alertRed,
                        border: '6px solid #FFFFFC',
                        boxShadow: '0 10px 26px rgba(239, 68, 68, 0.48)',
                      }}
                    />
                    <svg width={220} height={220} viewBox="0 0 220 220" style={{position: 'absolute', inset: 0}}>
                      <path
                        d="M 10 52 V 10 H 52 M 168 10 H 210 V 52 M 210 168 V 210 H 168 M 52 210 H 10 V 168"
                        fill="none"
                        stroke="#FFFFFC"
                        strokeWidth={6}
                        strokeLinecap="round"
                      />
                    </svg>
                  </div>
                )}
              </div>
            </div>
          </AbsoluteFill>
        )}
      </div>
    </AbsoluteFill>
  );
};
```

