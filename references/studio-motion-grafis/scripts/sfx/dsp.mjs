// Full Mograph SFX - DSP primitives. No dependencies, deterministic (seeded PRNG passed in by the caller).
// Mono signals are Float32Array at SR; "stereo" is {L, R}. Used by recipes.mjs and render-stem.mjs.
/* global Buffer */
import fs from 'node:fs';

export const SR = 48000;

// ---------- randomness ----------
export const mulberry = (seed) => {
  let s = seed | 0;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

// ---------- basics ----------
export const len = (sec) => Math.max(1, Math.round(sec * SR));
export const db = (d) => Math.pow(10, d / 20);
export const toDb = (x) => 20 * Math.log10(Math.max(x, 1e-12));
export const semi = (s) => Math.pow(2, s / 12);
export const noise = (n, r) => {
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = r() * 2 - 1;
  return out;
};
// attack a seconds (linear), then power-curve decay over the rest
export const env = (n, a, curve = 3) => {
  const out = new Float32Array(n);
  const an = Math.max(1, Math.round(a * SR));
  for (let i = 0; i < n; i++) out[i] = i < an ? i / an : Math.pow(1 - (i - an) / Math.max(1, n - an), curve);
  return out;
};
export const mul = (a, b) => {
  const out = new Float32Array(a.length);
  for (let i = 0; i < a.length; i++) out[i] = a[i] * (b[i] ?? 0);
  return out;
};
export const mix = (...arrs) => {
  const n = Math.max(0, ...arrs.map((a) => a.length));
  const out = new Float32Array(n);
  for (const a of arrs) for (let i = 0; i < a.length; i++) out[i] += a[i];
  return out;
};
export const gain = (a, g) => {
  const out = new Float32Array(a.length);
  for (let i = 0; i < a.length; i++) out[i] = a[i] * g;
  return out;
};
export const delay = (a, sec) => {
  const d = Math.max(0, Math.round(sec * SR));
  const out = new Float32Array(a.length + d);
  out.set(a, d);
  return out;
};
export const peakOf = (a) => {
  let p = 0;
  for (let i = 0; i < a.length; i++) p = Math.max(p, Math.abs(a[i]));
  return p;
};
export const normalize = (a, target = 1) => {
  const p = peakOf(a);
  return p > 0 ? gain(a, target / p) : a;
};
export const reverse = (a) => Float32Array.from(a).reverse();
export const fadeEdges = (a, inSec, outSec) => {
  const out = Float32Array.from(a);
  const fi = Math.min(out.length, Math.round(inSec * SR));
  const fo = Math.min(out.length, Math.round(outSec * SR));
  for (let i = 0; i < fi; i++) out[i] *= i / fi;
  for (let i = 0; i < fo; i++) out[out.length - 1 - i] *= i / fo;
  return out;
};

// ---------- oscillators ----------
// phase-accumulated; f(t) interpolates f0 -> f1 by t^curve. shape: sine | tri | saw | square
export const osc = (n, f0, f1 = f0, curve = 1, shape = 'sine') => {
  const out = new Float32Array(n);
  let ph = 0;
  for (let i = 0; i < n; i++) {
    const t = i / n;
    const fr = f0 + (f1 - f0) * Math.pow(t, curve);
    ph += fr / SR;
    ph -= Math.floor(ph);
    out[i] =
      shape === 'sine'
        ? Math.sin(2 * Math.PI * ph)
        : shape === 'tri'
          ? 4 * Math.abs(ph - 0.5) - 1
          : shape === 'saw'
            ? 2 * ph - 1
            : ph < 0.5
              ? 1
              : -1;
  }
  return out;
};
export const sine = (n, f0, f1 = f0, curve = 1) => osc(n, f0, f1, curve, 'sine');
// FM: carrier c, modulator ratio, index (peak phase deviation), index decays with env power
export const fm = (n, carrier, ratio, index, indexDecay = 2) => {
  const out = new Float32Array(n);
  let pc = 0;
  let pm = 0;
  for (let i = 0; i < n; i++) {
    const t = i / n;
    pm += (carrier * ratio) / SR;
    const idx = index * Math.pow(1 - t, indexDecay);
    pc += carrier / SR;
    out[i] = Math.sin(2 * Math.PI * pc + idx * Math.sin(2 * Math.PI * pm));
  }
  return out;
};
// additive partials with per-partial exponential decay (seconds to -60 dB)
export const partials = (n, f, ratios, amps, decays) => {
  const out = new Float32Array(n);
  ratios.forEach((rt, k) => {
    const fr = f * rt;
    if (fr > SR / 2.2) return;
    const a = amps[k] ?? 0.5;
    const d = Math.max(0.005, decays[k] ?? decays[0]);
    const lam = 6.9078 / (d * SR);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      ph += fr / SR;
      out[i] += a * Math.sin(2 * Math.PI * ph) * Math.exp(-lam * i);
    }
  });
  return out;
};
// Karplus-Strong pluck
export const pluck = (n, f, r, damp = 0.5, decay = 0.996) => {
  const p = Math.max(2, Math.round(SR / f));
  const buf = noise(p, r);
  const out = new Float32Array(n);
  let prev = 0;
  for (let i = 0; i < n; i++) {
    const idx = i % p;
    const cur = buf[idx];
    out[i] = cur;
    const avg = (1 - damp) * cur + damp * 0.5 * (cur + prev);
    buf[idx] = avg * decay;
    prev = cur;
  }
  return out;
};

// ---------- filters / shapers ----------
// state-variable filter; cutoff number or fn(t01); mode lp | bp | hp | notch
export const svf = (input, cutoff, q = 0.7, mode = 'bp') => {
  const out = new Float32Array(input.length);
  let low = 0;
  let band = 0;
  const damp = 1 / q;
  const n = input.length;
  for (let i = 0; i < n; i++) {
    const fc = Math.min(SR / 6, Math.max(20, typeof cutoff === 'function' ? cutoff(i / n) : cutoff));
    const fco = 2 * Math.sin((Math.PI * fc) / SR);
    low += fco * band;
    const high = input[i] - low - damp * band;
    band += fco * high;
    out[i] = mode === 'lp' ? low : mode === 'hp' ? high : mode === 'notch' ? low + high : band;
  }
  return out;
};
export const saturate = (a, drive = 2) => {
  const out = new Float32Array(a.length);
  const k = Math.tanh(drive) || 1;
  for (let i = 0; i < a.length; i++) out[i] = Math.tanh(a[i] * drive) / k;
  return out;
};
export const bitcrush = (a, bits = 6, hold = 4) => {
  const out = new Float32Array(a.length);
  const lv = Math.pow(2, bits - 1);
  let h = 0;
  for (let i = 0; i < a.length; i++) {
    if (i % hold === 0) h = Math.round(a[i] * lv) / lv;
    out[i] = h;
  }
  return out;
};
export const ringmod = (a, f) => {
  const out = new Float32Array(a.length);
  for (let i = 0; i < a.length; i++) out[i] = a[i] * Math.sin((2 * Math.PI * f * i) / SR);
  return out;
};
// amplitude modulation: depth 0..1, rate Hz
export const am = (a, rate, depth = 0.5, shape = 'sine') => {
  const out = new Float32Array(a.length);
  for (let i = 0; i < a.length; i++) {
    const ph = (rate * i) / SR;
    const m = shape === 'abs' ? Math.abs(Math.sin(Math.PI * ph)) : 0.5 + 0.5 * Math.sin(2 * Math.PI * ph);
    out[i] = a[i] * (1 - depth + depth * m);
  }
  return out;
};
// varispeed resample (pitch + duration change)
export const resample = (a, rate) => {
  const n = Math.max(1, Math.floor(a.length / rate));
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = i * rate;
    const i0 = Math.floor(x);
    const fr = x - i0;
    out[i] = (a[i0] ?? 0) * (1 - fr) + (a[i0 + 1] ?? 0) * fr;
  }
  return out;
};
// two cascaded one-pole low-passes (12 dB/oct): the shared "halus, hangat" character (shared warm sound character)
export const warm = (a, fc = 9500) => {
  if (!fc) return a;
  const k = 1 - Math.exp((-2 * Math.PI * fc) / SR);
  const out = new Float32Array(a.length);
  let y1 = 0;
  let y2 = 0;
  for (let i = 0; i < a.length; i++) {
    y1 += k * (a[i] - y1);
    y2 += k * (y1 - y2);
    out[i] = y2;
  }
  return out;
};
// slow smooth random curve 0..1 (for ripples, flicker, breathing)
export const wander = (n, r, rateHz = 6) => {
  const step = Math.max(1, Math.round(SR / rateHz));
  const pts = Math.ceil(n / step) + 2;
  const v = Array.from({length: pts}, () => r());
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const k = Math.floor(i / step);
    const f = (i % step) / step;
    const s = f * f * (3 - 2 * f);
    out[i] = v[k] * (1 - s) + v[k + 1] * s;
  }
  return out;
};
// Haas widening: mono -> {L, R}
export const widen = (a, ms = 12) => ({L: a, R: delay(a, ms / 1000).subarray(0, a.length)});
export const toStereo = (x) => (x instanceof Float32Array ? {L: x, R: x} : x);

// ---------- reverb (Freeverb-lite, mono in -> stereo out) ----------
const COMBS = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617];
const APS = [556, 441, 341, 225];
export const reverb = (input, {size = 0.7, damp = 0.35, tail = 1.2} = {}) => {
  const scale = SR / 44100;
  const fb = Math.min(0.97, 0.7 + size * 0.28);
  const total = input.length + Math.round(tail * SR);
  const x = new Float32Array(total);
  x.set(input);
  const run = (spread) => {
    const out = new Float32Array(total);
    for (const base of COMBS) {
      const d = Math.round((base + spread) * scale);
      const buf = new Float32Array(d);
      let idx = 0;
      let lp = 0;
      for (let i = 0; i < total; i++) {
        const y = buf[idx];
        lp = y * (1 - damp) + lp * damp;
        buf[idx] = x[i] * 0.015 + lp * fb;
        idx = (idx + 1) % d;
        out[i] += y;
      }
    }
    let sig = out;
    for (const base of APS) {
      const d = Math.round((base + spread) * scale);
      const buf = new Float32Array(d);
      let idx = 0;
      const o2 = new Float32Array(total);
      for (let i = 0; i < total; i++) {
        const bo = buf[idx];
        o2[i] = -sig[i] + bo;
        buf[idx] = sig[i] + bo * 0.5;
        idx = (idx + 1) % d;
      }
      sig = o2;
    }
    return sig;
  };
  return {L: run(0), R: run(23)};
};

// ---------- FFT (analysis only) ----------
export const spectralCentroid = (a, start = 0, size = 4096) => {
  const n = size;
  const re = new Float32Array(n);
  const im = new Float32Array(n);
  for (let i = 0; i < n; i++) re[i] = (a[start + i] ?? 0) * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (n - 1)));
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) [re[i], re[j]] = [re[j], re[i]];
  }
  for (let l = 2; l <= n; l <<= 1) {
    const ang = (-2 * Math.PI) / l;
    for (let i = 0; i < n; i += l) {
      for (let k = 0; k < l / 2; k++) {
        const wr = Math.cos(ang * k);
        const wi = Math.sin(ang * k);
        const ur = re[i + k];
        const ui = im[i + k];
        const vr = re[i + k + l / 2] * wr - im[i + k + l / 2] * wi;
        const vi = re[i + k + l / 2] * wi + im[i + k + l / 2] * wr;
        re[i + k] = ur + vr;
        im[i + k] = ui + vi;
        re[i + k + l / 2] = ur - vr;
        im[i + k + l / 2] = ui - vi;
      }
    }
  }
  let num = 0;
  let den = 0;
  for (let k = 1; k < n / 2; k++) {
    const m = Math.hypot(re[k], im[k]);
    num += m * ((k * SR) / n);
    den += m;
  }
  return den > 0 ? num / den : 0;
};

// ---------- loudness (ITU-R BS.1770-4, 48 kHz) ----------
const biquad = (x, b, a) => {
  const y = new Float32Array(x.length);
  let x1 = 0;
  let x2 = 0;
  let y1 = 0;
  let y2 = 0;
  for (let i = 0; i < x.length; i++) {
    const o = b[0] * x[i] + b[1] * x1 + b[2] * x2 - a[1] * y1 - a[2] * y2;
    x2 = x1;
    x1 = x[i];
    y2 = y1;
    y1 = o;
    y[i] = o;
  }
  return y;
};
const kWeight = (x) =>
  biquad(
    biquad(x, [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]),
    [1, -2, 1],
    [1, -1.99004745483398, 0.99007225036621],
  );
// channels: array of Float32Array at SR. returns {lufs, blocks}
export const integratedLufs = (channels) => {
  const w = channels.map(kWeight);
  const blockLen = Math.round(0.4 * SR);
  const hop = Math.round(0.1 * SR);
  const energies = [];
  for (let s = 0; s + blockLen <= w[0].length; s += hop) {
    let sum = 0;
    for (const ch of w) {
      let ms = 0;
      for (let i = s; i < s + blockLen; i++) ms += ch[i] * ch[i];
      sum += ms / blockLen;
    }
    energies.push(sum);
  }
  const toL = (e) => -0.691 + 10 * Math.log10(Math.max(e, 1e-12));
  const abs = energies.filter((e) => toL(e) > -70);
  if (abs.length === 0) return {lufs: -Infinity, blocks: energies.length};
  const relThr = toL(abs.reduce((a, b) => a + b, 0) / abs.length) - 10;
  const gated = abs.filter((e) => toL(e) > relThr);
  return {lufs: gated.length ? toL(gated.reduce((a, b) => a + b, 0) / gated.length) : -Infinity, blocks: energies.length};
};

// ---------- WAV io ----------
export const readWav = (file) => {
  const buf = fs.readFileSync(file);
  if (buf.toString('ascii', 0, 4) !== 'RIFF' || buf.toString('ascii', 8, 12) !== 'WAVE') throw new Error(`${file}: not a RIFF/WAVE file`);
  let pos = 12;
  let fmt = null;
  let data = null;
  while (pos + 8 <= buf.length) {
    const id = buf.toString('ascii', pos, pos + 4);
    let size = buf.readUInt32LE(pos + 4);
    const body = pos + 8;
    if (id === 'fmt ') {
      fmt = {tag: buf.readUInt16LE(body), ch: buf.readUInt16LE(body + 2), sr: buf.readUInt32LE(body + 4), bits: buf.readUInt16LE(body + 14)};
      if (fmt.tag === 0xfffe) fmt.tag = buf.readUInt16LE(body + 24);
    } else if (id === 'data') {
      if (body + size > buf.length) size = buf.length - body;
      data = buf.subarray(body, body + size);
      break;
    }
    pos = body + size + (size % 2);
  }
  if (!fmt || !data) throw new Error(`${file}: missing fmt/data chunk`);
  const bytes = fmt.bits / 8;
  const frames = Math.floor(data.length / (bytes * fmt.ch));
  const chans = Array.from({length: fmt.ch}, () => new Float32Array(frames));
  for (let i = 0; i < frames; i++) {
    for (let c = 0; c < fmt.ch; c++) {
      const o = (i * fmt.ch + c) * bytes;
      let v;
      if (fmt.tag === 3 && fmt.bits === 32) v = data.readFloatLE(o);
      else if (fmt.bits === 16) v = data.readInt16LE(o) / 32768;
      else if (fmt.bits === 24) v = data.readIntLE(o, 3) / 8388608;
      else if (fmt.bits === 32) v = data.readInt32LE(o) / 2147483648;
      else if (fmt.bits === 8) v = (data.readUInt8(o) - 128) / 128;
      else throw new Error(`${file}: unsupported ${fmt.bits}-bit format`);
      chans[c][i] = v;
    }
  }
  return {sr: fmt.sr, channels: chans, frames};
};
// linear-interpolated resample of a channel from srcSr to SR
export const toRate = (a, srcSr) => {
  if (srcSr === SR) return a;
  const ratio = srcSr / SR;
  const n = Math.floor(a.length / ratio);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = i * ratio;
    const i0 = Math.floor(x);
    const f = x - i0;
    out[i] = (a[i0] ?? 0) * (1 - f) + (a[i0 + 1] ?? 0) * f;
  }
  return out;
};
export const writeWav16 = (file, L, R) => {
  const n = L.length;
  const buf = Buffer.alloc(44 + n * 4);
  buf.write('RIFF', 0);
  buf.writeUInt32LE(36 + n * 4, 4);
  buf.write('WAVE', 8);
  buf.write('fmt ', 12);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(2, 22);
  buf.writeUInt32LE(SR, 24);
  buf.writeUInt32LE(SR * 4, 28);
  buf.writeUInt16LE(4, 32);
  buf.writeUInt16LE(16, 34);
  buf.write('data', 36);
  buf.writeUInt32LE(n * 4, 40);
  const q = (v) => Math.max(-32768, Math.min(32767, Math.round(v * 32767)));
  for (let i = 0; i < n; i++) {
    buf.writeInt16LE(q(L[i]), 44 + i * 4);
    buf.writeInt16LE(q(R[i]), 46 + i * 4);
  }
  fs.writeFileSync(file, buf);
};
