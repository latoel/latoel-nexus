#!/usr/bin/env node
// Compacts a word-level timestamp JSON ({segments: [{start, end, text, words: [{word, start, end, score}]}]})
// into a small script.md so the raw JSON never has to be read into context. No dependencies.
// Kept per word: onset, end, confidence score. Kept per segment: start, end, pause since the previous segment, text.
// Dropped: JSON nesting, top-level word_segments (duplicate), language, per-segment avg_logprob (not timing).
// Usage: node compact-timestamps.mjs <input.json> <output.md> [--min-score 0.5]
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const flag = args.indexOf('--min-score');
const minScore = flag >= 0 ? Number(args[flag + 1]) : 0.5;
const [input, output] = args.filter((a, i) => !a.startsWith('--') && (flag < 0 || i !== flag + 1));
if (!input || !output || Number.isNaN(minScore)) {
  console.error('Usage: node compact-timestamps.mjs <input.json> <output.md> [--min-score 0.5]');
  process.exit(1);
}

const data = JSON.parse(fs.readFileSync(input, 'utf8'));
const segments = Array.isArray(data.segments) ? data.segments : [];
if (segments.length === 0) {
  console.error('No "segments" array found; refusing to guess a format.');
  process.exit(1);
}

const t = (s) => s.toFixed(3);
const mmss = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${(s % 60).toFixed(3).padStart(6, '0')}`;
const id = (i) => `S${String(i + 1).padStart(2, '0')}`;
const wordText = (w) => String(w.word).trim();
const wordRef = (w) => `${wordText(w)}@${t(w.start)}-${t(w.end)}(${w.score})`;

const words = segments.flatMap((s) => s.words ?? []);
const low = segments.flatMap((s, i) => (s.words ?? []).filter((w) => typeof w.score === 'number' && w.score < minScore).map((w) => `${id(i)} ${wordRef(w)}`));
const firstStart = segments[0].start;
const lastEnd = segments[segments.length - 1].end;

const warnings = [];
segments.forEach((s, i) => {
  if (i > 0 && s.start < segments[i - 1].end) warnings.push(`${id(i)} starts before ${id(i - 1)} ends`);
  (s.words ?? []).forEach((w, k, arr) => {
    if (w.end < w.start) warnings.push(`${id(i)} word "${wordText(w)}" ends before it starts`);
    if (k > 0 && w.start < arr[k - 1].end) warnings.push(`${id(i)} word "${wordText(w)}" overlaps the previous word`);
  });
});

const lines = [];
lines.push('# script - timing: measured (word-level JSON)');
lines.push(`source: ${path.basename(input)} | segments: ${segments.length} | words: ${words.length} | first word starts: ${t(firstStart)} s | last word ends: ${t(lastEnd)} s`);
lines.push('note: the last word end is not the file length; use the real VO duration when the audio is provided. Times are in seconds. Word format: word@start-end(score).');
if (warnings.length) lines.push(`warnings: ${warnings.join('; ')}`);
lines.push('');
lines.push('## segments [start-end] | pause since previous segment | text');
segments.forEach((s, i) => {
  const gap = i === 0 ? `lead-in ${t(s.start)}` : `pause ${t(s.start - segments[i - 1].end)}`;
  lines.push(`${id(i)} [${mmss(s.start)}-${mmss(s.end)}] ${t(s.start)}-${t(s.end)} | ${gap} | ${String(s.text).trim()}`);
});
lines.push('');
lines.push('## words per segment');
segments.forEach((s, i) => lines.push(`${id(i)}: ${(s.words ?? []).map(wordRef).join(' ')}`));
lines.push('');
lines.push(`## low-confidence words (score < ${minScore}) - verify`);
lines.push(low.length ? low.join(' | ') : 'none');
fs.mkdirSync(path.dirname(path.resolve(output)), {recursive: true});
fs.writeFileSync(output, lines.join('\n') + '\n');
console.log(`wrote ${output} (${segments.length} segments, ${words.length} words, ${low.length} low-confidence${warnings.length ? `, ${warnings.length} warnings` : ''})`);
