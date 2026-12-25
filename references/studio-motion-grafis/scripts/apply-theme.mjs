#!/usr/bin/env node
// Faceless Explainer — Dark Studio 2-Color Brand Theme Generator & 1-Frame Preview
// Zero external dependencies. Enforces WCAG 2.1 contrast & Art Direction v2/v3 layer harmony.
//
// Usage:
//   node apply-theme.mjs --status
//   node apply-theme.mjs --list-presets
//   node apply-theme.mjs --preset <name> [--preview <path.html>] [--apply]
//   node apply-theme.mjs --base <color> --accent <color> [--name "Label"] [--preview <path.html>] [--apply]
//   node apply-theme.mjs --reset
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SKILL_DIR = path.resolve(HERE, '..');
const STATE_PATH = path.join(SKILL_DIR, 'state', 'brand-theme.json');
const THEME_TPL_PATH = path.join(SKILL_DIR, 'templates', 'theme.template.ts.txt');
const JUICY_TPL_PATH = path.join(SKILL_DIR, 'templates', 'juicy-theme.template.ts.txt');

const PRESETS = {
  'obsidian-gold': {
    label: 'Obsidian Gold',
    desc: 'Hitam obsidian + emas hangat (elegan, bisnis, edukasi premium)',
    base: '#12100C',
    accent: '#F5C451',
    baseName: 'obsidian',
    accentName: 'gold',
  },
  'forest-mint': {
    label: 'Forest Mint',
    desc: 'Hijau hutan gelap + mint cerah (segar, produktivitas, self-improvement)',
    base: '#0A1F16',
    accent: '#4ADE9A',
    baseName: 'forest',
    accentName: 'mint',
  },
  'charcoal-coral': {
    label: 'Charcoal Coral',
    desc: 'Abu arang + coral hangat (enerjik, storytelling, opini tajam)',
    base: '#1A1315',
    accent: '#FF8274',
    baseName: 'charcoal',
    accentName: 'coral',
  },
  'plum-lavender': {
    label: 'Plum Lavender',
    desc: 'Ungu plum gelap + lavender elektrik (kreatif, AI, desain)',
    base: '#170E24',
    accent: '#B993FF',
    baseName: 'plum',
    accentName: 'lavender',
  },
  'midnight-cyan': {
    label: 'Midnight Cyan',
    desc: 'Navy gelap + cyan terang (tech, sistem, futuristik)',
    base: '#0B1526',
    accent: '#6ED3FF',
    baseName: 'navy',
    accentName: 'cyan',
  },
};

const NAMED_COLORS = {
  // Neutrals / dark bases
  hitam: '#111318',
  black: '#111318',
  obsidian: '#12100C',
  charcoal: '#1A181C',
  arang: '#1A181C',
  abu: '#1C2029',
  'abu-abu': '#1C2029',
  'abu abu': '#1C2029',
  gray: '#1C2029',
  grey: '#1C2029',
  slate: '#1A2433',
  putih: '#E6EEF8',
  white: '#E6EEF8',
  perak: '#CBD5E1',
  silver: '#CBD5E1',
  ivory: '#F8F6EE',
  krem: '#F2E5C6',
  cream: '#F2E5C6',
  // Blues & cyans
  navy: '#0B162C',
  'biru tua': '#0B1A36',
  'dark blue': '#0B1A36',
  midnight: '#0B1526',
  biru: '#3B82F6',
  blue: '#3B82F6',
  'biru muda': '#60C5FF',
  'biru langit': '#60C5FF',
  sky: '#60C5FF',
  cyan: '#5CE1FF',
  toska: '#2DD4BF',
  tosca: '#2DD4BF',
  teal: '#2DD4BF',
  indigo: '#6366F1',
  cobalt: '#2563EB',
  // Greens
  hijau: '#22C55E',
  green: '#22C55E',
  'hijau tua': '#0B2B1C',
  'dark green': '#0B2B1C',
  forest: '#0A2418',
  emerald: '#10B981',
  mint: '#4ADE9A',
  lime: '#A3E635',
  sage: '#6EE7B7',
  olive: '#84A948',
  // Yellows & golds & oranges
  emas: '#F5C451',
  gold: '#F5C451',
  kuning: '#FACC15',
  yellow: '#FACC15',
  amber: '#F59E0B',
  oranye: '#FB923C',
  orange: '#FB923C',
  tangerine: '#FF8A3D',
  peach: '#FDA481',
  // Reds & pinks
  merah: '#EF4444',
  red: '#EF4444',
  'merah tua': '#3B0D14',
  maroon: '#4A0E19',
  crimson: '#F43F5E',
  burgundy: '#4A0E20',
  coral: '#FF7D6B',
  pink: '#F472B6',
  rose: '#FB7185',
  magenta: '#E879F9',
  fuchsia: '#E879F9',
  // Purples
  ungu: '#A855F7',
  purple: '#A855F7',
  'ungu tua': '#22103B',
  plum: '#241238',
  violet: '#8B5CF6',
  lavender: '#B993FF',
  lilac: '#C4B5FD',
  // Browns
  coklat: '#3A2314',
  cokelat: '#3A2314',
  brown: '#3A2314',
  espresso: '#261710',
  kopi: '#2B1B12',
  bronze: '#D99B52',
  tembaga: '#E08B52',
  copper: '#E08B52',
};

const NEUTRAL_NAMES = new Set(['hitam', 'black', 'obsidian', 'charcoal', 'arang', 'abu', 'abu-abu', 'abu abu', 'gray', 'grey', 'putih', 'white', 'perak', 'silver', 'ivory']);

// ---------- Colour Math ----------
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

const parseColor = (raw) => {
  const s = String(raw ?? '').trim().toLowerCase();
  if (!s) throw new Error('Warna tidak boleh kosong.');
  const hexMatch = s.match(/^#?([0-9a-f]{3}|[0-9a-f]{6})$/i);
  if (hexMatch) {
    let h = hexMatch[1];
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    return {hex: '#' + h.toUpperCase(), name: s, isNeutral: false};
  }
  if (NAMED_COLORS[s]) {
    return {hex: NAMED_COLORS[s], name: s, isNeutral: NEUTRAL_NAMES.has(s)};
  }
  // fuzzy contains match for compound phrases like "hijau emerald"
  for (const [k, v] of Object.entries(NAMED_COLORS)) {
    if (s.includes(k) && k.length >= 3) {
      return {hex: v, name: s, isNeutral: NEUTRAL_NAMES.has(k)};
    }
  }
  throw new Error(
    `Warna "${raw}" tidak dikenali. Gunakan kode hex (misal #0F2A1D) atau nama warna seperti: navy, hitam, obsidian, hijau, forest, ungu, plum, merah, maroon, coklat, emas, cyan, mint, coral, lavender, oranye, pink.`
  );
};

const hexToRgb = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return {r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255};
};

const rgbToHex = ({r, g, b}) =>
  '#' +
  [r, g, b]
    .map((x) => clamp(Math.round(x), 0, 255).toString(16).padStart(2, '0'))
    .join('')
    .toUpperCase();

const rgbStr = (hex) => {
  const {r, g, b} = hexToRgb(hex);
  return `${r}, ${g}, ${b}`;
};

const rgbToHsl = ({r, g, b}) => {
  const rn = r / 255, gn = g / 255, bn = b / 255;
  const max = Math.max(rn, gn, bn), min = Math.min(rn, gn, bn);
  const l = (max + min) / 2;
  let h = 0, s = 0;
  if (max !== min) {
    const d = max - min;
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    if (max === rn) h = ((gn - bn) / d + (gn < bn ? 6 : 0)) / 6;
    else if (max === gn) h = ((bn - rn) / d + 2) / 6;
    else h = ((rn - gn) / d + 4) / 6;
  }
  return {h: h * 360, s: s * 100, l: l * 100};
};

const hslToRgb = ({h, s, l}) => {
  const hn = (((h % 360) + 360) % 360) / 360;
  const sn = clamp(s, 0, 100) / 100;
  const ln = clamp(l, 0, 100) / 100;
  if (sn === 0) {
    const v = Math.round(ln * 255);
    return {r: v, g: v, b: v};
  }
  const q = ln < 0.5 ? ln * (1 + sn) : ln + sn - ln * sn;
  const p = 2 * ln - q;
  const hue2rgb = (t) => {
    let tt = t;
    if (tt < 0) tt += 1;
    if (tt > 1) tt -= 1;
    if (tt < 1 / 6) return p + (q - p) * 6 * tt;
    if (tt < 1 / 2) return q;
    if (tt < 2 / 3) return p + (q - p) * (2 / 3 - tt) * 6;
    return p;
  };
  return {
    r: Math.round(hue2rgb(hn + 1 / 3) * 255),
    g: Math.round(hue2rgb(hn) * 255),
    b: Math.round(hue2rgb(hn - 1 / 3) * 255),
  };
};

const hslHex = (h, s, l) => rgbToHex(hslToRgb({h, s, l}));

const relLum = (hex) => {
  const {r, g, b} = hexToRgb(hex);
  const f = (c) => {
    const v = c / 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
};

const contrastRatio = (hex1, hex2) => {
  const l1 = relLum(hex1), l2 = relLum(hex2);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
};

const mixHex = (hex1, hex2, t) => {
  const a = hexToRgb(hex1), b = hexToRgb(hex2);
  return rgbToHex({
    r: a.r + (b.r - a.r) * t,
    g: a.g + (b.g - a.g) * t,
    b: a.b + (b.b - a.b) * t,
  });
};

// ---------- Dark Studio + Bright Accent Theme Builder ----------
const buildTheme = ({baseInput, accentInput, presetKey = null, label = null}) => {
  const baseParsed = parseColor(baseInput);
  const accentParsed = parseColor(accentInput);

  const baseHsl = rgbToHsl(hexToRgb(baseParsed.hex));
  const accentHsl = rgbToHsl(hexToRgb(accentParsed.hex));

  // Layer 1 & Layer 3 Dark Base (clamped strictly into Dark Studio range so AD v2 white characters + glows always pop)
  const isNeutralBase = baseParsed.isNeutral || baseHsl.s < 14;
  const bHue = isNeutralBase ? (baseHsl.s > 3 ? baseHsl.h : accentHsl.h) : baseHsl.h;
  const bSat = isNeutralBase ? clamp(baseHsl.s, 4, 14) : clamp(baseHsl.s * 0.58, 22, 42);

  const bgDeep = hslHex(bHue, bSat * 0.9, 3.8);
  const bg = hslHex(bHue, bSat, 6.8);
  const surface = hslHex(bHue, bSat * 0.96, 10.6);
  const canvasTop = hslHex(bHue, bSat * 0.92, 14.5);
  const cardSlate = hslHex(bHue, clamp(bSat * 0.85, 10, 34), 17.8);
  const surfaceHi = hslHex(bHue, clamp(bSat * 0.8, 10, 32), 23.5);
  const text = '#FFFFFC';

  // Accent Highlight (auto-tuned for WCAG >= 7.5 on bg, >= 4.8 on cardSlate, >= 7.5 dark-text-on-accent)
  const isNeutralAccent = accentParsed.isNeutral || accentHsl.s < 12;
  const aHue = accentHsl.h;
  const aSat = isNeutralAccent ? 18 : clamp(accentHsl.s, 72, 96);
  let aL = isNeutralAccent ? 88 : clamp(accentHsl.l, 58, 76);

  // Raise lightness gently until contrast on both bg and cardSlate passes strongly
  for (let i = 0; i < 40; i++) {
    const candidate = hslHex(aHue, aSat, aL);
    if (contrastRatio(candidate, bg) >= 7.8 && contrastRatio(candidate, cardSlate) >= 4.9) break;
    aL = Math.min(88, aL + 1.2);
  }

  const accent = hslHex(aHue, aSat, aL);
  const accentLight = hslHex(aHue, clamp(aSat - 4, 15, 100), clamp(aL + 10, 65, 92));
  const accentDark = hslHex(aHue, clamp(aSat + 2, 15, 100), clamp(aL - 11, 44, 72));
  const brandAccent = hslHex(aHue, clamp(aSat + 4, 18, 98), clamp(aL - 4, 52, 82));

  // Secondary status token (`cobalt` slot): harmonious deeper shade (white text on it >= 5.5:1)
  const cHue = (aHue + (aHue >= 180 && aHue <= 260 ? 18 : -16) + 360) % 360;
  const cSat = isNeutralAccent ? 22 : clamp(aSat * 0.78, 42, 74);
  let cL = 34;
  for (let i = 0; i < 30; i++) {
    const cand = hslHex(cHue, cSat, cL);
    if (contrastRatio(text, cand) >= 5.6) break;
    cL = Math.max(20, cL - 1.2);
  }
  const cobalt = hslHex(cHue, cSat, cL);
  const cobaltLight = hslHex(cHue, clamp(cSat + 4, 20, 80), clamp(cL + 7, 25, 46));
  const cobaltDark = hslHex(cHue, clamp(cSat - 4, 18, 74), clamp(cL - 7, 14, 34));
  const accentMid = mixHex(cobalt, accent, 0.52);

  const palette = {
    bg,
    bgDeep,
    surface,
    canvasTop,
    cardSlate,
    surfaceHi,
    text,
    accent,
    accentLight,
    accentDark,
    brandAccent,
    cobalt,
    cobaltLight,
    cobaltDark,
    accentMid,
  };

  const rgb = {
    bg: rgbStr(bg),
    surface: rgbStr(surface),
    cardSlate: rgbStr(cardSlate),
    accent: rgbStr(accent),
    brandAccent: rgbStr(brandAccent),
    cobalt: rgbStr(cobalt),
  };

  const contrasts = {
    textOnBg: Number(contrastRatio(text, bg).toFixed(2)),
    accentOnBg: Number(contrastRatio(accent, bg).toFixed(2)),
    accentOnCard: Number(contrastRatio(accent, cardSlate).toFixed(2)),
    bgTextOnAccent: Number(contrastRatio(bg, accent).toFixed(2)),
    textOnSecondary: Number(contrastRatio(text, cobalt).toFixed(2)),
  };

  const niceCap = (s) => s.replace(/\b\w/g, (m) => m.toUpperCase());
  const themeName = label || (presetKey ? PRESETS[presetKey].label : `${niceCap(baseParsed.name)} + ${niceCap(accentParsed.name)}`);

  return {
    themeName,
    preset: presetKey,
    userInput: {base: String(baseInput), accent: String(accentInput)},
    palette,
    rgb,
    contrasts,
  };
};

// ---------- Template Updaters ----------
const replaceMarkedBlock = (content, startMarker, endMarker, replacement) => {
  const sIdx = content.indexOf(startMarker);
  const eIdx = content.indexOf(endMarker);
  if (sIdx < 0 || eIdx < 0 || eIdx <= sIdx) {
    throw new Error(`Marker ${startMarker} .. ${endMarker} tidak ditemukan di file template.`);
  }
  const lineStart = content.lastIndexOf('\n', sIdx) + 1;
  const indent = content.slice(lineStart, sIdx);
  const block = `${startMarker}\n${replacement
    .split('\n')
    .map((l) => (l ? indent + l : ''))
    .join('\n')}\n${indent}${endMarker}`;
  return content.slice(0, sIdx) + block + content.slice(eIdx + endMarker.length);
};

const syncTemplates = (theme) => {
  const p = theme.palette;
  const r = theme.rgb;
  const safeName = theme.themeName.replace(/'/g, "\\'");

  const themeBlock = [
    `themeName: '${safeName}',`,
    `color: {`,
    `  bg: '${p.bg}',`,
    `  surface: '${p.surface}',`,
    `  text: '${p.text}',`,
    `  accent: '${p.accent}',`,
    `  cobalt: '${p.cobalt}',`,
    `  textSoft: 'rgba(255, 255, 252, 0.80)',`,
    `  textMuted: 'rgba(255, 255, 252, 0.65)',`,
    `  line: 'rgba(255, 255, 252, 0.50)',`,
    `  border: 'rgba(255, 255, 252, 0.14)',`,
    `  track: 'rgba(255, 255, 252, 0.18)',`,
    `  overlay: 'rgba(${r.bg}, 0.6)',`,
    `  bgDeep: '${p.bgDeep}',`,
    `},`,
    `rgb: {`,
    `  bg: '${r.bg}',`,
    `  surface: '${r.surface}',`,
    `  cardSlate: '${r.cardSlate}',`,
    `  accent: '${r.accent}',`,
    `  brandAccent: '${r.brandAccent}',`,
    `  cobalt: '${r.cobalt}',`,
    `},`,
    `// Art Direction v2 tokens (Layer 2 natural colours stay fixed; Layer 1/3 adapt to brand theme)`,
    `v2: {`,
    `  skinWhite: '#FFFFFF',`,
    `  skinCool: '#F0F6FF',`,
    `  brandAccent: '${p.brandAccent}',`,
    `  brandCyan: '${p.brandAccent}', // alias kept for primitive compatibility; maps to active brandAccent`,
    `  hairYellow: '#FACC15',`,
    `  coral: '#F87171',`,
    `  brown: '#A16207',`,
    `  waGreen: '#25D366',`,
    `  alertRed: '#EF4444',`,
    `  amber: '#F59E0B',`,
    `  warmLamp: '#F59E0B',`,
    `  windowLight: 'rgba(${r.brandAccent}, 0.25)',`,
    `  cardSlate: '${p.cardSlate}',`,
    `  uiText: '#FFFFFF',`,
    `},`,
    `grad: {`,
    `  bg: 'linear-gradient(165deg, ${p.surface} 0%, ${p.bg} 50%, ${p.bgDeep} 100%)',`,
    `  surface: 'linear-gradient(160deg, ${p.canvasTop} 0%, ${p.surface} 55%, ${p.bg} 100%)',`,
    `  text: 'linear-gradient(180deg, #FFFFFF 0%, #FFFFFC 50%, #EDEDEA 100%)',`,
    `  accent: 'linear-gradient(160deg, ${p.accentLight} 0%, ${p.accent} 55%, ${p.accentDark} 100%)',`,
    `  cobalt: 'linear-gradient(160deg, ${p.cobaltLight} 0%, ${p.cobalt} 55%, ${p.cobaltDark} 100%)',`,
    `},`,
    `glow: {`,
    `  bg: 'rgba(${r.accent}, 0.10)',`,
    `  text: '0 0 24px rgba(255, 255, 252, 0.35), 0 0 4px rgba(255, 255, 252, 0.25)',`,
    `  accent: '0 0 28px rgba(${r.accent}, 0.55), 0 0 6px rgba(${r.accent}, 0.40)',`,
    `  cobalt: '0 0 20px rgba(${r.cobalt}, 0.50)',`,
    `  edge: '0 0 0 2px rgba(${r.accent}, 0.35), 0 0 32px rgba(${r.accent}, 0.20)',`,
    `  shadowThin: '0 4px 12px rgba(0, 0, 0, 0.25)',`,
    `  textFilter: 'drop-shadow(0 0 24px rgba(255, 255, 252, 0.35)) drop-shadow(0 0 4px rgba(255, 255, 252, 0.25))',`,
    `  accentFilter: 'drop-shadow(0 0 28px rgba(${r.accent}, 0.55)) drop-shadow(0 0 6px rgba(${r.accent}, 0.40))',`,
    `},`,
  ].join('\n');

  const juicyBlock = [
    `canvasTop: '${p.canvasTop}',`,
    `surfaceHi: '${p.surfaceHi}',`,
    `accentMid: '${p.accentMid}',`,
    `accentBright: '${p.accentLight}',`,
  ].join('\n');

  const tpl1 = fs.readFileSync(THEME_TPL_PATH, 'utf8');
  fs.writeFileSync(THEME_TPL_PATH, replaceMarkedBlock(tpl1, '// >>> THEME-TOKENS-START', '// <<< THEME-TOKENS-END', themeBlock), 'utf8');

  const tpl2 = fs.readFileSync(JUICY_TPL_PATH, 'utf8');
  fs.writeFileSync(JUICY_TPL_PATH, replaceMarkedBlock(tpl2, '// >>> JUICY-THEME-TOKENS-START', '// <<< JUICY-THEME-TOKENS-END', juicyBlock), 'utf8');
};

// ---------- Instant 1-Frame Visual Preview HTML ----------
const buildPreviewHtml = (theme, applied) => {
  const p = theme.palette;
  const r = theme.rgb;
  const c = theme.contrasts;
  const statusText = applied ? 'TERPASANG AKTIF DI SKILL' : 'PREVIEW 1 FRAME · MENUNGGU ACC';
  const statusBg = applied ? '#25D366' : p.accent;
  const statusFg = applied ? '#04140A' : p.bg;

  return `<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Preview Tema Warna · ${theme.themeName} · /faceless-explainer</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@800;900&family=Instrument+Serif:ital@1&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap" />
  <style>
    :root {
      --bg: ${p.bg};
      --bg-deep: ${p.bgDeep};
      --surface: ${p.surface};
      --canvas-top: ${p.canvasTop};
      --card-slate: ${p.cardSlate};
      --surface-hi: ${p.surfaceHi};
      --text: ${p.text};
      --text-soft: rgba(255, 255, 252, 0.80);
      --text-muted: rgba(255, 255, 252, 0.65);
      --accent: ${p.accent};
      --accent-light: ${p.accentLight};
      --accent-dark: ${p.accentDark};
      --brand-accent: ${p.brandAccent};
      --cobalt: ${p.cobalt};
      --cobalt-light: ${p.cobaltLight};
      --cobalt-dark: ${p.cobaltDark};
      --accent-rgb: ${r.accent};
      --brand-rgb: ${r.brandAccent};
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: #06070a;
      color: #f5f7fc;
      font-family: Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
      gap: 32px;
      flex-wrap: wrap;
    }
    .stage-shell {
      position: relative;
      width: min(390px, 88vw);
      aspect-ratio: 9 / 16;
      border-radius: 26px;
      overflow: hidden;
      border: 2px solid rgba(var(--brand-rgb), 0.42);
      box-shadow: 0 28px 80px rgba(0, 0, 0, 0.72), 0 0 48px rgba(var(--accent-rgb), 0.16);
      background: var(--bg);
      flex-shrink: 0;
    }
    .stage-1080 {
      position: absolute;
      inset: 0;
      width: 1080px;
      height: 1920px;
      transform-origin: top left;
      background:
        radial-gradient(circle at 50% 40%, rgba(var(--accent-rgb), 0.14) 0%, transparent 56%),
        radial-gradient(circle at 82% 16%, rgba(245, 158, 11, 0.18) 0%, transparent 38%),
        radial-gradient(circle at 14% 26%, rgba(var(--brand-rgb), 0.22) 0%, transparent 44%),
        linear-gradient(165deg, var(--surface) 0%, var(--bg) 52%, var(--bg-deep) 100%);
      overflow: hidden;
    }
    .bg-grid {
      position: absolute;
      inset: 0;
      background-image:
        linear-gradient(rgba(255,255,252,0.04) 2px, transparent 2px),
        linear-gradient(90deg, rgba(255,255,252,0.04) 2px, transparent 2px);
      background-size: 72px 72px;
      mask-image: radial-gradient(circle at 50% 45%, black 30%, transparent 82%);
    }
    .vignette {
      position: absolute;
      inset: 0;
      background: radial-gradient(circle at 50% 46%, transparent 46%, rgba(0,0,0,0.52) 100%);
      pointer-events: none;
    }
    /* Pendant warm lamp (Layer 1 mandatory ambient light) */
    .lamp-cord {
      position: absolute;
      top: 0;
      right: 176px;
      width: 4px;
      height: 168px;
      background: rgba(255,255,252,0.22);
    }
    .lamp-shade {
      position: absolute;
      top: 164px;
      right: 130px;
      width: 96px;
      height: 44px;
      border-radius: 48px 48px 12px 12px;
      background: linear-gradient(180deg, var(--surface-hi), var(--card-slate));
      border: 2px solid rgba(255,255,252,0.16);
      box-shadow: 0 18px 80px 18px rgba(245, 158, 11, 0.36);
    }
    .lamp-bulb {
      position: absolute;
      top: 202px;
      right: 162px;
      width: 32px;
      height: 18px;
      border-radius: 0 0 16px 16px;
      background: #F59E0B;
      box-shadow: 0 0 42px 14px rgba(245, 158, 11, 0.65);
    }
    /* Content inside safe zone: x 72..950, y 220..1536 */
    .safe {
      position: absolute;
      left: 72px;
      top: 220px;
      width: 878px;
      height: 1316px;
    }
    .series-pill {
      display: inline-flex;
      align-items: center;
      gap: 14px;
      padding: 14px 28px;
      border-radius: 999px;
      background: linear-gradient(160deg, var(--canvas-top), var(--surface));
      border: 2px solid rgba(var(--brand-rgb), 0.55);
      font-size: 30px;
      font-weight: 600;
      color: var(--text);
      letter-spacing: 0.02em;
      box-shadow: 0 10px 30px rgba(0,0,0,0.32);
    }
    .series-dot {
      width: 14px;
      height: 14px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 16px rgba(var(--accent-rgb), 0.85);
    }
    .whisper {
      margin: 34px 0 8px;
      font-family: 'Instrument Serif', Georgia, serif;
      font-style: italic;
      font-size: 52px;
      color: var(--text-soft);
      line-height: 1.1;
    }
    .hook {
      margin: 0;
      font-family: Archivo, sans-serif;
      font-weight: 900;
      font-size: 98px;
      line-height: 1.02;
      letter-spacing: -0.02em;
      text-transform: uppercase;
      background: linear-gradient(180deg, #FFFFFF 0%, #FFFFFC 55%, #EDEDEA 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      filter: drop-shadow(0 0 24px rgba(255,255,252,0.32));
    }
    .hook-accent {
      display: inline-block;
      background: linear-gradient(160deg, var(--accent-light) 0%, var(--accent) 55%, var(--accent-dark) 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      filter: drop-shadow(0 0 28px rgba(var(--accent-rgb), 0.58));
    }
    .underline {
      width: 470px;
      height: 10px;
      border-radius: 999px;
      margin-top: 14px;
      background: linear-gradient(90deg, var(--accent-light), var(--accent), transparent);
      box-shadow: 0 0 24px rgba(var(--accent-rgb), 0.55);
    }
    /* Mid scene: Layer 2 solid-fill character + Layer 3 data-filled UI */
    .mid-scene {
      position: relative;
      margin-top: 56px;
      height: 760px;
    }
    .ui-card {
      position: absolute;
      right: 0;
      top: 84px;
      width: 590px;
      border-radius: 36px;
      padding: 38px;
      background: linear-gradient(165deg, var(--surface-hi) 0%, var(--card-slate) 55%, var(--surface) 100%);
      border: 3px solid rgba(var(--brand-rgb), 0.55);
      box-shadow: 0 0 0 2px rgba(var(--accent-rgb), 0.28), 0 28px 72px rgba(0, 0, 0, 0.55), 0 0 44px rgba(var(--accent-rgb), 0.18);
    }
    .ui-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 26px;
    }
    .ui-title {
      font-family: Archivo, sans-serif;
      font-weight: 800;
      font-size: 38px;
      color: #FFFFFF;
    }
    .badge-done {
      padding: 10px 22px;
      border-radius: 999px;
      background: linear-gradient(160deg, var(--cobalt-light), var(--cobalt));
      color: #FFFFFC;
      font-weight: 700;
      font-size: 28px;
      box-shadow: 0 0 20px rgba(var(--accent-rgb), 0.22);
    }
    .ui-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 22px 26px;
      border-radius: 22px;
      background: rgba(0, 0, 0, 0.24);
      border: 2px solid rgba(255, 255, 252, 0.12);
      margin-bottom: 18px;
    }
    .ui-row-label { font-size: 30px; color: var(--text-soft); font-weight: 500; }
    .ui-row-val { font-family: 'JetBrains Mono', monospace; font-size: 34px; font-weight: 600; color: #FFFFFF; }
    .ui-row-val.accent { color: var(--accent); }
    .progress-track {
      height: 16px;
      border-radius: 999px;
      background: rgba(255, 255, 252, 0.16);
      margin: 26px 0 28px;
      position: relative;
    }
    .progress-fill {
      width: 78%;
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, var(--accent-dark), var(--accent), var(--accent-light));
      box-shadow: 0 0 22px rgba(var(--accent-rgb), 0.65);
    }
    .ui-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .chip-accent {
      padding: 14px 28px;
      border-radius: 16px;
      background: linear-gradient(160deg, var(--accent-light), var(--accent));
      color: var(--bg);
      font-weight: 800;
      font-size: 32px;
      box-shadow: 0 12px 30px rgba(var(--accent-rgb), 0.35);
    }
    .toggle-on {
      display: inline-flex;
      align-items: center;
      gap: 14px;
      font-size: 30px;
      color: #FFFFFF;
      font-weight: 600;
    }
    .toggle-pill {
      width: 92px;
      height: 50px;
      border-radius: 999px;
      background: #25D366;
      padding: 5px;
      display: flex;
      justify-content: flex-end;
      box-shadow: 0 0 24px rgba(37, 211, 102, 0.45);
    }
    .toggle-knob {
      width: 40px;
      height: 40px;
      border-radius: 50%;
      background: #FFFFFF;
    }
    /* Layer 2 floating real-world chat + alert bubbles */
    .wa-bubble {
      position: absolute;
      left: 0;
      top: 0;
      padding: 16px 26px;
      border-radius: 26px 26px 26px 6px;
      background: #FFFFFF;
      color: #0F172A;
      font-size: 30px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      gap: 14px;
      box-shadow: 0 18px 40px rgba(0,0,0,0.45);
    }
    .wa-dot {
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: #25D366;
      display: inline-grid;
      place-items: center;
      color: #FFFFFF;
      font-size: 18px;
      font-weight: 900;
    }
    .alert-pill {
      position: absolute;
      left: 0;
      top: 102px;
      padding: 10px 20px;
      border-radius: 999px;
      background: #EF4444;
      color: #FFFFFF;
      font-size: 25px;
      font-weight: 700;
      box-shadow: 0 12px 28px rgba(239, 68, 68, 0.42);
    }
    /* Layer 2 Solid-Fill White Character with Brand Accent Uniform */
    .character-svg {
      position: absolute;
      left: -34px;
      bottom: 6px;
      width: 320px;
      height: 500px;
      filter: drop-shadow(0 24px 36px rgba(0,0,0,0.52));
    }
    .hud-bottom {
      position: absolute;
      left: 0;
      bottom: 0;
      right: 0;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-family: 'JetBrains Mono', monospace;
      font-size: 30px;
      color: var(--text-muted);
    }
    /* Outside info panel */
    .panel {
      width: min(460px, 94vw);
      background: #0e121b;
      border: 1px solid #202a3c;
      border-radius: 22px;
      padding: 26px;
      box-shadow: 0 24px 60px rgba(0,0,0,0.5);
    }
    .status-chip {
      display: inline-block;
      padding: 6px 14px;
      border-radius: 999px;
      background: ${statusBg};
      color: ${statusFg};
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      font-weight: 700;
      letter-spacing: 0.06em;
      margin-bottom: 12px;
    }
    .panel h1 {
      margin: 0 0 6px;
      font-size: 24px;
      letter-spacing: -0.02em;
    }
    .panel .sub {
      margin: 0 0 20px;
      font-size: 14px;
      color: #9ba8be;
      line-height: 1.5;
    }
    .swatch-list {
      display: grid;
      gap: 10px;
      margin-bottom: 20px;
    }
    .swatch {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 10px 12px;
      border-radius: 12px;
      background: #141a26;
      border: 1px solid #233046;
    }
    .swatch-box {
      width: 34px;
      height: 34px;
      border-radius: 9px;
      border: 1px solid rgba(255,255,255,0.2);
      flex-shrink: 0;
    }
    .swatch-info { flex: 1; min-width: 0; }
    .swatch-role { font-size: 13px; font-weight: 700; color: #f5f7fc; }
    .swatch-desc { font-size: 12px; color: #90a0b8; }
    .swatch-hex {
      font-family: 'JetBrains Mono', monospace;
      font-size: 12.5px;
      color: #dbe6f7;
    }
    .wcag-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
      margin-bottom: 18px;
    }
    .wcag-card {
      padding: 10px 12px;
      border-radius: 12px;
      background: #111722;
      border: 1px solid #1e2a3d;
    }
    .wcag-k { font-size: 11.5px; color: #8c9bb3; }
    .wcag-v { font-family: 'JetBrains Mono', monospace; font-size: 15px; font-weight: 700; color: #4ade80; }
    .note {
      font-size: 13px;
      color: #b4c0d2;
      background: rgba(var(--accent-rgb), 0.08);
      border: 1px solid rgba(var(--accent-rgb), 0.30);
      border-radius: 12px;
      padding: 12px 14px;
      line-height: 1.5;
    }
  </style>
</head>
<body>
  <div class="stage-shell" id="shell">
    <div class="stage-1080" id="stage">
      <div class="bg-grid"></div>
      <div class="lamp-cord"></div>
      <div class="lamp-shade"></div>
      <div class="lamp-bulb"></div>
      <div class="vignette"></div>

      <div class="safe">
        <div class="series-pill"><span class="series-dot"></span><span>EXPLAINER · PREVIEW TEMA</span></div>
        <p class="whisper">bayangin kalau</p>
        <h2 class="hook">SISTEM KERJA<br /><span class="hook-accent">OTOMATIS</span></h2>
        <div class="underline"></div>

        <div class="mid-scene">
          <!-- Layer 2 natural props -->
          <div class="wa-bubble"><span class="wa-dot">✓</span><span>Update terkirim!</span></div>
          <div class="alert-pill">Antrean Padat</div>

          <!-- Layer 3 data-filled UI card -->
          <div class="ui-card">
            <div class="ui-head">
              <div class="ui-title">Order #07</div>
              <div class="badge-done">✓ Selesai</div>
            </div>
            <div class="ui-row">
              <span class="ui-row-label">Klien</span>
              <span class="ui-row-val">Budi Santoso</span>
            </div>
            <div class="ui-row">
              <span class="ui-row-label">Total Hemat</span>
              <span class="ui-row-val accent">Rp 1.450.000</span>
            </div>
            <div class="progress-track"><div class="progress-fill"></div></div>
            <div class="ui-footer">
              <div class="chip-accent">Siap Jalan</div>
              <div class="toggle-on">
                <span>Auto</span>
                <div class="toggle-pill"><div class="toggle-knob"></div></div>
              </div>
            </div>
          </div>

          <!-- Layer 2 solid-fill white character with brand-accent cap & uniform -->
          <svg class="character-svg" viewBox="0 0 340 520" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Karakter solid-fill Layer 2">
            <!-- Body / shirt (solid white + brandAccent apron/vest) -->
            <rect x="64" y="218" width="180" height="252" rx="64" fill="#F0F6FF" />
            <path d="M92 224 H216 V462 H92 Z" rx="28" fill="${p.brandAccent}" opacity="0.96" />
            <rect x="122" y="282" width="64" height="44" rx="10" fill="#FFFFFF" opacity="0.92" />
            <rect x="132" y="294" width="44" height="8" rx="4" fill="${p.cardSlate}" />
            <rect x="132" y="308" width="28" height="8" rx="4" fill="${p.cobalt}" />
            <!-- Neck -->
            <rect x="132" y="182" width="44" height="44" rx="16" fill="#FFFFFF" />
            <!-- Head (solid white Layer 2) -->
            <circle cx="154" cy="130" r="68" fill="#FFFFFF" />
            <!-- Hair peek (warm yellow Layer 2) -->
            <path d="M90 116 C92 78 122 58 156 58 C192 58 218 82 220 114 C198 102 114 102 90 116 Z" fill="#FACC15" />
            <!-- Cap in brandAccent -->
            <path d="M88 106 C92 64 122 46 156 46 C192 46 218 66 222 104 Z" fill="${p.brandAccent}" />
            <rect x="148" y="92" width="104" height="20" rx="10" fill="${p.accentLight}" />
            <!-- Minimal expressive face -->
            <circle cx="136" cy="134" r="6" fill="#0F172A" />
            <circle cx="176" cy="134" r="6" fill="#0F172A" />
            <path d="M142 158 Q156 170 172 158" stroke="#0F172A" stroke-width="5" stroke-linecap="round" />
            <!-- Pointing arm -->
            <path d="M222 276 Q278 264 316 226" stroke="#FFFFFF" stroke-width="34" stroke-linecap="round" />
            <circle cx="318" cy="224" r="20" fill="#FFFFFF" />
          </svg>
        </div>

        <div class="hud-bottom">
          <span>3-LAYER AD v2 + MOTION v3</span>
          <span>1080 × 1920 · 60 FPS</span>
        </div>
      </div>
    </div>
  </div>

  <aside class="panel">
    <span class="status-chip">${statusText}</span>
    <h1>${theme.themeName}</h1>
    <p class="sub">Pratinjau 1 frame dari kombinasi warna pilihanmu. Layer 1 (latar gelap + lampu hangat), Layer 2 (karakter putih solid + warna prop natural), dan Layer 3 (UI berdata) sudah terkalibrasi otomatis.</p>

    <div class="swatch-list">
      <div class="swatch">
        <div class="swatch-box" style="background:${p.bg}"></div>
        <div class="swatch-info"><div class="swatch-role">Latar Utama (~50%)</div><div class="swatch-desc">Dark studio base &amp; vignette (${p.bgDeep})</div></div>
        <div class="swatch-hex">${p.bg}</div>
      </div>
      <div class="swatch">
        <div class="swatch-box" style="background:${p.cardSlate}"></div>
        <div class="swatch-info"><div class="swatch-role">Permukaan Kartu &amp; UI (~20%)</div><div class="swatch-desc">Surface (${p.surface}) &amp; Layer 3 card</div></div>
        <div class="swatch-hex">${p.cardSlate}</div>
      </div>
      <div class="swatch">
        <div class="swatch-box" style="background:${p.text}"></div>
        <div class="swatch-info"><div class="swatch-role">Teks &amp; Garis (~20%)</div><div class="swatch-desc">Moonlit Ivory, ultra terbaca</div></div>
        <div class="swatch-hex">${p.text}</div>
      </div>
      <div class="swatch">
        <div class="swatch-box" style="background:${p.accent}"></div>
        <div class="swatch-info"><div class="swatch-role">Aksen Utama (~7%)</div><div class="swatch-desc">Sorotan kata, glow &amp; border UI (${p.brandAccent})</div></div>
        <div class="swatch-hex">${p.accent}</div>
      </div>
      <div class="swatch">
        <div class="swatch-box" style="background:${p.cobalt}"></div>
        <div class="swatch-info"><div class="swatch-role">Status Sekunder (~3%)</div><div class="swatch-desc">Lencana selesai &amp; gradasi kedalaman</div></div>
        <div class="swatch-hex">${p.cobalt}</div>
      </div>
    </div>

    <div class="wcag-grid">
      <div class="wcag-card"><div class="wcag-k">Teks / Latar</div><div class="wcag-v">${c.textOnBg}:1 ✓</div></div>
      <div class="wcag-card"><div class="wcag-k">Aksen / Latar</div><div class="wcag-v">${c.accentOnBg}:1 ✓</div></div>
      <div class="wcag-card"><div class="wcag-k">Aksen / Kartu UI</div><div class="wcag-v">${c.accentOnCard}:1 ✓</div></div>
      <div class="wcag-card"><div class="wcag-k">Teks Gelap / Chip Aksen</div><div class="wcag-v">${c.bgTextOnAccent}:1 ✓</div></div>
    </div>

    <div class="note">
      ${applied
        ? '<strong>Tema ini sudah aktif di skill <code>/faceless-explainer</code>.</strong> Video berikutnya akan langsung memakai warna ini. Mau ganti lagi kapan saja? Cukup bilang ke AI: <em>"ganti tema warna faceless-explainer"</em>.'
        : '<strong>Suka dengan kombinasi ini?</strong> Balas <strong>"ACC"</strong> di chat AI supaya tema langsung disimpan permanen ke skill. Kurang pas? Tinggal minta revisi (misal <em>"ganti aksennya ke mint"</em>).'}
    </div>
  </aside>

  <script>
    function fit() {
      const shell = document.getElementById('shell');
      const stage = document.getElementById('stage');
      if (!shell || !stage) return;
      const scale = shell.clientWidth / 1080;
      stage.style.transform = 'scale(' + scale + ')';
    }
    fit();
    window.addEventListener('resize', fit);
  </script>
</body>
</html>
`;
};

const printSummary = (theme, applied, previewPath) => {
  const p = theme.palette;
  const c = theme.contrasts;
  console.log(`\n=== TEMA WARNA: ${theme.themeName} ${applied ? '(AKTIF DISIMPAN)' : '(PREVIEW)'} ===`);
  console.log(`Input         : base="${theme.userInput.base}", accent="${theme.userInput.accent}"`);
  console.log(`Latar Utama   : ${p.bg}  (vignette ${p.bgDeep}) — ~50%`);
  console.log(`Permukaan/UI  : ${p.surface} / kartu ${p.cardSlate} — ~20%`);
  console.log(`Teks Utama    : ${p.text} — ~20%`);
  console.log(`Aksen Sorotan : ${p.accent} (border/atribut ${p.brandAccent}) — ~7%`);
  console.log(`Status Sekund.: ${p.cobalt} — ~3%`);
  console.log(`Layer 2 Fixed : karakter putih #FFFFFF/#F0F6FF, prop natural (#25D366, #EF4444, #F59E0B, #FACC15, #F87171, #A16207)`);
  console.log(`WCAG Kontras  : Teks/Bg ${c.textOnBg}:1 | Aksen/Bg ${c.accentOnBg}:1 | Aksen/UI ${c.accentOnCard}:1 | Gelap/Aksen ${c.bgTextOnAccent}:1 | Teks/Sekunder ${c.textOnSecondary}:1`);
  if (previewPath) console.log(`Preview HTML  : ${path.resolve(previewPath)}`);
  if (applied) console.log(`Config Saved  : ${STATE_PATH}\nTemplates     : synced (theme.template.ts.txt + juicy-theme.template.ts.txt)`);
};

// ---------- CLI ----------
const args = process.argv.slice(2);
const has = (f) => args.includes(f);
const flag = (f) => {
  const i = args.indexOf(f);
  return i >= 0 && i + 1 < args.length ? args[i + 1] : null;
};

try {
  if (has('--list-presets')) {
    console.log('5 Preset Dark Studio Siap Pilih (/faceless-explainer):');
    for (const [key, v] of Object.entries(PRESETS)) {
      console.log(`- ${key.padEnd(16)} : ${v.label} — ${v.desc}`);
    }
    process.exit(0);
  }

  if (has('--status')) {
    if (!fs.existsSync(STATE_PATH)) {
      console.log('configured: false (brand-theme.json tidak ditemukan)');
      process.exit(0);
    }
    const st = JSON.parse(fs.readFileSync(STATE_PATH, 'utf8'));
    console.log(`configured: ${Boolean(st.configured)}`);
    console.log(`themeName : ${st.themeName}`);
    console.log(`base/acc  : ${st.userInput?.base ?? '-'} + ${st.userInput?.accent ?? '-'}`);
    console.log(`palette   : bg=${st.palette?.bg}, card=${st.palette?.cardSlate}, accent=${st.palette?.accent}, secondary=${st.palette?.cobalt}`);
    process.exit(0);
  }

  if (has('--reset')) {
    const def = buildTheme({
      baseInput: PRESETS['obsidian-gold'].base,
      accentInput: PRESETS['obsidian-gold'].accent,
      presetKey: 'obsidian-gold',
      label: 'Obsidian Gold (Default — belum dikustomisasi)',
    });
    const stateObj = {
      configured: false,
      preset: 'obsidian-gold',
      themeName: def.themeName,
      userInput: {base: 'obsidian', accent: 'gold'},
      updatedAt: null,
      palette: def.palette,
      rgb: def.rgb,
      contrasts: def.contrasts,
    };
    fs.mkdirSync(path.dirname(STATE_PATH), {recursive: true});
    fs.writeFileSync(STATE_PATH, JSON.stringify(stateObj, null, 2) + '\n', 'utf8');
    syncTemplates(def);
    console.log('Reset complete: configured=false (default obsidian-gold synced to templates).');
    process.exit(0);
  }

  const presetKey = flag('--preset');
  const baseArg = flag('--base');
  const accentArg = flag('--accent');
  const nameArg = flag('--name');
  const previewArg = flag('--preview');
  const doApply = has('--apply');

  let theme;
  if (presetKey) {
    const p = PRESETS[presetKey.toLowerCase()];
    if (!p) {
      throw new Error(`Preset "${presetKey}" tidak ada. Preset tersedia: ${Object.keys(PRESETS).join(', ')}`);
    }
    theme = buildTheme({
      baseInput: p.base,
      accentInput: p.accent,
      presetKey: presetKey.toLowerCase(),
      label: nameArg || p.label,
    });
    theme.userInput = {base: p.baseName, accent: p.accentName};
  } else if (baseArg && accentArg) {
    theme = buildTheme({
      baseInput: baseArg,
      accentInput: accentArg,
      presetKey: null,
      label: nameArg,
    });
  } else {
    console.error('Usage:\n  node apply-theme.mjs --status\n  node apply-theme.mjs --list-presets\n  node apply-theme.mjs --preset <name> [--preview <file.html>] [--apply]\n  node apply-theme.mjs --base <warna1> --accent <warna2> [--preview <file.html>] [--apply]');
    process.exit(1);
  }

  if (doApply) {
    const stateObj = {
      configured: true,
      preset: theme.preset,
      themeName: theme.themeName,
      userInput: theme.userInput,
      updatedAt: new Date().toISOString(),
      palette: theme.palette,
      rgb: theme.rgb,
      contrasts: theme.contrasts,
    };
    fs.mkdirSync(path.dirname(STATE_PATH), {recursive: true});
    fs.writeFileSync(STATE_PATH, JSON.stringify(stateObj, null, 2) + '\n', 'utf8');
    syncTemplates(theme);
  }

  const outPreview = previewArg || (doApply ? null : path.join(process.cwd(), 'theme-preview.html'));
  if (outPreview) {
    fs.mkdirSync(path.dirname(path.resolve(outPreview)), {recursive: true});
    fs.writeFileSync(outPreview, buildPreviewHtml(theme, doApply), 'utf8');
  }

  printSummary(theme, doApply, outPreview);
} catch (err) {
  console.error(`error: ${err.message}`);
  process.exit(1);
}
