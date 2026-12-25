// Full Mograph SFX - recipe registry (voices + named presets). IDs S-NNN are assigned by registration order and are STABLE:
// never reorder or renumber: a removed recipe leaves a gap (retire(n)); new recipes go at the very end.
// Every generator is deterministic given (pitch factor p, seeded rng r) and returns a mono Float32Array or a stereo {L, R}.
import {SR, len, env, mul, mix, gain, delay, normalize, svf, sine, osc, partials, pluck, noise, am, saturate, bitcrush, wander, semi} from './dsp.mjs';

// ---------- voices ----------
const V = {
  click: (c, {f = 3500, q = 1.2, dur = 0.04, tone = 2200, toneG = 0.6, knock = 0, curve = 4} = {}) => {
    const n = len(dur);
    let o = mix(mul(svf(noise(n, c.r), f * c.p, q, 'bp'), env(n, 0.0005, curve)), gain(mul(sine(n, tone * c.p), env(n, 0.0005, curve + 1)), toneG));
    if (knock) o = mix(o, gain(mul(sine(n, knock * c.p, knock * 0.7 * c.p), env(n, 0.001, 5)), 0.7));
    return normalize(o);
  },
  thud: (c, {f0 = 110, f1 = 48, dur = 0.22, curve = 0.5, noiseG = 0.5, nf = 1800, decay = 2} = {}) => {
    const n = len(dur);
    const nn = len(Math.min(0.03, dur));
    const tick = gain(mul(svf(noise(nn, c.r), nf, 0.8, 'lp'), env(nn, 0.001, 2)), noiseG);
    return normalize(mix(mul(sine(n, f0 * c.p, f1 * c.p, curve), env(n, 0.003, decay)), tick));
  },
  sub: (c, {f0 = 70, f1 = 40, dur = 0.55, curve = 0.5, crack = 0.8, tail = 0.3, sat = 0} = {}) => {
    const n = len(dur);
    const nt = len(dur * 0.75);
    const cr = gain(mul(svf(noise(len(0.08), c.r), 2400, 0.9, 'bp'), env(len(0.08), 0.0005, 3)), crack);
    const tl = gain(mul(svf(noise(nt, c.r), 800, 0.7, 'lp'), env(nt, 0.005, 3)), tail);
    let o = mix(mul(sine(n, f0 * c.p, f1 * c.p, curve), env(n, 0.003, 2)), cr, tl);
    if (sat) o = saturate(o, sat);
    return normalize(o);
  },
  // filtered-noise sweep. shape arc|rise|fall; optional stereo pan sweep [from, to] in -1..1
  sweep: (c, {dur = 0.4, lo = 400, hi = 3600, shape = 'arc', q = 1.4, mode = 'bp', aFrac = 0.55, curve = 2, pan = null, tone = 0} = {}) => {
    const n = len(dur);
    const cf = (t) => (shape === 'arc' ? lo + (hi - lo) * Math.sin(Math.PI * t) : shape === 'rise' ? lo + (hi - lo) * t : hi + (lo - hi) * t) * c.p;
    let x = mul(svf(noise(n, c.r), cf, q, mode), env(n, dur * aFrac, curve));
    if (tone) x = mix(x, gain(mul(sine(n, lo * 0.5 * c.p, hi * 0.5 * c.p, 1), env(n, dur * aFrac, curve)), tone));
    x = normalize(x);
    if (!pan) return x;
    const L = new Float32Array(n);
    const R = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const a = ((pan[0] + (pan[1] - pan[0]) * (i / n) + 1) * Math.PI) / 4;
      L[i] = x[i] * Math.cos(a);
      R[i] = x[i] * Math.sin(a);
    }
    return {L, R};
  },
  bell: (c, {f = 880, dur = 0.7, kind = 'bell', decay = 1, att = 0.002, click = 0} = {}) => {
    const K = {
      bell: [[1, 2.76, 5.4, 8.93], [1, 0.5, 0.25, 0.12]],
      glass: [[1, 2.32, 4.25, 6.63], [1, 0.6, 0.3, 0.15]],
      chime: [[1, 2, 3, 4.2], [1, 0.5, 0.33, 0.2]],
      metal: [[1, 1.59, 2.14, 2.3, 2.65], [1, 0.7, 0.5, 0.4, 0.3]],
      bowl: [[1, 2.71, 5.04], [1, 0.5, 0.25]],
      pure: [[1], [1]],
    }[kind];
    const n = len(dur);
    let o = mul(partials(n, f * c.p, K[0], K[1], K[0].map((_, k) => (dur * decay) / (1 + k * 0.7))), env(n, att, 0));
    if (click) o = mix(o, gain(mul(svf(noise(len(0.01), c.r), 5000, 1, 'hp'), env(len(0.01), 0.0005, 3)), click));
    return normalize(o);
  },
  blip: (c, {f0 = 1150, f1 = 1500, dur = 0.06, shape = 'sine', curve = 1, decay = 2, vib = 0} = {}) => {
    const n = len(dur);
    let o = osc(n, f0 * c.p, f1 * c.p, curve, shape);
    if (shape !== 'sine') o = svf(o, 6000, 0.7, 'lp');
    if (vib) o = am(o, vib, 0.3);
    return normalize(mul(o, env(n, 0.002, decay)));
  },
  tex: (c, {dur = 0.4, f0 = 3000, f1 = 3000, q = 1, mode = 'bp', amRate = 0, amDepth = 0, amShape = 'abs', att = 0.02, curve = 1.4} = {}) => {
    const n = len(dur);
    let x = svf(noise(n, c.r), (t) => (f0 + (f1 - f0) * t) * c.p, q, mode);
    if (amRate) x = am(x, amRate, amDepth, amShape);
    return normalize(mul(x, env(n, att, curve)));
  },
  ratchet: (c, {count = 7, gap = 0.033, f = 3500, q = 1.2, step = 0.04, rise = 0, clickDur = 0.04, tone = 2200} = {}) => {
    let out = new Float32Array(0);
    for (let k = 0; k < count; k++) {
      const ff = f * (1 + step * (k % 3)) * (1 + rise * k);
      out = mix(out, delay(gain(V.click(c, {f: ff, q, dur: clickDur, tone}), 0.8 + 0.2 * c.r()), k * gap));
    }
    return normalize(out);
  },
  bubbles: (c, {count = 5, spread = 0.4, f = 500, fSpan = 900, dur = 0.05, tail = 0.1} = {}) => {
    let out = new Float32Array(0);
    for (let k = 0; k < count; k++) {
      const n = len(dur + tail * c.r());
      const f0 = (f + c.r() * fSpan) * c.p;
      out = mix(out, delay(gain(mul(sine(n, f0, f0 * 1.8, 0.4), env(n, 0.002, 2.5)), 0.5 + 0.5 * c.r()), c.r() * spread));
    }
    return normalize(out);
  },
  pour: (c, {dur = 0.7, f0 = 900, f1 = 2200} = {}) => {
    const n = len(dur);
    const rip = wander(n, c.r, 18);
    let x = svf(noise(n, c.r), (t) => (f0 + (f1 - f0) * t) * c.p, 1.8, 'bp');
    x = mul(mul(x, rip.map((v) => 0.35 + 0.65 * v)), env(n, 0.05, 0.8));
    return normalize(mix(x, gain(V.bubbles(c, {count: 6, spread: dur * 0.9, f: 700, fSpan: 1200}), 0.4)));
  },
  splash: (c, {dur = 0.35, hi = 5000} = {}) => {
    const n = len(dur);
    const burst = mul(svf(noise(n, c.r), (t) => (hi - 3500 * t) * c.p, 0.9, 'bp'), env(n, 0.002, 3));
    return normalize(mix(burst, gain(V.bubbles(c, {count: 4, spread: 0.15, f: 600, fSpan: 1400}), 0.5), gain(mul(svf(noise(n, c.r), 900, 0.7, 'lp'), env(n, 0.01, 2)), 0.4)));
  },
  shatter: (c, {count = 14, spread = 0.5, fLo = 3000, fHi = 9000, crack = true} = {}) => {
    let out = new Float32Array(0);
    if (crack) {
      const n = len(0.03);
      out = mix(out, mul(svf(noise(n, c.r), (t) => (6000 - 3000 * t) * c.p, 0.9, 'bp'), env(n, 0.0005, 3)));
    }
    for (let k = 0; k < count; k++) {
      const n = len(0.08 + 0.15 * c.r());
      const f = (fLo + c.r() * (fHi - fLo)) * c.p;
      out = mix(out, delay(gain(partials(n, f, [1, 2.32], [1, 0.4], [0.12, 0.06]), 0.2 + 0.5 * c.r()), 0.03 + c.r() * spread));
    }
    return normalize(out);
  },
  crackle: (c, {count = 6, spread = 0.25, f = 4500, dur = 0.015} = {}) => {
    let out = new Float32Array(0);
    for (let k = 0; k < count; k++) {
      const n = len(dur);
      out = mix(out, delay(gain(mul(svf(noise(n, c.r), f * (0.7 + 0.6 * c.r()) * c.p, 1.2, 'bp'), env(n, 0.0003, 3)), 0.4 + 0.6 * (1 - k / count)), c.r() * spread));
    }
    return normalize(out);
  },
  sparkle: (c, {count = 8, spread = 0.3, f = 3000, fSpan = 3000, dur = 0.12} = {}) => {
    let out = new Float32Array(0);
    for (let k = 0; k < count; k++) {
      const n = len(dur);
      out = mix(out, delay(gain(mul(sine(n, (f + c.r() * fSpan) * c.p), env(n, 0.0005, 4.5)), 0.35 + 0.65 * c.r()), (k / count) * spread + c.r() * 0.015));
    }
    return normalize(out);
  },
  boing: (c, {f = 300, wob = 90, rate = 14, dur = 0.3, decayRate = 8} = {}) => {
    const n = len(dur);
    const o = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      const t = i / SR;
      ph += (2 * Math.PI * (f + wob * Math.sin(2 * Math.PI * rate * t) * Math.exp(-t * decayRate)) * c.p) / SR;
      o[i] = Math.sin(ph);
    }
    return normalize(mul(o, env(n, 0.005, 2)));
  },
  twang: (c, {f = 180, dur = 0.45} = {}) => {
    const n = len(dur);
    const o = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      ph += (2 * Math.PI * (f + 60 * Math.exp(-(i / SR) * 10)) * c.p) / SR;
      o[i] = Math.sin(ph) + 0.3 * Math.sin(2 * ph);
    }
    return normalize(mul(o, env(n, 0.004, 2.5)));
  },
  string: (c, {f = 330, dur = 0.8, damp = 0.5} = {}) => normalize(mul(pluck(len(dur), f * c.p, c.r, damp, 0.997), env(len(dur), 0.001, 0.7))),
  arp: (c, {notes = [523, 659, 784], step = 0.07, noteDur = 0.35, kind = 'pure', decay = 1, voice = 'bell', wave = 'square'} = {}) => {
    let out = new Float32Array(0);
    notes.forEach((f, k) => {
      const note = voice === 'blip' ? V.blip(c, {f0: f, f1: f, dur: noteDur, shape: wave, decay: 2.5}) : V.bell(c, {f, dur: noteDur, kind, decay});
      out = mix(out, delay(note, k * step));
    });
    return normalize(out);
  },
  servo: (c, {dur = 0.4, f0 = 120, f1 = 300, pulse = 0, lp = 1800, sat = 1.5} = {}) => {
    const n = len(dur);
    let o = svf(osc(n, f0 * c.p, f1 * c.p, 1, 'saw'), lp, 0.9, 'lp');
    if (pulse) o = am(o, pulse, 0.5);
    return normalize(mul(saturate(o, sat), env(n, dur * 0.2, 1.2)));
  },
  chirp: (c, {dur = 0.5, seg = 0.03, lo = 600, span = 2400} = {}) => {
    const n = len(dur);
    const o = new Float32Array(n);
    const sl = len(seg);
    let ph = 0;
    let fr = lo;
    for (let i = 0; i < n; i++) {
      if (i % sl === 0) fr = (lo + c.r() * span) * c.p;
      ph += (2 * Math.PI * fr) / SR;
      o[i] = Math.sin(ph) > 0 ? 0.5 : -0.5;
    }
    return normalize(mul(svf(o, 3000, 0.7, 'lp'), env(n, 0.02, 1.2)));
  },
  glitch: (c, {dur = 0.18, segs = 6, bits = 5, hold = 6, f = 1500} = {}) => {
    const n = len(dur);
    const o = new Float32Array(n);
    const sl = Math.floor(n / segs);
    for (let k = 0; k < segs; k++) {
      const ff = (200 + c.r() * f * 2) * c.p;
      o.set(osc(sl, ff, ff * (0.5 + c.r()), 1, c.r() < 0.5 ? 'square' : 'saw'), k * sl);
    }
    return normalize(mul(svf(bitcrush(o, bits, hold), 4500, 0.7, 'lp'), env(n, 0.001, 0.6)));
  },
  pad: (c, {f = 220, dur = 1.0, det = 1.006, lp0 = 300, lp1 = 2500, att = 0.45} = {}) => {
    const n = len(dur);
    const a = mix(osc(n, f * c.p, f * c.p, 1, 'saw'), osc(n, f * c.p * det, f * c.p * det, 1, 'saw'), osc(n, (f * c.p) / det, (f * c.p) / det, 1, 'saw'));
    return normalize(mul(svf(a, (t) => lp0 + (lp1 - lp0) * t, 0.9, 'lp'), env(n, dur * att, 1.5)));
  },
  heartbeat: (c, {f = 62, gap = 0.18} = {}) => {
    const n = len(0.16);
    const a = mul(sine(n, f * c.p * 1.4, f * c.p, 0.5), env(n, 0.004, 2.5));
    return normalize(mix(a, delay(gain(a, 0.7), gap)));
  },
  latch: (c) => normalize(mix(V.click(c, {f: 2800, dur: 0.04}), delay(gain(V.click(c, {f: 3850, dur: 0.04}), 0.7), 0.045), gain(V.click(c, {f: 900, q: 1.5, dur: 0.06, tone: 310, knock: 280}), 0.4))),
  bounce: (c, {f = 100, count = 3, first = 0.24, ratio = 0.62} = {}) => {
    let out = new Float32Array(0);
    let t = 0;
    let g = 1;
    let gap = first;
    for (let k = 0; k < count; k++) {
      out = mix(out, delay(gain(V.thud(c, {f0: f * (1 + 0.12 * k), f1: f * 0.5, dur: 0.12 + 0.04 * (count - k) * 0.5}), g), t));
      t += gap;
      gap *= ratio;
      g *= 0.6;
    }
    return normalize(out);
  },
};

// ---------- registry ----------
export const FAMILIES = ['Teks', 'Transisi', 'UI', 'Data', 'Dampak', 'Cairan', 'Material', 'Logam dan kristal', 'Teknologi', 'Mekanik', 'Kaca dan pecah', 'Gravitasi', 'Karakter pixel', 'Kertas dan tinta', 'Status', 'Kamera', 'Gerak hidup'];
const BUS = {
  impact: {level: -5, send: 0.14},
  transition: {level: -10, send: 0.1},
  text: {level: -13, send: 0},
  ui: {level: -13, send: 0.06},
  micro: {level: -24, send: 0},
};
export const BUSES = BUS;
export const RECIPES = [];
// add(family, name, bus, use, gen, extra)  extra: {layers, triggers, lead, anchor, level, send, duck}
let nextId = 1;
const retire = (n) => {
  nextId += n; // IDs of removed recipes stay unused so existing cue sheets keep their meaning
};
const add = (family, name, bus, use, gen, extra = {}) => {
  const id = `S-${String(nextId++).padStart(3, '0')}`;
  RECIPES.push({id, family, name, bus, use, gen, layers: ['transient'], triggers: [], lead: 0, anchor: 0, level: BUS[bus].level, send: BUS[bus].send, duck: false, ...extra});
};
// shorthand for a single-voice preset: voice name + params
const v = (voice, params = {}) => Object.assign((c) => V[voice](c, params), {recipe: `${voice} ${JSON.stringify(params)}`});
const T = 'transient';
const B = 'body';
const TL = 'tail';
const WHOOSH_LEAD = 120; // ms: calculated working default for whoosh/riser (100-133 ms), style-bible A-3

// ---- Teks ----
add('Teks', 'Tick huruf', 'text', 'Huruf muncul berurutan, cascade, rain', v('click', {f: 5200, q: 2, dur: 0.02, tone: 3800, toneG: 0.4}), {triggers: ['T-02', 'T-39', 'T-15']});
add('Teks', 'Ketikan keyboard lembut', 'text', 'Typewriter halus, teleprompter', v('click', {f: 2600, q: 1.1, dur: 0.035, tone: 900, toneG: 0.5, knock: 260}), {layers: [T, B], triggers: ['T-04', 'T-49']});
add('Teks', 'Ketikan mekanik', 'text', 'Typewriter tegas, mesin ketik', v('click', {f: 3000, q: 1.3, dur: 0.05, tone: 1800, toneG: 0.7, knock: 420, curve: 5}), {layers: [T, B], triggers: ['T-04', 'T-19', 'O-16']});
add('Teks', 'Slam kata (thud tipis)', 'text', 'Kata masuk menghantam dan mengunci', v('thud', {f0: 140, f1: 60, dur: 0.2, noiseG: 0.4, decay: 2.2}), {layers: [T, B], level: -11, triggers: ['T-03', 'T-37']});
add('Teks', 'Chirp digital', 'text', 'Scramble / decode karakter acak', v('chirp', {dur: 0.5, lo: 600, span: 2400}), {layers: [B], triggers: ['T-05', 'T-18']});
add('Teks', 'Roll odometer', 'text', 'Digit atau kata menggulung vertikal', v('ratchet', {count: 9, gap: 0.028, f: 2200, q: 1.6, step: 0.06, tone: 1500}), {layers: [T, B], triggers: ['T-06', 'T-36']});
add('Teks', 'Swish sorotan', 'text', 'Chip cyan menyapu di belakang kata', v('sweep', {dur: 0.25, lo: 2500, hi: 6500, shape: 'rise', q: 1.6, aFrac: 0.3, curve: 2}), {layers: [B], triggers: ['T-10', 'T-24', 'T-46']});
add('Teks', 'Pop kata', 'text', 'Kata pop sinkron dengan ucapan', v('blip', {f0: 520, f1: 980, dur: 0.07, curve: 0.6, decay: 3}), {triggers: ['T-29', 'T-28']});
add('Teks', 'Cascade tick naik', 'text', 'Rangkaian tick naik nada untuk cascade huruf', v('ratchet', {count: 8, gap: 0.04, f: 3000, q: 1.6, rise: 0.12, tone: 2400, clickDur: 0.03}), {layers: [T, B], triggers: ['T-02', 'T-39', 'T-15']});
add('Teks', 'Flap board', 'text', 'Papan flap memutar karakter', v('ratchet', {count: 8, gap: 0.05, f: 1800, q: 1.8, tone: 1200, clickDur: 0.03}), {layers: [T, B], triggers: ['T-19', 'O-16']});
add('Teks', 'Neon flicker', 'text', 'Teks neon berkedip lalu stabil', v('servo', {dur: 0.3, f0: 100, f1: 100, lp: 2500, pulse: 50, sat: 2.5}), {layers: [B], level: -16, triggers: ['T-20']});
add('Teks', 'Coretan marker', 'text', 'Underline dan lingkaran digambar tangan', v('tex', {dur: 0.35, f0: 4000, f1: 6500, mode: 'bp', q: 1.2, amRate: 28, amDepth: 0.7, att: 0.03}), {layers: [B], triggers: ['T-33', 'T-21']});
add('Teks', 'Stiker tempel', 'text', 'Kata distempel sebagai stiker', v('thud', {f0: 200, f1: 90, dur: 0.12, noiseG: 0.9, nf: 3000}), {layers: [T, B], triggers: ['T-40']});
add('Teks', 'Coret kata', 'text', 'Kata lama dicoret lalu diganti', v('sweep', {dur: 0.2, lo: 3000, hi: 5500, shape: 'rise', q: 2, aFrac: 0.2, curve: 1.5}), {layers: [B], triggers: ['T-32']});
add('Teks', 'Zoom punch', 'text', 'Kata membesar mendadak di penekanan', v('thud', {f0: 90, f1: 55, dur: 0.12}), {layers: [T], triggers: ['T-37', 'K-17']});

// ---- Transisi ----
add('Transisi', 'Whoosh pendek', 'transition', 'Pergantian beat cepat', v('sweep', {dur: 0.3, lo: 400, hi: 3600, shape: 'arc', aFrac: 0.5}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-03', 'X-24', 'X-14']});
add('Transisi', 'Whoosh panjang', 'transition', 'Perpindahan jauh, gerak inersia', v('sweep', {dur: 0.6, lo: 300, hi: 3000, shape: 'arc', q: 1.2, aFrac: 0.55}), {layers: [B, TL], lead: WHOOSH_LEAD, triggers: ['X-03', 'X-23', 'X-32']});
add('Transisi', 'Whoosh geser kiri ke kanan', 'transition', 'Push, objek bergerak kiri ke kanan', v('sweep', {dur: 0.4, lo: 400, hi: 3400, shape: 'arc', aFrac: 0.5, pan: [-0.6, 0.6]}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-03', 'X-14', 'K-04']});
add('Transisi', 'Whoosh geser kanan ke kiri', 'transition', 'Push, objek bergerak kanan ke kiri', v('sweep', {dur: 0.4, lo: 400, hi: 3400, shape: 'arc', aFrac: 0.5, pan: [0.6, -0.6]}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-03', 'X-14', 'K-04']});
add('Transisi', 'Swoosh konvergen', 'transition', 'Elemen berkumpul ke satu titik', v('sweep', {dur: 0.35, lo: 800, hi: 5000, shape: 'fall', q: 1.5, aFrac: 0.3, curve: 2}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-08', 'X-33', 'X-40']});
add('Transisi', 'Swoosh divergen', 'transition', 'Elemen menyebar keluar', v('sweep', {dur: 0.35, lo: 800, hi: 5000, shape: 'rise', q: 1.5, aFrac: 0.3, curve: 2}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-20', 'X-11']});
add('Transisi', 'Riser pendek', 'transition', 'Antisipasi 0.5 detik sebelum hit/reveal', v('sweep', {dur: 0.5, lo: 200, hi: 3500, shape: 'rise', q: 1.1, aFrac: 0.92, curve: 1, tone: 0.3}), {layers: [B], anchor: 500, triggers: ['X-06', 'X-20', 'F-02']});
add('Transisi', 'Riser panjang', 'transition', 'Antisipasi 1.2 detik sebelum flash/pengungkapan', v('sweep', {dur: 1.2, lo: 160, hi: 4200, shape: 'rise', q: 1, aFrac: 0.94, curve: 1, tone: 0.35}), {layers: [B], anchor: 1200, triggers: ['F-01', 'F-02', 'F-03', 'F-04', 'X-21']});
add('Transisi', 'Reverse swell', 'transition', 'Napas tarik sebelum elemen mendarat', v('sweep', {dur: 0.45, lo: 200, hi: 2000, shape: 'rise', q: 0.9, mode: 'lp', aFrac: 0.9, curve: 1}), {layers: [B], anchor: 450, triggers: ['X-02', 'X-30', 'T-25']});
add('Transisi', 'Boom type-through', 'transition', 'Kata raksasa membesar menembus beat', v('sub', {f0: 62, f1: 38, dur: 0.7, crack: 0.3, tail: 0.5}), {layers: [T, B, TL], level: -8, send: 0.18, triggers: ['X-05', 'X-12', 'X-38']});
add('Transisi', 'Page flip', 'transition', 'Halaman dikupas atau dibalik', v('tex', {dur: 0.22, f0: 1800, f1: 4500, mode: 'bp', q: 0.9, amRate: 36, amDepth: 0.8, att: 0.01}), {layers: [B], lead: 60, triggers: ['X-16', 'X-22', 'X-23']});
add('Transisi', 'Elevator naik', 'transition', 'Beat lama naik, beat baru naik dari bawah', v('sweep', {dur: 0.5, lo: 300, hi: 2400, shape: 'rise', q: 1, aFrac: 0.7, tone: 0.2}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-24', 'X-37', 'K-14']});
add('Transisi', 'Elevator turun', 'transition', 'Gerak turun atau jatuh antar beat', v('sweep', {dur: 0.5, lo: 300, hi: 2400, shape: 'fall', q: 1, aFrac: 0.4, tone: 0.2}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-27', 'X-18', 'K-14']});
add('Transisi', 'Whip pan cepat', 'transition', 'Geser sangat cepat dengan blur', v('sweep', {dur: 0.22, lo: 800, hi: 6500, shape: 'arc', q: 1.8, aFrac: 0.45, pan: [-0.6, 0.6]}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-14', 'K-15', 'X-37']});
add('Transisi', 'Putar 3D', 'transition', 'Cube, pintu, flip: objek berputar di ruang', v('sweep', {dur: 0.55, lo: 300, hi: 2400, shape: 'arc', q: 1, aFrac: 0.5, tone: 0.35, pan: [-0.5, 0.5]}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-15', 'X-25', 'X-07', 'X-35']});
add('Transisi', 'Zoom menembus', 'transition', 'Maju menembus lubang, lensa, portal', v('sweep', {dur: 0.45, lo: 150, hi: 4500, shape: 'rise', q: 0.9, aFrac: 0.75, tone: 0.4}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['X-12', 'X-38', 'X-39', 'X-40']});

// ---- UI ----
add('UI', 'Klik', 'ui', 'Tombol ditekan, pilihan dipilih', v('click', {f: 3500, q: 1.2, dur: 0.04, tone: 2200}), {triggers: ['O-07', 'H-17']});
add('UI', 'Toggle on', 'ui', 'Saklar menyala', v('blip', {f0: 600, f1: 900, dur: 0.08, curve: 0.8, decay: 2}), {triggers: ['O-07']});
add('UI', 'Toggle off', 'ui', 'Saklar mati', v('blip', {f0: 900, f1: 560, dur: 0.08, curve: 0.8, decay: 2}), {triggers: ['O-07']});
add('UI', 'Pop', 'ui', 'Elemen kecil muncul', v('blip', {f0: 520, f1: 980, dur: 0.07, curve: 0.6, decay: 3}), {triggers: ['O-07', 'M-01']});
add('UI', 'Ripple tap', 'ui', 'Riak halus setelah tap', v('bell', {f: 1180, dur: 0.4, kind: 'pure', decay: 0.7}), {layers: [T, TL], triggers: ['H-18', 'B-19']});
add('UI', 'Notifikasi', 'ui', 'Notifikasi masuk', v('arp', {notes: [988, 1319], step: 0.09, noteDur: 0.35, kind: 'pure'}), {layers: [T, TL], triggers: ['O-07']});
add('UI', 'Blip loading', 'ui', 'Indikator loading kecil', v('blip', {f0: 1150, f1: 1500, dur: 0.06}), {triggers: ['O-07', 'B-33']});
add('UI', 'Percikan like', 'ui', 'Like, bintang, kilau kecil', v('sparkle', {count: 7, spread: 0.25, f: 3000, fSpan: 3000}), {layers: [T, TL], triggers: ['E-23', 'E-10']});
add('UI', 'Snap magnet', 'ui', 'Objek menempel / terkunci', (c) => normalize(mix(V.click(c, {f: 2500, q: 1.4, dur: 0.05, tone: 2500, toneG: 0.5}), gain(V.bell(c, {f: 2500, dur: 0.12, kind: 'pure', decay: 0.6}), 0.5))), {layers: [T, TL], triggers: ['M-07', 'T-25']});
add('UI', 'Tap lembut', 'ui', 'Sentuhan ringan, kartu disentuh', v('click', {f: 1400, q: 0.9, dur: 0.05, tone: 700, toneG: 0.7, knock: 200}), {triggers: ['O-07', 'H-17']});
add('UI', 'Hover tick', 'ui', 'Kursor melintas elemen', v('click', {f: 6000, q: 2, dur: 0.012, tone: 4000, toneG: 0.3}), {triggers: ['H-17', 'H-05']});
add('UI', 'Swipe ringan', 'ui', 'Geser kartu atau panel kecil', v('sweep', {dur: 0.18, lo: 1500, hi: 4500, shape: 'arc', q: 1.2, aFrac: 0.4}), {layers: [B], lead: 40, triggers: ['X-04', 'X-36']});
add('UI', 'Tombol ditekan', 'ui', 'Tombol mengecil saat ditekan', (c) => normalize(mix(V.click(c, {f: 1800, q: 1, dur: 0.04, tone: 900}), gain(V.thud(c, {f0: 160, f1: 90, dur: 0.07, noiseG: 0.1}), 0.7))), {layers: [T, B], triggers: ['O-07']});

// ---- Data ----
add('Data', 'Bar tumbuh', 'ui', 'Bar grafik naik, nada naik', v('blip', {f0: 420, f1: 1500, dur: 0.32, curve: 1.2, decay: 1}), {layers: [B], triggers: ['O-03', 'T-36']});
add('Data', 'Sapuan garis', 'ui', 'Garis grafik digambar (draw-on)', v('tex', {dur: 0.3, f0: 1500, f1: 5200, mode: 'bp', q: 1.4, att: 0.05}), {layers: [B], triggers: ['O-03', 'T-21', 'B-07']});
add('Data', 'Tick hitung cepat', 'ui', 'Angka berlari cepat lalu melambat', v('ratchet', {count: 12, gap: 0.025, f: 4200, q: 2, rise: 0.03, tone: 3000, clickDur: 0.025}), {layers: [T, B], triggers: ['T-36', 'T-06']});
add('Data', 'Isi donut', 'ui', 'Busur donut atau gauge terisi', v('blip', {f0: 350, f1: 1000, dur: 0.5, shape: 'tri', curve: 1, decay: 1.2, vib: 9}), {layers: [B], triggers: ['O-03']});
add('Data', 'Ping data', 'ui', 'Titik data muncul', v('bell', {f: 1900, dur: 0.5, kind: 'pure', decay: 0.8, click: 0.2}), {layers: [T, TL], triggers: ['O-03', 'B-28']});
add('Data', 'Data tiga nada', 'ui', 'Tiga titik data berurutan', v('arp', {notes: [1200, 1500, 1800], step: 0.06, noteDur: 0.25, kind: 'pure'}), {layers: [T, TL], triggers: ['O-03']});
add('Data', 'Pulse readout', 'ui', 'Angka HUD berdenyut', v('blip', {f0: 900, f1: 900, dur: 0.05, shape: 'tri'}), {triggers: ['O-03', 'H-07']});
add('Data', 'Meter segmen', 'ui', 'Segmen meter terisi satu per satu', v('ratchet', {count: 10, gap: 0.04, f: 2800, q: 1.4, rise: 0.05, tone: 2000, clickDur: 0.03}), {layers: [T, B], triggers: ['O-03']});
add('Data', 'Sinyal terkunci', 'ui', 'Nilai terkunci pada target', v('arp', {notes: [880, 1320], step: 0.05, noteDur: 0.3, kind: 'pure'}), {layers: [T, TL], triggers: ['O-03', 'O-22']});

// ---- Dampak ----
add('Dampak', 'Hit', 'impact', 'Pukulan sedang, momen penting', v('sub', {f0: 90, f1: 50, dur: 0.3, crack: 0.9, tail: 0.25}), {layers: [T, B], duck: true, triggers: ['X-06', 'M-03']});
add('Dampak', 'Impact + sub', 'impact', 'Hit besar dengan sub rendah', v('sub', {f0: 70, f1: 38, dur: 0.65, crack: 0.8, tail: 0.35, sat: 1.4}), {layers: [T, B, TL], duck: true, send: 0.2, triggers: ['F-02', 'F-03', 'X-20']});
add('Dampak', 'Low thump', 'impact', 'Denyut rendah, tekanan', v('thud', {f0: 75, f1: 42, dur: 0.35, noiseG: 0.1, decay: 2.2}), {layers: [B], duck: true, triggers: ['E-13', 'H-16']});
add('Dampak', 'Thud stempel', 'impact', 'Objek mendarat seperti stempel', v('thud', {f0: 130, f1: 60, dur: 0.2, noiseG: 0.6}), {layers: [T, B], duck: true, triggers: ['X-06', 'T-40', 'O-10']});
add('Dampak', 'Rattle shake', 'impact', 'Getaran, objek terguncang', v('ratchet', {count: 6, gap: 0.025, f: 1800, q: 1.1, step: 0.05, tone: 900, clickDur: 0.03}), {layers: [T, B], triggers: ['T-12', 'E-14']});
add('Dampak', 'Boom besar', 'impact', 'Ledakan, flash, benturan besar', v('sub', {f0: 62, f1: 34, dur: 0.9, crack: 0.5, tail: 0.5, sat: 1.8}), {layers: [T, B, TL], duck: true, send: 0.22, triggers: ['F-02', 'F-03', 'F-01']});
add('Dampak', 'Impact kick', 'impact', 'Hit rendah pendek untuk kamera', v('thud', {f0: 80, f1: 45, dur: 0.14, noiseG: 0.2}), {layers: [T], duck: true, triggers: ['K-16']});
add('Dampak', 'Slam berat', 'impact', 'Benda berat menghantam dengan ekor', v('sub', {f0: 55, f1: 32, dur: 0.8, crack: 0.6, tail: 0.5, sat: 2}), {layers: [T, B, TL], duck: true, send: 0.35, triggers: ['X-27', 'M-03']});
add('Dampak', 'Punch tipis', 'impact', 'Pukulan tipis dan cepat', v('click', {f: 1200, q: 0.8, dur: 0.06, tone: 600, knock: 160}), {layers: [T], triggers: ['K-17', 'T-37']});
add('Dampak', 'Crack impact', 'impact', 'Benturan dengan retakan', (c) => normalize(mix(V.thud(c, {f0: 100, f1: 50, dur: 0.22}), gain(V.crackle(c, {count: 5, spread: 0.12, f: 3500}), 0.6))), {layers: [T, B], duck: true, triggers: ['F-03', 'X-17']});
add('Dampak', 'Stamp bounce', 'impact', 'Stempel mendarat lalu memantul sekali', v('bounce', {f: 110, count: 2, first: 0.14, ratio: 0.7}), {layers: [T, B], duck: true, triggers: ['X-06']});
add('Dampak', 'Vignette thump', 'impact', 'Tepi layar menggelap berdenyut', v('thud', {f0: 55, f1: 40, dur: 0.5, noiseG: 0, decay: 1.8}), {layers: [B], triggers: ['E-13']});

// ---- Cairan ----
add('Cairan', 'Air bergerak', 'ui', 'Gerakan air lembut', v('tex', {dur: 0.5, f0: 600, f1: 1400, mode: 'bp', q: 0.8, amRate: 5, amDepth: 0.5, att: 0.1}), {layers: [B], triggers: ['B-15', 'M-08']});
add('Cairan', 'Menuang', 'ui', 'Cairan dituang', v('pour', {}), {layers: [B], triggers: ['O-23', 'M-08']});
add('Cairan', 'Gelembung', 'ui', 'Gelembung naik', v('bubbles', {count: 8, spread: 0.6}), {layers: [T, B], triggers: ['B-15', 'F-01']});
add('Cairan', 'Splash tipis', 'ui', 'Percikan air singkat', v('splash', {}), {layers: [T, B], triggers: ['E-09', 'X-28']});
add('Cairan', 'Tetes', 'ui', 'Satu tetes jatuh', (c) => normalize(mix(V.bubbles(c, {count: 1, spread: 0, f: 900, fSpan: 300}), delay(gain(V.bell(c, {f: 1800, dur: 0.3, kind: 'pure', decay: 0.5}), 0.25), 0.03))), {layers: [T, TL], triggers: ['X-28', 'E-35']});
add('Cairan', 'Banjir cairan naik', 'transition', 'Cairan flash naik dari bawah', (c) => normalize(mix(V.sweep(c, {dur: 0.5, lo: 200, hi: 1800, shape: 'rise', q: 1.2, aFrac: 0.9, curve: 1}), gain(V.bubbles(c, {count: 10, spread: 0.5}), 0.4))), {layers: [B], anchor: 500, triggers: ['F-01']});
add('Cairan', 'Bubble pop', 'ui', 'Gelembung pecah', v('blip', {f0: 600, f1: 1500, dur: 0.04, curve: 0.5, decay: 3}), {triggers: ['B-15']});
add('Cairan', 'Ombak swell', 'ui', 'Gelombang cairan naik turun', v('tex', {dur: 0.8, f0: 400, f1: 1200, mode: 'lp', q: 0.8, att: 0.35, curve: 1.6}), {layers: [B, TL], triggers: ['B-44', 'F-01']});

// ---- Material ----
add('Material', 'Kertas gesek', 'ui', 'Kertas atau kartu bergeser', v('tex', {dur: 0.3, f0: 4200, f1: 4200, mode: 'hp', q: 0.9, amRate: 28, amDepth: 0.6, att: 0.02}), {layers: [B], triggers: ['B-14', 'B-30', 'O-20']});
add('Material', 'Kain swish', 'ui', 'Kain atau tirai bergerak', v('tex', {dur: 0.35, f0: 1200, f1: 2800, mode: 'bp', q: 0.8, amRate: 9, amDepth: 0.3, att: 0.08}), {layers: [B], triggers: ['X-23', 'O-15']});
add('Material', 'Gesekan', 'ui', 'Gesekan permukaan', v('tex', {dur: 0.25, f0: 2200, f1: 2200, mode: 'bp', q: 2, amRate: 60, amDepth: 0.6, att: 0.02}), {layers: [B], triggers: ['O-12']});
add('Material', 'Taktil tap', 'ui', 'Ketukan taktil pada material', v('click', {f: 1800, q: 1, dur: 0.05, tone: 800, toneG: 0.6, knock: 250}), {triggers: ['O-15', 'O-12']});
add('Material', 'Kartu geser', 'ui', 'Kartu meluncur di permukaan', (c) => normalize(mix(V.tex(c, {dur: 0.2, f0: 2000, f1: 3500, mode: 'bp', q: 0.9, att: 0.02}), gain(V.thud(c, {f0: 200, f1: 120, dur: 0.05, noiseG: 0}), 0.3))), {layers: [B, T], triggers: ['X-04', 'M-06']});
add('Material', 'Kartu snap', 'ui', 'Kartu mendarat dengan klak', (c) => normalize(mix(V.click(c, {f: 2200, dur: 0.03}), gain(V.thud(c, {f0: 180, f1: 100, dur: 0.06, noiseG: 0}), 0.5))), {layers: [T, B], triggers: ['X-07', 'T-35']});
add('Material', 'Rustle halus', 'ui', 'Bahan renyah bergesek halus', v('tex', {dur: 0.4, f0: 5000, f1: 5000, mode: 'hp', q: 0.9, amRate: 17, amDepth: 0.7, att: 0.06}), {layers: [B], triggers: ['E-26', 'B-30']});
add('Material', 'Plastik klik', 'ui', 'Klik plastik keras', v('click', {f: 4200, q: 2.2, dur: 0.03, tone: 2800, toneG: 0.5}), {triggers: ['O-07', 'O-15']});

// ---- Logam dan kristal ----
add('Logam dan kristal', 'Resonansi logam', 'ui', 'Benda logam bergema', v('bell', {f: 440, dur: 1, kind: 'metal', decay: 1.2, click: 0.3}), {layers: [T, B, TL], triggers: ['O-01', 'O-12']});
add('Logam dan kristal', 'Denting kristal', 'ui', 'Kristal atau kaca berdenting', v('bell', {f: 2200, dur: 0.9, kind: 'glass', decay: 1}), {layers: [T, TL], triggers: ['B-45', 'E-32']});
add('Logam dan kristal', 'Bell chime', 'ui', 'Lonceng kecil', v('bell', {f: 880, dur: 1.2, kind: 'bell', decay: 1}), {layers: [T, B, TL], triggers: ['O-10']});
add('Logam dan kristal', 'Ding logam', 'ui', 'Ding tinggi, penanda', v('bell', {f: 2100, dur: 0.9, kind: 'metal', decay: 0.9}), {layers: [T, TL], triggers: ['O-10', 'O-16']});
add('Logam dan kristal', 'Singing bowl swell', 'ui', 'Mangkuk bernyanyi, suasana tenang', v('bell', {f: 330, dur: 1.8, kind: 'bowl', decay: 1.2, att: 0.02}), {layers: [B, TL], triggers: ['B-20', 'B-46']});
add('Logam dan kristal', 'Metal scrape', 'ui', 'Gesekan logam', v('tex', {dur: 0.4, f0: 3000, f1: 3000, mode: 'bp', q: 3, amRate: 40, amDepth: 0.6, att: 0.03}), {layers: [B], triggers: ['O-01', 'O-12']});
add('Logam dan kristal', 'Sparkle kristal', 'ui', 'Serpihan kristal berkilau', v('sparkle', {count: 10, spread: 0.4, f: 4000, fSpan: 4000}), {layers: [T, TL], triggers: ['E-23', 'E-04']});

// ---- Teknologi ----
add('Teknologi', 'Glitch kecil', 'ui', 'Gangguan sinyal singkat', v('glitch', {dur: 0.12}), {layers: [T, B], triggers: ['E-02', 'E-18', 'T-18']});
add('Teknologi', 'Blip digital', 'ui', 'Bunyi digital pendek', v('blip', {f0: 1800, f1: 1800, dur: 0.05, shape: 'square'}), {triggers: ['B-34', 'O-08']});
add('Teknologi', 'Tekstur sintetis', 'ui', 'Lapisan sintetis halus', v('pad', {f: 180, dur: 1}), {layers: [B, TL], level: -17, triggers: ['B-24', 'B-32']});
add('Teknologi', 'Data burst', 'ui', 'Semburan data cepat', v('glitch', {dur: 0.25, segs: 10, bits: 6, hold: 4}), {layers: [B], triggers: ['B-33', 'B-03']});
add('Teknologi', 'Scan beep', 'ui', 'Pemindai menyapu', v('blip', {f0: 900, f1: 2600, dur: 0.2, shape: 'saw', curve: 1, decay: 1.5}), {layers: [B], triggers: ['B-55', 'T-46']});
add('Teknologi', 'Boot arpeggio', 'ui', 'Sistem menyala berurutan', v('arp', {notes: [440, 554, 659, 880], step: 0.06, noteDur: 0.3, kind: 'pure'}), {layers: [T, TL], triggers: ['X-21', 'X-26']});
add('Teknologi', 'Error buzz', 'ui', 'Nada error halus', v('servo', {dur: 0.25, f0: 110, f1: 110, lp: 1200, pulse: 24, sat: 2}), {layers: [B], triggers: ['E-02', 'B-10']});
add('Teknologi', 'Static burst', 'ui', 'Derau statis singkat', v('tex', {dur: 0.2, f0: 3000, f1: 3000, mode: 'hp', q: 0.8, amRate: 90, amDepth: 0.9, att: 0.005}), {layers: [B], triggers: ['E-18', 'E-17']});
add('Teknologi', 'Digital stutter', 'ui', 'Suara tersendat digital', v('glitch', {dur: 0.2, segs: 4, bits: 4, hold: 10}), {layers: [B], triggers: ['E-02', 'X-17']});

// ---- Mekanik ----
add('Mekanik', 'Roda gigi', 'ui', 'Roda gigi berputar bertahap', (c) => normalize(mix(V.ratchet(c, {count: 10, gap: 0.045, f: 900, q: 1, tone: 500, clickDur: 0.05}), gain(V.servo(c, {dur: 0.5, f0: 140, f1: 170, lp: 900, sat: 1.2}), 0.3))), {layers: [T, B], triggers: ['B-36', 'M-02', 'O-13']});
add('Mekanik', 'Ratchet', 'ui', 'Klik bertahap, tuas, jam', v('ratchet', {}), {layers: [T, B], triggers: ['M-02', 'O-01']});
add('Mekanik', 'Klik tuas', 'ui', 'Tuas ditarik', (c) => normalize(mix(V.click(c, {f: 1600, q: 1, dur: 0.05, tone: 600, knock: 200}), delay(gain(V.thud(c, {f0: 140, f1: 80, dur: 0.1, noiseG: 0.1}), 0.6), 0.05))), {layers: [T, B], triggers: ['O-01']});
add('Mekanik', 'Boing pegas', 'ui', 'Pegas memantul', v('boing', {}), {layers: [B], triggers: ['M-05', 'O-01']});
add('Mekanik', 'Klak latch', 'ui', 'Kait terkunci dua langkah', v('latch', {}), {layers: [T, B], triggers: ['O-01', 'M-02']});
add('Mekanik', 'Servo pendek', 'ui', 'Motor kecil bergerak', v('servo', {dur: 0.35}), {layers: [B], triggers: ['O-13', 'O-12']});
add('Mekanik', 'Piston hiss', 'ui', 'Desis piston atau uap', (c) => normalize(mix(V.tex(c, {dur: 0.3, f0: 2500, f1: 2500, mode: 'hp', q: 0.8, att: 0.01, curve: 2}), gain(V.thud(c, {f0: 120, f1: 70, dur: 0.08, noiseG: 0}), 0.5))), {layers: [T, B], triggers: ['O-13', 'O-01']});
add('Mekanik', 'Gembok klik', 'ui', 'Gembok terbuka atau terkunci', (c) => normalize(mix(V.ratchet(c, {count: 2, gap: 0.07, f: 2600, q: 1.3, tone: 1800}), delay(gain(V.bell(c, {f: 1500, dur: 0.25, kind: 'metal', decay: 0.7}), 0.35), 0.08))), {layers: [T, B], triggers: ['O-01', 'F-04']});

// ---- Kaca dan pecah ----
add('Kaca dan pecah', 'Retak kaca', 'ui', 'Retakan menjalar', v('crackle', {}), {layers: [T, B], triggers: ['F-03', 'E-32']});
add('Kaca dan pecah', 'Kepingan berdenting', 'ui', 'Pecahan jatuh dan berdenting', v('shatter', {count: 18, spread: 0.6, crack: false}), {layers: [B, TL], triggers: ['F-03', 'X-11']});
add('Kaca dan pecah', 'Pecah mosaik', 'ui', 'Banyak kepingan pecah serentak', v('shatter', {count: 24, spread: 0.6}), {layers: [T, B, TL], send: 0.15, triggers: ['X-11', 'X-19', 'F-03']});
add('Kaca dan pecah', 'Glass tap', 'ui', 'Ketukan pada kaca', v('bell', {f: 3000, dur: 0.25, kind: 'glass', decay: 0.8, click: 0.3}), {layers: [T, TL], triggers: ['B-31', 'X-36']});
add('Kaca dan pecah', 'Shard slide', 'ui', 'Pecahan meluncur', v('tex', {dur: 0.3, f0: 3500, f1: 6000, mode: 'bp', q: 1.2, amRate: 70, amDepth: 0.6, att: 0.02}), {layers: [B], triggers: ['X-11']});

// ---- Gravitasi ----
add('Gravitasi', 'Thud jatuh', 'ui', 'Benda jatuh ke dasar', v('thud', {f0: 100, f1: 55, dur: 0.25}), {layers: [T, B], level: -10, triggers: ['M-03', 'X-27', 'T-13']});
add('Gravitasi', 'Pantulan bola', 'ui', 'Memantul tiga kali makin pelan', v('bounce', {f: 120, count: 3, first: 0.24, ratio: 0.62}), {layers: [T, B], level: -10, triggers: ['M-03', 'T-13']});
add('Gravitasi', 'Klak tumpukan', 'ui', 'Benda menumpuk', (c) => normalize(mix(V.click(c, {f: 1500, q: 1, dur: 0.04, tone: 700, knock: 220}), gain(V.thud(c, {f0: 140, f1: 80, dur: 0.1, noiseG: 0.1}), 0.5))), {layers: [T, B], triggers: ['X-27', 'X-18']});
add('Gravitasi', 'Tumpuk berat', 'ui', 'Tumpukan berat mendarat', (c) => normalize(mix(V.thud(c, {f0: 70, f1: 40, dur: 0.3, noiseG: 0.2}), gain(V.crackle(c, {count: 4, spread: 0.1, f: 2500}), 0.4))), {layers: [T, B], level: -9, duck: true, triggers: ['X-27', 'M-03']});
add('Gravitasi', 'Drop pitch', 'ui', 'Benda jatuh melewati layar', v('blip', {f0: 1200, f1: 200, dur: 0.25, curve: 0.8, decay: 1.5}), {layers: [B], triggers: ['M-03', 'X-18']});

// ---- Karakter pixel ----
add('Karakter pixel', 'Langkah pixel', 'ui', 'Karakter pixel melangkah', v('blip', {f0: 300, f1: 250, dur: 0.04, shape: 'square', decay: 3}), {triggers: ['O-02']});
add('Karakter pixel', 'Pop muncul pixel', 'ui', 'Karakter atau objek pixel muncul', v('blip', {f0: 400, f1: 1100, dur: 0.09, shape: 'square', curve: 0.6, decay: 2.5}), {triggers: ['O-02', 'B-57']});
add('Karakter pixel', 'Ketikan kecil', 'ui', 'Ketik pixel kecil', v('click', {f: 4500, q: 2, dur: 0.015, tone: 3000, toneG: 0.3}), {triggers: ['O-02', 'O-08']});
add('Karakter pixel', 'Sorak tipis', 'ui', 'Sorak kemenangan kecil', v('arp', {notes: [659, 784, 988, 1319], step: 0.05, noteDur: 0.2, voice: 'blip', wave: 'square'}), {layers: [T, B], triggers: ['O-02', 'O-19']});
add('Karakter pixel', 'Jump pixel', 'ui', 'Lompatan pixel naik', v('blip', {f0: 300, f1: 900, dur: 0.15, shape: 'square', curve: 0.8, decay: 1.5}), {triggers: ['O-02', 'O-19']});
add('Karakter pixel', 'Coin ping', 'ui', 'Koin, poin, pengumpulan', v('arp', {notes: [988, 1319], step: 0.05, noteDur: 0.25, voice: 'blip', wave: 'square'}), {layers: [T, TL], triggers: ['O-19', 'O-10']});

// ---- Kertas dan tinta ----
add('Kertas dan tinta', 'Sobek', 'ui', 'Kertas disobek', v('tex', {dur: 0.38, f0: 2500, f1: 5000, mode: 'bp', q: 1.1, amRate: 160, amDepth: 0.8, att: 0.02, curve: 1.4}), {layers: [B], triggers: ['B-30', 'X-16', 'O-20']});
add('Kertas dan tinta', 'Lipat', 'ui', 'Kertas dilipat', (c) => normalize(mix(V.tex(c, {dur: 0.18, f0: 1600, f1: 1600, mode: 'bp', q: 0.9, att: 0.01, curve: 3}), gain(V.thud(c, {f0: 300, f1: 180, dur: 0.04, noiseG: 0}), 0.3))), {layers: [B, T], triggers: ['X-22', 'B-54', 'O-20']});
add('Kertas dan tinta', 'Gulung', 'ui', 'Perkamen digulung', v('tex', {dur: 0.5, f0: 1200, f1: 2400, mode: 'bp', q: 0.9, amRate: 22, amDepth: 0.6, att: 0.05}), {layers: [B], triggers: ['X-23']});
add('Kertas dan tinta', 'Tetes tinta', 'ui', 'Tinta menetes dan menyebar', (c) => normalize(mix(V.bubbles(c, {count: 1, spread: 0, f: 700, fSpan: 200}), gain(V.tex(c, {dur: 0.3, f0: 500, f1: 900, mode: 'lp', q: 0.8, att: 0.05}), 0.4))), {layers: [T, B], triggers: ['X-28', 'E-35', 'T-16']});
add('Kertas dan tinta', 'Splash cat', 'ui', 'Cat memercik', v('splash', {dur: 0.4, hi: 3800}), {layers: [T, B], triggers: ['E-35', 'T-16']});
add('Kertas dan tinta', 'Stempel kertas', 'ui', 'Stempel ke kertas', (c) => normalize(mix(V.thud(c, {f0: 150, f1: 70, dur: 0.14, noiseG: 0.5}), gain(V.tex(c, {dur: 0.1, f0: 3000, f1: 3000, mode: 'hp', att: 0.005}), 0.3))), {layers: [T, B], triggers: ['T-40', 'O-10']});

// ---- Status ----
add('Status', 'Chime berhasil', 'ui', 'Berhasil, selesai, lencana centang', v('arp', {notes: [880, 1320], step: 0.07, noteDur: 0.7, kind: 'chime', decay: 1}), {layers: [T, B, TL], send: 0.14, triggers: ['O-10', 'O-03']});
add('Status', 'Ping', 'ui', 'Penanda singkat', v('bell', {f: 1760, dur: 0.5, kind: 'pure', decay: 0.8}), {layers: [T, TL], triggers: ['O-07']});
add('Status', 'Nada error halus', 'ui', 'Gagal tanpa menyakitkan telinga', (c) => normalize(mix(mul(sine(len(0.11), 520 * c.p), env(len(0.11), 0.005, 1.5)), delay(mul(sine(len(0.14), 410 * c.p), env(len(0.14), 0.005, 1.5)), 0.12))), {layers: [B], triggers: ['E-02']});
add('Status', 'Unlock', 'ui', 'Kunci terbuka, fitur terbuka', (c) => normalize(mix(V.arp(c, {notes: [523, 659, 784, 1047], step: 0.08, noteDur: 0.5, kind: 'glass'}), delay(V.click(c, {f: 2800, dur: 0.04}), 0.01))), {layers: [T, TL], triggers: ['F-04', 'E-04']});
add('Status', 'Achievement', 'ui', 'Pencapaian, hasil akhir bagus', v('arp', {notes: [659, 784, 988, 1319, 1568], step: 0.06, noteDur: 0.6, kind: 'chime'}), {layers: [T, B, TL], send: 0.16, triggers: ['O-10', 'E-22']});
add('Status', 'Centang', 'ui', 'Lencana centang muncul', (c) => normalize(mix(V.blip(c, {f0: 700, f1: 1100, dur: 0.06}), delay(V.bell(c, {f: 1568, dur: 0.4, kind: 'pure', decay: 0.8}), 0.05))), {layers: [T, TL], triggers: ['O-10', 'O-03']});

// ---- (S-134..S-138 were ambience beds: removed 2026-11-16, owner found continuous air/hum beds to be noise; IDs retired, never reused) ----
retire(5);

// ---- Kamera ----
add('Kamera', 'Whoosh dolly lembut', 'transition', 'Dolly-in/out lembut', v('sweep', {dur: 0.8, lo: 200, hi: 1400, shape: 'arc', q: 0.8, aFrac: 0.5, curve: 2}), {layers: [B], level: -12, lead: WHOOSH_LEAD, triggers: ['K-08', 'K-12']});
add('Kamera', 'Orbit sweep', 'transition', 'Kamera mengorbit objek', v('sweep', {dur: 1, lo: 300, hi: 2000, shape: 'arc', q: 1, aFrac: 0.5, pan: [-0.5, 0.5]}), {layers: [B], level: -12, lead: WHOOSH_LEAD, triggers: ['K-09', 'X-31']});
add('Kamera', 'Crane rise', 'transition', 'Kamera naik atau turun', v('sweep', {dur: 0.9, lo: 150, hi: 1600, shape: 'rise', q: 0.9, aFrac: 0.6, curve: 2}), {layers: [B], level: -12, lead: WHOOSH_LEAD, triggers: ['K-14']});
add('Kamera', 'Whip kamera', 'transition', 'Kamera menyabet cepat', v('sweep', {dur: 0.2, lo: 900, hi: 7000, shape: 'arc', q: 1.8, aFrac: 0.45, pan: [-0.6, 0.6]}), {layers: [B], lead: WHOOSH_LEAD, triggers: ['K-15', 'X-14']});
add('Kamera', 'Reframe punch', 'impact', 'Reframe mendadak', (c) => normalize(mix(V.thud(c, {f0: 85, f1: 50, dur: 0.1, noiseG: 0.2}), gain(V.click(c, {f: 3000, dur: 0.02}), 0.3))), {layers: [T], triggers: ['K-17', 'K-16']});
add('Kamera', 'Rack focus tone', 'ui', 'Fokus berpindah, nada lembut', v('blip', {f0: 600, f1: 900, dur: 0.25, curve: 1, decay: 1}), {layers: [B], level: -18, triggers: ['K-10', 'X-30']});

// ---- Gerak hidup (micro, sangat halus, -24 dB) ----
add('Gerak hidup', 'Float tick', 'micro', 'Denyut sangat halus untuk float/bob', v('blip', {f0: 700, f1: 640, dur: 0.05, decay: 3}), {triggers: ['H-01', 'H-09']});
add('Gerak hidup', 'Heartbeat', 'micro', 'Detak lub-dub halus', v('heartbeat', {}), {layers: [B], triggers: ['H-16']});
add('Gerak hidup', 'Pulse ring ping', 'micro', 'Cincin berdenyut', v('bell', {f: 1500, dur: 0.35, kind: 'pure', decay: 0.7}), {layers: [T, TL], triggers: ['H-07', 'E-08']});
add('Gerak hidup', 'Shimmer tipis', 'micro', 'Kilau menyapu pelan', v('sweep', {dur: 0.4, lo: 3500, hi: 7500, shape: 'arc', q: 1.5, aFrac: 0.5}), {layers: [B], triggers: ['H-06', 'E-03']});
add('Gerak hidup', 'Blink lembut', 'micro', 'Kedip lembut', v('click', {f: 2200, q: 1, dur: 0.02, tone: 1200, toneG: 0.4}), {triggers: ['H-11']});
add('Gerak hidup', 'Scroll tick', 'micro', 'Loop scroll berdetak', v('ratchet', {count: 4, gap: 0.06, f: 2600, q: 1.4, tone: 1500, clickDur: 0.02}), {layers: [T, B], triggers: ['H-13', 'M-12']});
add('Gerak hidup', 'Orbit tick', 'micro', 'Titik kecil mengorbit', v('blip', {f0: 1300, f1: 1300, dur: 0.03, shape: 'tri', decay: 3}), {triggers: ['H-04', 'M-11']});
add('Gerak hidup', 'Ripple idle plop', 'micro', 'Riak idle', v('bubbles', {count: 1, spread: 0, f: 800, fSpan: 300}), {layers: [T, TL], triggers: ['H-18']});

export const byId = Object.fromEntries(RECIPES.map((r) => [r.id, r]));
export const PITCH_STEPS = [0, 1.2, -1.4, 0.6, -0.7, 1.6]; // semitones, all within +-2 (style: pitch acak +-2 semitone)
export const pitchFactor = (st) => semi(Math.max(-2, Math.min(2, st)));
