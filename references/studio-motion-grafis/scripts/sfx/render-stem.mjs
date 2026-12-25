#!/usr/bin/env node
// Faceless Explainer SFX stem renderer. No dependencies, deterministic (seeded). Renders a machine cue sheet (JSON) into ONE stereo
// SFX stem, 48 kHz / 16-bit, exactly durationMs long. The voice-over is never modified: with --vo it is only READ (to duck the SFX under it
// and to measure loudness). Numeric checks only; nothing here is a judgement by ear.
//
//   node render-stem.mjs <cue-sheet.json> <out.wav> [--vo vo.wav] [--preview-mix out.wav] [--report out.md] [--seed N]
//   node render-stem.mjs --catalog [--catalogs <dir>]        print catalogs/sfx.md (generated from the recipe registry)
//   node render-stem.mjs --list                              list recipe IDs
//   node render-stem.mjs --selftest [--out-dir <dir>] [--catalogs <dir>]   render every recipe, check finiteness/determinism/trigger IDs
//
// Cue sheet JSON:
//   {"slug": "06-x", "fps": 60, "durationMs": 51400, "seed": 7,
//    "options": {"sfxUnderVoDb": 10, "maxDuckDb": 12, "warmthHz": 9500},
//    "cues": [{"t": 1234, "id": "S-017", "beat": "05", "gain": 0, "pan": 0, "panTo": null, "variant": null, "pitch": null,
//              "lead": null, "duckDb": null, "durMs": null, "note": "X-14 landing"}]}
//   t = ms of the visual event (first motion frame for sweeps/whooshes, the hit/landing for impacts). Per-recipe defaults:
//   whoosh/riser start `lead` ms before t (default 120 ms, working default 100-133 ms); a recipe's `anchor` is the ms inside the sound
//   that must coincide with t (risers: their end). Cue `lead` overrides (write the reason in the cue sheet). `frame` may replace `t`.
/* global process, console */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {SR, mulberry, db, toDb, peakOf, fadeEdges, toStereo, warm, reverb, readWav, toRate, writeWav16, integratedLufs, spectralCentroid} from './dsp.mjs';
import {RECIPES, byId, BUSES, FAMILIES, PITCH_STEPS, pitchFactor} from './recipes.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_CATALOGS = path.resolve(HERE, '../../catalogs');
const PRIORITY = {impact: 5, transition: 4, text: 3, ui: 2, micro: 1};
const PRIORITY_DUCK = {transition: -2.5, text: -1.5, ui: -1}; // dB applied to every lower-priority bus while the cue sounds
const PAN_LIMIT = 0.6; // stereo pan clamp: left -0.6, right +0.6

const hashStr = (s) => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
};
const sha = (...arrs) => {
  const h = crypto.createHash('sha256');
  for (const a of arrs) h.update(Buffer.from(a.buffer, a.byteOffset, a.byteLength));
  return h.digest('hex').slice(0, 12);
};
const rmsOf = (a) => {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += a[i] * a[i];
  return Math.sqrt(s / Math.max(1, a.length));
};

// render one recipe to stereo. pitchSt in semitones (clamped +-2 by pitchFactor)
const WARM_HZ = 9500; // shared character filter; sheet.options.warmthHz overrides (0 = off)
const renderRecipe = (rec, pitchSt, seed, opts = {}, warmHz = WARM_HZ) => {
  const c = {p: pitchFactor(pitchSt), r: mulberry(seed)};
  const raw = rec.gen(c, opts);
  const stereo = !(raw instanceof Float32Array) && raw.L !== raw.R;
  const s = toStereo(raw);
  const n = s.L.length;
  const fo = Math.min(0.006, (n / SR) * 0.15);
  const wl = warm(s.L, warmHz);
  const wr = s.L === s.R ? wl : warm(s.R, warmHz);
  const pk = Math.max(peakOf(wl), peakOf(wr)) || 1; // keep "peak-normalised, then level dB" semantics after the character filter
  const nl = wl.map((x) => x / pk);
  const nr = wl === wr ? nl : wr.map((x) => x / pk);
  return {L: fadeEdges(nl, 0.0002, fo), R: fadeEdges(nr, 0.0002, fo), stereo};
};

// ---------- ducking helpers ----------
const applyDuck = (curve, aStart, hStart, hEnd, rEnd, g) => {
  const n = curve.length;
  for (let i = Math.max(0, aStart); i < Math.min(n, rEnd); i++) {
    let v = 1;
    if (i < hStart) v = 1 + (g - 1) * ((i - aStart) / Math.max(1, hStart - aStart));
    else if (i < hEnd) v = g;
    else v = g + (1 - g) * ((i - hEnd) / Math.max(1, rEnd - hEnd));
    if (v < curve[i]) curve[i] = v;
  }
};
const rmsHops = (x, hop, win) => {
  const K = Math.ceil(x.length / hop);
  const out = new Float32Array(K);
  for (let k = 0; k < K; k++) {
    const s = Math.max(0, k * hop - (win >> 1));
    const e = Math.min(x.length, s + win);
    let sum = 0;
    for (let i = s; i < e; i++) sum += x[i] * x[i];
    out[k] = Math.sqrt(sum / Math.max(1, e - s));
  }
  return out;
};

// ---------- main render ----------
const renderStem = (sheet, {vo = null, seedOverride = null} = {}) => {
  const fps = sheet.fps ?? 60;
  const durationMs = sheet.durationMs;
  if (!(durationMs > 0)) throw new Error('cue sheet needs durationMs (the real VO length in ms)');
  const seed = seedOverride ?? sheet.seed ?? 1;
  const opts = sheet.options ?? {};
  const N = Math.round((durationMs / 1000) * SR);
  const warnings = [];
  const mk = () => ({L: new Float32Array(N), R: new Float32Array(N)});
  const bus = {impact: mk(), transition: mk(), text: mk(), ui: mk(), micro: mk()};
  const duck = {transition: new Float32Array(N).fill(1), text: new Float32Array(N).fill(1), ui: new Float32Array(N).fill(1), micro: new Float32Array(N).fill(1)};
  const send = new Float32Array(N);
  const placed = [];
  const cues = [...(sheet.cues ?? [])].map((c, i) => ({...c, _i: i, t: c.t ?? (c.frame != null ? (c.frame / fps) * 1000 : NaN)}));
  if (opts.ambience && opts.ambience !== 'none') throw new Error('ambience beds were removed from this skill (continuous air/hum read as noise); delete options.ambience from the cue sheet');
  for (const c of cues) if (Number.isNaN(c.t)) throw new Error(`cue #${c._i} (${c.id}) has neither t nor frame`);
  cues.sort((a, b) => a.t - b.t || a._i - b._i);

  const idCount = {};
  const prevPitch = {};
  for (const cue of cues) {
    const rec = byId[cue.id];
    if (!rec) throw new Error(`cue #${cue._i}: unknown SFX id "${cue.id}"`);
    const k = (idCount[cue.id] = (idCount[cue.id] ?? -1) + 1);
    const vIdx = cue.variant ?? k % PITCH_STEPS.length;
    const pitchSt = cue.pitch ?? PITCH_STEPS[vIdx % PITCH_STEPS.length];
    if (Math.abs(pitchSt) > 2) warnings.push(`cue #${cue._i} ${cue.id}: pitch ${pitchSt} st clamped to +-2`);
    if (prevPitch[cue.id] === pitchSt) warnings.push(`cue #${cue._i} ${cue.id}: same pitch as the previous ${cue.id} (set another variant)`);
    prevPitch[cue.id] = pitchSt;
    const cueSeed = (hashStr(cue.id) ^ Math.imul(seed + 1, 2654435761) ^ Math.imul(cue._i + 1, 40503)) >>> 0;
    const sig = renderRecipe(rec, pitchSt, cueSeed, {}, opts.warmthHz ?? WARM_HZ);
    const leadMs = cue.lead ?? rec.lead;
    const startMs = cue.t - rec.anchor - leadMs;
    let start = Math.round((startMs / 1000) * SR);
    const n = sig.L.length;
    let skip = 0;
    if (start < 0) {
      skip = -start;
      start = 0;
      if (skip > 0.002 * SR) warnings.push(`cue #${cue._i} ${cue.id} @${cue.t} ms starts before 0 (${Math.round((skip / SR) * 1000)} ms cut)`);
    }
    if (start + n - skip > N + 1) warnings.push(`cue #${cue._i} ${cue.id} @${cue.t} ms runs past the end (tail cut)`);
    const gLin = db(rec.level + (cue.gain ?? 0));
    const pan0 = Math.max(-PAN_LIMIT, Math.min(PAN_LIMIT, cue.pan ?? 0));
    if (Math.abs(cue.pan ?? 0) > PAN_LIMIT) warnings.push(`cue #${cue._i} ${cue.id}: pan ${cue.pan} clamped to +-${PAN_LIMIT}`);
    const pan1 = cue.panTo != null ? Math.max(-PAN_LIMIT, Math.min(PAN_LIMIT, cue.panTo)) : pan0;
    const B = bus[rec.bus];
    for (let i = skip; i < n; i++) {
      const d = start + i - skip;
      if (d >= N) break;
      const pan = pan0 + (pan1 - pan0) * (i / n);
      const ang = ((pan + 1) * Math.PI) / 4;
      let gl;
      let gr;
      if (sig.stereo) {
        gl = pan <= 0 ? 1 : Math.cos(pan * Math.PI * 0.5);
        gr = pan >= 0 ? 1 : Math.cos(-pan * Math.PI * 0.5);
      } else {
        gl = Math.cos(ang) * Math.SQRT2;
        gr = Math.sin(ang) * Math.SQRT2;
      }
      const f = gLin;
      const l = sig.L[i] * gl * f;
      const r = sig.R[i] * gr * f;
      B.L[d] += l;
      B.R[d] += r;
      if (rec.send) send[d] += (l + r) * 0.5 * rec.send * 4;
    }
    const startS = start;
    const endS = Math.min(N, start + n - skip);
    // ducking
    const hitS = Math.round(((cue.t) / 1000) * SR);
    if (rec.duck || cue.duckDb != null) {
      const g = db(cue.duckDb ?? -6);
      for (const name of Object.keys(duck)) if (name !== rec.bus) applyDuck(duck[name], hitS - Math.round(0.2 * SR), hitS, hitS + Math.round(0.1 * SR), hitS + Math.round(0.45 * SR), g);
    } else if (PRIORITY_DUCK[rec.bus]) {
      const g = db(PRIORITY_DUCK[rec.bus]);
      const w = Math.max(1, Math.round((endS - startS) * 0.8));
      for (const name of Object.keys(duck)) if (PRIORITY[name] < PRIORITY[rec.bus]) applyDuck(duck[name], startS - Math.round(0.02 * SR), startS, startS + w, startS + w + Math.round(0.15 * SR), g);
    }
    placed.push({i: cue._i, id: cue.id, name: rec.name, bus: rec.bus, beat: cue.beat ?? null, tMs: Math.round(cue.t), startMs: Math.round((start / SR) * 1000), endMs: Math.round((endS / SR) * 1000), pitchSt, leadMs, gainDb: +(rec.level + (cue.gain ?? 0)).toFixed(1), note: cue.note ?? ''});
  }

  // sum buses with ducking + reverb return
  const sumL = new Float32Array(N);
  const sumR = new Float32Array(N);
  for (const name of Object.keys(bus)) {
    const dk = duck[name];
    for (let i = 0; i < N; i++) {
      const g = dk ? dk[i] : 1;
      sumL[i] += bus[name].L[i] * g;
      sumR[i] += bus[name].R[i] * g;
    }
  }
  const rv = reverb(send, {size: 0.65, damp: 0.4, tail: 1.4});
  for (let i = 0; i < N; i++) {
    sumL[i] += rv.L[i];
    sumR[i] += rv.R[i];
  }

  // optional VO-aware sidechain (VO is only read)
  const report = {voLufs: null, mixLufs: null, collisions: [], voAttenuation: null};
  let voMono = null;
  if (vo) {
    const w = readWav(vo);
    const chans = w.channels.map((ch) => toRate(ch, w.sr));
    voMono = new Float32Array(Math.min(N, chans[0].length));
    for (let i = 0; i < voMono.length; i++) voMono[i] = chans.reduce((s, ch) => s + (ch[i] ?? 0), 0) / chans.length;
    if (Math.abs(voMono.length - N) / SR > 0.25) warnings.push(`VO length ${(voMono.length / SR).toFixed(3)} s differs from durationMs ${(N / SR).toFixed(3)} s by more than 0.25 s`);
    const hop = Math.round(0.01 * SR);
    const win = Math.round(0.04 * SR);
    const mono = new Float32Array(N);
    for (let i = 0; i < N; i++) mono[i] = (sumL[i] + sumR[i]) * 0.5;
    const voR = rmsHops(voMono, hop, win);
    const sR = rmsHops(mono, hop, win);
    const K = Math.max(voR.length, sR.length);
    const voDb = Array.from({length: K}, (_, k) => toDb(voR[k] ?? 0));
    const sorted = voDb.filter((d) => d > -80).sort((a, b) => a - b);
    const ref = sorted.length ? sorted[Math.floor(sorted.length * 0.9)] : -30;
    const speechThr = ref - 25;
    const under = opts.sfxUnderVoDb ?? 10;
    const maxAtt = opts.maxDuckDb ?? 12;
    const g = new Float32Array(K).fill(1);
    const needDb = new Float32Array(K);
    for (let k = 0; k < K; k++) {
      if (voDb[k] > speechThr) {
        const need = toDb(sR[k] ?? 0) - (voDb[k] - under);
        if (need > 0) {
          needDb[k] = need;
          g[k] = db(-Math.min(maxAtt, need));
        }
      }
    }
    for (let k = 0; k < K - 1; k++) g[k] = Math.min(g[k], g[k + 1]); // one-hop lookahead
    const rel = 1 - Math.exp(-hop / (0.15 * SR));
    let sm = 1;
    for (let k = 0; k < K; k++) {
      sm = g[k] < sm ? g[k] : sm + (g[k] - sm) * rel;
      g[k] = sm;
    }
    for (let i = 0; i < N; i++) {
      const x = i / hop;
      const k = Math.floor(x);
      const f = x - k;
      const gi = (g[k] ?? 1) * (1 - f) + (g[k + 1] ?? g[k] ?? 1) * f;
      sumL[i] *= gi;
      sumR[i] *= gi;
    }
    let attSum = 0;
    let attN = 0;
    for (let k = 0; k < K; k++) if (voDb[k] > speechThr) {
      attSum += -toDb(g[k]);
      attN++;
    }
    report.voAttenuation = {speechHops: attN, meanDb: attN ? +(attSum / attN).toFixed(2) : 0, speechThresholdDb: +speechThr.toFixed(1), underVoDb: under};
    for (const p of placed) {
      const k0 = Math.floor(((p.startMs / 1000) * SR) / hop);
      const k1 = Math.min(K - 1, Math.floor(((p.endMs / 1000) * SR) / hop));
      let a = 0;
      let c = 0;
      let resid = 0;
      for (let k = k0; k <= k1; k++) if (voDb[k] > speechThr) {
        a += -toDb(g[k]);
        c++;
        resid = Math.max(resid, needDb[k] + toDb(g[k]));
      }
      if (c && (a / c > 6 || resid > 3)) report.collisions.push({cue: p.i, id: p.id, name: p.name, tMs: p.tMs, meanAttenuationDb: +(a / c).toFixed(1), residualOverDb: +resid.toFixed(1)});
    }
  }

  // master: cap peak at -3 dBFS, never boost
  const peak = Math.max(peakOf(sumL), peakOf(sumR));
  const limit = db(-3);
  let master = 1;
  if (peak > limit) master = limit / peak;
  for (let i = 0; i < N; i++) {
    sumL[i] *= master;
    sumR[i] *= master;
  }
  const finalPeak = Math.max(peakOf(sumL), peakOf(sumR));
  const stemLufs = integratedLufs([sumL, sumR]).lufs;
  if (voMono) {
    const voPad = new Float32Array(N);
    voPad.set(voMono.subarray(0, N));
    report.voLufs = integratedLufs([voPad, voPad]).lufs;
    const mL = new Float32Array(N);
    const mR = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      mL[i] = voPad[i] + sumL[i];
      mR[i] = voPad[i] + sumR[i];
    }
    report.mixLufs = integratedLufs([mL, mR]).lufs;
    report.mixPeakDb = +toDb(Math.max(peakOf(mL), peakOf(mR))).toFixed(2);
    report.previewMix = {L: mL, R: mR};
  }

  // density statistics
  const events = placed;
  const ev = [];
  for (const p of events) {
    ev.push([p.startMs, 1]);
    ev.push([p.endMs, -1]);
  }
  ev.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  let cur = 0;
  let maxOverlap = 0;
  for (const [, d] of ev) {
    cur += d;
    maxOverlap = Math.max(maxOverlap, cur);
  }
  const gaps = [];
  let lastEnd = 0;
  for (const p of [...events].sort((a, b) => a.startMs - b.startMs)) {
    if (p.startMs - lastEnd > 2000) gaps.push([lastEnd, p.startMs]);
    lastEnd = Math.max(lastEnd, p.endMs);
  }
  if (durationMs - lastEnd > 2000) gaps.push([lastEnd, durationMs]);
  const perBeat = {};
  for (const p of events) if (p.beat) perBeat[p.beat] = (perBeat[p.beat] ?? 0) + 1;
  const byBus = {};
  for (const p of events) byBus[p.bus] = (byBus[p.bus] ?? 0) + 1;

  return {L: sumL, R: sumR, N, fps, seed, placed, warnings, report, stats: {cues: events.length, cuesPerSec: +(events.length / (durationMs / 1000)).toFixed(2), maxOverlap, silentGapsOver2s: gaps, perBeat, byBus, peakDb: +toDb(finalPeak).toFixed(2), masterScaleDb: +toDb(master).toFixed(2), stemLufs: Number.isFinite(stemLufs) ? +stemLufs.toFixed(1) : null}};
};

// ---------- reporting ----------
const fmtLufs = (v) => (v == null || !Number.isFinite(v) ? 'n/a' : `${v.toFixed(1)} LUFS`);
const reportMd = (sheet, r, outName) => {
  const s = r.stats;
  const lines = [];
  lines.push(`# SFX stem report - ${sheet.slug ?? 'untitled'}`);
  lines.push('');
  lines.push(`Output: \`${outName}\` | stereo 48 kHz 16-bit | ${(r.N / SR).toFixed(3)} s (${r.N} samples) | seed ${r.seed}`);
  lines.push('Numeric checks only. Nothing here was judged by ear; listen to the stem before approving.');
  lines.push('');
  lines.push('## Levels');
  lines.push(`- Stem peak: ${s.peakDb} dBFS (limit -3.0 dBFS; master scale ${s.masterScaleDb} dB) | stem loudness: ${fmtLufs(s.stemLufs)}`);
  if (r.report.voLufs != null) {
    lines.push(`- VO: ${fmtLufs(r.report.voLufs)} | VO + stem preview mix: ${fmtLufs(r.report.mixLufs)} (peak ${r.report.mixPeakDb} dBFS)`);
    lines.push(`- To reach -14 LUFS apply ${(-14 - r.report.mixLufs).toFixed(1)} dB to the WHOLE mix at export (VO itself is never processed by this tool).`);
    const a = r.report.voAttenuation;
    lines.push(`- Sidechain vs VO: SFX held at most ${a.underVoDb} dB (target 8-12) under the VO while it speaks; mean attenuation ${a.meanDb} dB over ${a.speechHops} speech frames (speech threshold ${a.speechThresholdDb} dBFS).`);
  } else lines.push('- No VO supplied: no sidechain, no loudness vs VO. Run again with `--vo` for the real check.');
  lines.push('');
  lines.push('## Density');
  lines.push(`- ${s.cues} cues, ${s.cuesPerSec}/s, max ${s.maxOverlap} overlapping | by bus: ${Object.entries(s.byBus).map(([k, v]) => `${k} ${v}`).join(', ')}`);
  if (Object.keys(s.perBeat).length) lines.push(`- Per beat: ${Object.entries(s.perBeat).map(([k, v]) => `${k}:${v}`).join(' ')}`);
  lines.push(`- SFX-free gaps over 2 s: ${s.silentGapsOver2s.length ? s.silentGapsOver2s.map(([a, b]) => `${a}-${b} ms`).join(', ') : 'none'} (silence is allowed; check it is intentional)`);
  if (r.report.collisions.length) {
    lines.push('');
    const worst = [...r.report.collisions].sort((a, b) => b.residualOverDb - a.residualOverDb);
    lines.push(`## Cues that collide with speech (move into a pause or lower gain): ${worst.length} total, worst 12 shown`);
    for (const c of worst.slice(0, 12)) lines.push(`- #${c.cue} ${c.id} ${c.name} @${c.tMs} ms: mean attenuation ${c.meanAttenuationDb} dB, still ${c.residualOverDb} dB over the target`);
  }
  if (r.warnings.length) {
    lines.push('');
    lines.push('## Warnings');
    for (const w of r.warnings) lines.push(`- ${w}`);
  }
  lines.push('');
  lines.push('## Placement (cue #, id, name, t, start..end ms, lead, pitch st, gain dB)');
  for (const p of r.placed.sort((a, b) => a.startMs - b.startMs)) lines.push(`- #${p.i} ${p.id} ${p.name} | t ${p.tMs} | ${p.startMs}..${p.endMs} | lead ${p.leadMs} | ${p.pitchSt >= 0 ? '+' : ''}${p.pitchSt} | ${p.gainDb}${p.note ? ` | ${p.note}` : ''}`);
  return lines.join('\n') + '\n';
};

// ---------- catalog / selftest ----------
const readCatalogNames = (dir) => {
  const names = {};
  if (!fs.existsSync(dir)) return names;
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith('.md')) continue;
    for (const line of fs.readFileSync(path.join(dir, f), 'utf8').split(/\r?\n/)) {
      const m = line.match(/^### ([A-Z]-\d+) (.+)$/);
      if (m) names[m[1]] = m[2].trim();
    }
  }
  return names;
};
const probe = (rec) => {
  const s = renderRecipe(rec, 0, 1);
  const mono = new Float32Array(s.L.length);
  for (let i = 0; i < mono.length; i++) mono[i] = (s.L[i] + s.R[i]) * 0.5;
  return {s, durMs: Math.round((s.L.length / SR) * 1000), peak: Math.max(peakOf(s.L), peakOf(s.R)), rmsDb: toDb(rmsOf(mono)), centroid: Math.round(spectralCentroid(mono, 0, 4096))};
};
const catalogMd = (dir) => {
  const names = readCatalogNames(dir);
  const nm = (id) => (names[id] ? `${id} ${names[id]}` : id);
  const out = [];
  out.push('# SFX catalog (skill-added, v1.4 - generated)');
  out.push('');
  out.push(`Generated from \`scripts/sfx/recipes.mjs\` (${RECIPES.length} recipes). Do not hand-edit: change the registry and regenerate with \`node <skill-dir>/scripts/sfx/render-stem.mjs --catalog > <skill-dir>/catalogs/sfx.md\`. IDs are stable.`);
  out.push('Use at the storyboard/cue-sheet stage: read the selection index, look up each beat\'s chosen catalog entries in the trigger map, then Grep the entries you use (`Grep pattern="^### S-017 " -A 6`). Cue sheets reference these IDs (`plan/cue-sheet.json`, see `references/audio-sfx.md`).');
  out.push('Each sound is synthesised in code (no samples, no downloads). Variants: the renderer cycles 6 pitch steps within +-2 semitones per repeated ID and re-seeds the noise, so repeated cues never sound identical. `lead`/`anchor` are explained in `references/audio-sfx.md`.');
  out.push('');
  out.push('## Selection index (ID name - pakai untuk)');
  for (const fam of FAMILIES) {
    out.push(`### ${fam}`.replace('### ', '#### '));
    for (const r of RECIPES.filter((x) => x.family === fam)) out.push(`${r.id} ${r.name} - ${r.use}`);
  }
  out.push('');
  out.push('## Trigger map (catalog entry -> SFX candidates)');
  const map = {};
  for (const r of RECIPES) for (const t of r.triggers) (map[t] ??= []).push(`${r.id} ${r.name}`);
  for (const id of Object.keys(map).sort()) out.push(`${nm(id)} -> ${map[id].join('; ')}`);
  out.push('');
  out.push('## Entries');
  for (const r of RECIPES) {
    const p = probe(r);
    out.push(`### ${r.id} ${r.name}`);
    out.push(`Keluarga: ${r.family} | Bus: ${r.bus} | Layer: ${r.layers.join('+')} | Level: ${r.level} dB | Lead: ${r.lead} ms | Anchor: ${r.anchor} ms | Durasi: ${(p.durMs / 1000).toFixed(2)} s | Send reverb: ${r.send}${r.duck ? ' | Duck: ya (-6 dB bus lain)' : ''}`);
    out.push(`Pakai untuk: ${r.use}`);
    out.push(`Pemicu: ${r.triggers.length ? r.triggers.map(nm).join('; ') : '-'}`);
    out.push(`Resep: ${r.gen.recipe ?? 'komposisi beberapa voice (lihat recipes.mjs)'}`);
    out.push('');
  }
  return out.join('\n') + '\n';
};
const selftest = ({outDir, catalogs}) => {
  const fails = [];
  const rows = [];
  const names = readCatalogNames(catalogs);
  const checkTriggers = Object.keys(names).length > 0;
  for (const r of RECIPES) {
    const p = probe(r);
    const all = [p.s.L, p.s.R];
    if (!all.every((a) => a.every((x) => Number.isFinite(x)))) fails.push(`${r.id} ${r.name}: non-finite samples`);
    if (p.peak < 0.05 || p.peak > 1.001) fails.push(`${r.id} ${r.name}: peak ${p.peak.toFixed(3)} out of range`);
    if (p.durMs < 10 || p.durMs > 2500) fails.push(`${r.id} ${r.name}: duration ${p.durMs} ms out of range`);
    if (Math.abs(p.s.L[p.s.L.length - 1]) > 1e-4) fails.push(`${r.id} ${r.name}: does not end at zero`);
    const again = probe(r);
    if (sha(p.s.L, p.s.R) !== sha(again.s.L, again.s.R)) fails.push(`${r.id} ${r.name}: not deterministic`);
    for (const st of PITCH_STEPS) {
      const v = renderRecipe(r, st, 7);
      if (!v.L.every((x) => Number.isFinite(x))) fails.push(`${r.id} ${r.name}: non-finite at pitch ${st}`);
    }
    if (checkTriggers) for (const t of r.triggers) if (!names[t]) fails.push(`${r.id} ${r.name}: trigger ${t} not found in catalogs`);
    if (!FAMILIES.includes(r.family)) fails.push(`${r.id}: unknown family ${r.family}`);
    if (!(r.bus in BUSES)) fails.push(`${r.id}: unknown bus ${r.bus}`);
    rows.push(`${r.id} | ${r.name} | ${r.bus} | ${p.durMs} ms | peak ${toDb(p.peak).toFixed(1)} dBFS | rms ${p.rmsDb.toFixed(1)} dB | centroid ${p.centroid} Hz`);
    if (outDir) {
      fs.mkdirSync(outDir, {recursive: true});
      writeWav16(path.join(outDir, `${r.id}.wav`), p.s.L, p.s.R);
    }
  }
  const ids = new Set(RECIPES.map((r) => r.id));
  if (ids.size !== RECIPES.length) fails.push('duplicate IDs');
  console.log(rows.join('\n'));
  console.log(`\n${RECIPES.length} recipes | families: ${FAMILIES.length} | triggers ${checkTriggers ? 'validated against catalogs' : 'NOT validated (catalogs dir missing)'}`);
  if (fails.length) {
    console.log(`FAIL (${fails.length}):\n${fails.join('\n')}`);
    process.exitCode = 1;
  } else console.log('selftest OK: finite, peak range, duration range, ends at zero, deterministic, pitch steps finite, families/buses valid');
};

// ---------- CLI ----------
const args = process.argv.slice(2);
const flag = (name) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : null;
};
const has = (name) => args.includes(name);
const valueFlags = new Set(['--vo', '--preview-mix', '--report', '--seed', '--catalogs', '--out-dir']);
const positional = args.filter((a, i) => !a.startsWith('--') && !valueFlags.has(args[i - 1]));
try {
  if (has('--list')) {
    for (const r of RECIPES) console.log(`${r.id} ${r.name} (${r.family}/${r.bus})`);
  } else if (has('--catalog')) {
    process.stdout.write(catalogMd(flag('--catalogs') ?? DEFAULT_CATALOGS));
  } else if (has('--selftest')) {
    selftest({outDir: flag('--out-dir'), catalogs: flag('--catalogs') ?? DEFAULT_CATALOGS});
  } else {
    const [cueFile, outFile] = positional;
    if (!cueFile || !outFile) {
      console.error('Usage: node render-stem.mjs <cue-sheet.json> <out.wav> [--vo vo.wav] [--preview-mix out.wav] [--report out.md] [--seed N]');
      process.exit(1);
    }
    const sheet = JSON.parse(fs.readFileSync(cueFile, 'utf8'));
    const r = renderStem(sheet, {vo: flag('--vo'), seedOverride: flag('--seed') != null ? Number(flag('--seed')) : null});
    fs.mkdirSync(path.dirname(path.resolve(outFile)), {recursive: true});
    writeWav16(outFile, r.L, r.R);
    const md = reportMd(sheet, r, path.basename(outFile));
    if (flag('--report')) {
      fs.mkdirSync(path.dirname(path.resolve(flag('--report'))), {recursive: true});
      fs.writeFileSync(flag('--report'), md);
    }
    if (flag('--preview-mix')) {
      if (!r.report.previewMix) throw new Error('--preview-mix needs --vo');
      let pk = Math.max(peakOf(r.report.previewMix.L), peakOf(r.report.previewMix.R));
      const scale = pk > 0.98 ? 0.98 / pk : 1;
      const L = r.report.previewMix.L.map((x) => x * scale);
      const R = r.report.previewMix.R.map((x) => x * scale);
      writeWav16(flag('--preview-mix'), L, R);
      pk = 0;
    }
    console.log(md);
    console.log(`stem sha256(12) ${sha(r.L, r.R)}`);
  }
} catch (e) {
  console.error(`error: ${e.message}`);
  process.exit(1);
}
