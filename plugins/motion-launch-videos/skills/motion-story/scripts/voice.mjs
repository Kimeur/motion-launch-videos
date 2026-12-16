#!/usr/bin/env node
// The voice-over of a story film, from the lines in its FILM block.
//
//   node voice.mjs videos/<film>                 speak every line, time every word, set DUR
//   node voice.mjs videos/<film> --check         print the script and its word count, speak nothing
//
// For each scene's `say` lines it:
//   1. speaks the line with Kokoro on this machine (`npx hyperframes tts`, the text passed in a .txt file, never on a
//      command line; set HYPERFRAMES_PYTHON to a Python that has kokoro-onnx and soundfile), one WAV per line in
//      assets/voice/ (kept, and reused while the text, voice and speed stay the same);
//   2. times every word of the line with a local transcription (`npx hyperframes transcribe`, whisper small.en)
//      and aligns it to the written words: a word the transcriber heard keeps its time, the others share the
//      time between their neighbours by length;
//   3. lays the lines end to end (voice.lead, voice.gap between lines, voice.sceneGap between scenes,
//      voice.tail after the last), mixes assets/voice.wav, writes assets/timing.json and sets DUR in
//      src/film.html.
// A scene starts 0.2 s before its first line (the picture leads the voice) and ends where the next starts.
// Nothing leaves the machine; the first run downloads the two local models.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const dir = args.find((a) => !a.startsWith('--'));
if (!dir) { console.error('usage: node voice.mjs videos/<film> [--check]'); process.exit(2); }
const CHECK = args.includes('--check');
const src = path.join(dir, 'src', 'film.html');
const html = fs.readFileSync(src, 'utf8');

// the FILM block, evaluated on its own (it is plain data plus beat() and bar()): the film's own source, which
// runs as script in the page anyway; never point this at a film you would not open in a browser
const a = html.indexOf('const BPM'), b = html.indexOf('/* ===== CORE BEGIN');
if (a < 0 || b < 0) throw new Error(`${src}: FILM block markers not found`);
const FILM = new Function(`${html.slice(a, b)}\nreturn FILM;`)();
const V = { name: 'am_michael', speed: 1, gap: 0.3, sceneGap: 0.5, lead: 0.4, tail: 3.5, lang: 'en', ...(FILM.voice || {}) };
// voice.engine 'chatterbox': Chatterbox (github.com/resemble-ai/chatterbox) in a local Python
// (CHATTERBOX_PYTHON, default ~/.venvs/chatterbox/bin/python; weights in HF_HOME, default ~/.venvs/chatterbox/hf).
// voice: { engine: 'chatterbox', model: 'turbo' (English) or 'mtl' (23 languages), ref: '<reference clip, > 5 s for
// turbo; only voices you have the right to clone>', lang, takes: 3, cfg, exag, temp }. A say line given as an object
// may set a `tone` (a name from TONES below) and/or its own cfg / exag / temp, which win over the tone.
// Chatterbox reads no emotion words ("[excited]" is spoken or ignored): tone is exaggeration (expressiveness), cfg
// (lower = freer pace) and temperature, plus the punctuation of `speak` ("…" for a breath, "!" for a punch, "?" lifts).
// Only model 'mtl' honours exag/cfg (English too, with lang 'en'); 'turbo' keeps temp only and warns.
// Strong tones mangle short or rare words ("Adjugé", "surenchérir"): give those lines `tone: 'lively'` at most, or
// `takes: 6`. A take whose numbers differ from the written line ("1 %" for "10 %") is marked down. Each line is spoken `takes`
// times and the take whose transcript matches the line best is kept, cut on its words and brought to -18 LUFS.
const CB = V.engine === 'chatterbox';
// Named tones (validated on the French 'Et si demain' tribunal episode, Dec 2026, model mtl):
const TONES = {
  calm:   { exag: 0.4, cfg: 0.5, temp: 0.7 },   // explaining, the ending, a sincere line
  steady: { exag: 0.6, cfg: 0.45, temp: 0.75 }, // storyteller, neutral facts with some life
  lively: { exag: 0.8, cfg: 0.3, temp: 0.8 },   // the hook, rising tension, a question to the viewer
  punch:  { exag: 1.0, cfg: 0.25, temp: 0.8 },  // a reveal, "Impossible!", a figure that lands
  big:    { exag: 1.2, cfg: 0.2, temp: 0.85 },  // one or two lines per film, long words only: it breaks short ones
};
// voice.engine 'qwen': Qwen3-TTS VoiceDesign (github.com/QwenLM/Qwen3-TTS) in a local Python (QWEN_PYTHON, default
// ~/.venvs/qwen-tts/venv/bin/python; weights in QWEN_HF_HOME, default ~/.venvs/qwen-tts/hf). It reads emotion in plain
// words. voice: { engine: 'qwen', design: '<the voice in words, in the film's language: sex, age, accent, timbre>',
// lang (zh en ja ko de fr ru pt es it), takes: 1 }. The same `design` goes on every line so the voice stays one voice;
// a line's `tone` (same names as above) adds the emotion sentence from QTONES, and a line's own `instruct` replaces it
// ("Ton faussement naïf, question montante."). A line's own `design` gives that line another speaker. No reference
// clip, no cfg / exag / temp. About 6 s of compute per second of audio on Apple Silicon, so one take by default: a
// line whose best take matches under 0.9 is still flagged, raise `takes` on it.
const QW = V.engine === 'qwen', LOCAL = CB || QW;
const QTONES = {
  fr: { calm: 'Ton calme et sincère, débit posé.', steady: 'Ton de conteur, net et sûr de lui.',
    lively: 'Ton vif et complice, qui accroche.', punch: 'Ton percutant et fort, comme une révélation.',
    big: 'Ton très expressif, théâtral, plein d\'énergie.' },
  en: { calm: 'Calm, sincere tone, unhurried pace.', steady: 'Storyteller tone, clear and assured.',
    lively: 'Lively, engaging tone that hooks the listener.', punch: 'Punchy, strong delivery, like a reveal.',
    big: 'Very expressive, theatrical, full of energy.' },
};
const QLANGS = ['zh', 'en', 'ja', 'ko', 'de', 'fr', 'ru', 'pt', 'es', 'it'];
if (QW && !QLANGS.includes(V.lang)) throw new Error(`voice.engine 'qwen' does not speak voice.lang '${V.lang}' (one of ${QLANGS.join(' ')})`);
if (QW && !V.design) throw new Error("voice.engine 'qwen' needs voice.design: the voice in words (sex, age, accent, timbre)");
const ASR = V.lang === 'en' ? 'small.en' : 'small';
const MARKS = Object.keys((FILM.captions || {}).marks || { '*': 1, '+': 1, '!': 1 });

// "You pull in at !11:52!." -> words with the mark each one is drawn in
function parseLine(text) {
  const words = [];
  let mark = null;
  for (const raw of text.split(/\s+/).filter(Boolean)) {
    let w = raw, m = mark;
    const open = MARKS.find((k) => w.startsWith(k));
    if (!mark && open) { mark = open; m = open; w = w.slice(1); }
    const closeAt = mark ? w.indexOf(mark) : -1;
    if (mark && closeAt >= 0) { w = w.slice(0, closeAt) + w.slice(closeAt + 1); m = mark; mark = null; }
    words.push({ text: w, mark: m });
  }
  if (mark) throw new Error(`unclosed ${mark} in: ${text}`);
  return words;
}
const plain = (text) => parseLine(text).map((w) => w.text).join(' ');

function toneOf(l, sid) {
  if (l.tone && !TONES[l.tone]) throw new Error(`unknown tone "${l.tone}" in ${sid} (one of ${Object.keys(TONES).join(', ')})`);
  const t = { ...(TONES[l.tone] || {}) };
  for (const k of ['cfg', 'exag', 'temp']) if (l[k] != null) t[k] = l[k];
  if (QW) t.instruct = [l.design || V.design, l.instruct || (QTONES[V.lang] || QTONES.en)[l.tone] || ''].filter(Boolean).join(' ');
  return t;
}
const lines = [];
FILM.scenes.forEach((s, si) => (s.say || []).forEach((l, li) => {
  const text = typeof l === 'string' ? l : l.text;
  lines.push({ scene: s.id, si, li, text, words: parseLine(text), speak: typeof l === 'string' ? plain(l) : (l.speak || plain(l.text)),
    tone: typeof l === 'string' ? toneOf({}, s.id) : toneOf(l, s.id), takes: typeof l === 'string' ? undefined : l.takes });
}));
const nWords = lines.reduce((n, l) => n + l.words.length, 0);
if (CHECK) {
  for (const l of lines) console.log(`${l.scene.padEnd(8)} ${l.text}${l.speak !== plain(l.text) ? `   (spoken: ${l.speak})` : ''}`);
  console.log(`${lines.length} lines, ${nWords} words, about ${Math.round(nWords / 2.6)} s at Kokoro's pace`);
  process.exit(0);
}

const out = path.join(dir, 'assets', 'voice');
fs.mkdirSync(out, { recursive: true });
// npx without a shell everywhere: on Windows npx is a .cmd file, so run npm's own npx-cli.js with this node
const npxCli = path.join(path.dirname(process.execPath), 'node_modules', 'npm', 'bin', 'npx-cli.js');
const npx = (argv) => (process.platform === 'win32' ? [process.execPath, [npxCli, ...argv]] : ['npx', argv]);
const exec = (cmd, argv) => execFileSync(cmd, argv, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], maxBuffer: 64 << 20 });
const run = (cmd, argv) => exec(cmd, argv);
const runNpx = (argv) => exec(...npx(argv));
const probe = (f) => Number(run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).trim());
const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^\p{L}\p{N}]/gu, '');
const transcribe = (wav) => {
  // the words land in the transcript file the last JSON line names (the streamed 'words' rows can be empty)
  const log = runNpx(['hyperframes', 'transcribe', wav, '--model', ASR, '--json']).trim().split('\n');
  const done = JSON.parse(log[log.length - 1]);
  if (!done.ok) throw new Error(`transcribe failed: ${JSON.stringify(done.error)}`);
  const heard = JSON.parse(fs.readFileSync(done.transcriptPath, 'utf8')).map(({ text, start, end }) => ({ text, start, end }));
  fs.rmSync(done.transcriptPath);
  return heard;
};
const match = (want, heard) => {               // Dice on the longest common run of words, 0 to 1
  const a = want.split(/\s+/).map(norm).filter(Boolean), b = heard.map((h) => norm(h.text)).filter(Boolean);
  const L = Array.from({ length: a.length + 1 }, () => new Int16Array(b.length + 1));
  for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--) L[i][j] = a[i] === b[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  return (2 * L[0][0]) / Math.max(1, a.length + b.length);
};
// the figures of a line, in order, space-separated ("3 000" and "3000" alike; words like "dix" are not counted)
const numsOf = (t) => (t.replace(/(\d)[\s\u00a0\u202f](?=\d{3}\b)/g, '$1').match(/\d+(?:[.,]\d+)?/g) || []).join(' ');
// a figure heard that the line never has (a figure the transcriber writes as a word is not missing, it is just unseen)
const wrongFigure = (want, heard) => { const w = numsOf(want).split(' '); return numsOf(heard).split(' ').filter(Boolean).some((n) => !w.includes(n)); };
const HOME = process.env.HOME || process.env.USERPROFILE || '';
const home = (f) => (f && f.startsWith('~/') ? path.join(HOME, f.slice(2)) : f);

for (const l of lines) {
  const T = { cfg: l.tone.cfg ?? V.cfg, exag: l.tone.exag ?? V.exag, temp: l.tone.temp ?? V.temp };
  l.T = T;
  const id = QW ? [l.speak, 'qwen', V.lang, l.tone.instruct] : CB ? [l.speak, 'chatterbox', V.model, V.ref, V.lang, T.cfg, T.exag, T.temp] : [l.speak, V.name, V.speed];
  l.base = path.join(out, crypto.createHash('sha1').update(JSON.stringify(id)).digest('hex').slice(0, 12));   // named by content
  l.wav = `${l.base}.wav`;
}
const todo = LOCAL ? lines.filter((l) => !fs.existsSync(l.wav)) : [];
if (todo.length) {
  const takes = V.takes || (QW ? 1 : 3), ref = QW ? null : home(V.ref) || null;
  if (ref && !fs.existsSync(ref)) throw new Error(`voice.ref not found: ${ref}`);
  const tmp = fs.mkdtempSync(path.join(out, QW ? 'qw-' : 'cb-'));
  const nTakes = (l) => l.takes || takes;
  if (CB && V.model === 'turbo' && todo.some((l) => l.tone.exag != null || l.tone.cfg != null)) console.log("WARN tone: model 'turbo' ignores exag/cfg; use model 'mtl' (lang 'en' works) for tones");
  const jobs = todo.flatMap((l) => Array.from({ length: nTakes(l) }, (_, k) => ({ text: l.speak, out: path.join(tmp, `${path.basename(l.base)}-${k + 1}.wav`), seed: k + 1,
    ...(QW ? { lang: V.lang, instruct: l.tone.instruct } : null), ...(QW ? null : {
    model: V.model || 'mtl', lang: V.lang, ref, cfg: l.T.cfg ?? 0.3, exag: l.T.exag ?? 0.5, temp: l.T.temp ?? (V.model === 'turbo' ? 0.8 : 0.7) }) })));
  fs.writeFileSync(path.join(tmp, 'jobs.jsonl'), jobs.map((j) => JSON.stringify(j)).join('\n') + '\n');   // lines go in by file
  const here = path.dirname(fileURLToPath(import.meta.url)), jobsFile = path.join(tmp, 'jobs.jsonl');
  if (QW) {
    console.log(`qwen voice-design: ${todo.length} lines, ${jobs.length} takes`);
    // no offline mode: the qwen-tts load asks the Hugging Face API even when the weights are on disk
    const env = { ...process.env, HF_HOME: home(process.env.QWEN_HF_HOME) || path.join(HOME, '.venvs/qwen-tts/hf'), PYTORCH_ENABLE_MPS_FALLBACK: '1' };
    delete env.HF_HUB_OFFLINE;
    // stderr is kept quiet on success (the package prints SoX and flash-attn notices) and shown when the run fails
    try {
      execFileSync(home(process.env.QWEN_PYTHON) || path.join(HOME, '.venvs/qwen-tts/venv/bin/python'), ['-I', path.join(here, 'qwen_tts.py'), jobsFile], { stdio: ['ignore', 'inherit', 'pipe'], env, encoding: 'utf8', maxBuffer: 64 << 20 });
    } catch (e) {
      fs.rmSync(tmp, { recursive: true, force: true });
      throw new Error(`qwen_tts.py failed:\n${String(e.stderr || e.message).trim().split('\n').slice(-15).join('\n')}`);
    }
  } else {
    console.log(`chatterbox ${V.model || 'mtl'}: ${todo.length} lines x ${takes} takes`);
    execFileSync(home(process.env.CHATTERBOX_PYTHON) || path.join(HOME, '.venvs/chatterbox/bin/python'), ['-I', path.join(here, 'cb_tts.py'), jobsFile],
      { stdio: ['ignore', 'inherit', 'inherit'], env: { ...process.env, HF_HOME: home(process.env.HF_HOME) || path.join(HOME, '.venvs/chatterbox/hf'), HF_HUB_OFFLINE: process.env.HF_HUB_OFFLINE || '1' } });
  }
  for (const l of todo) {
    let best = null;
    for (let k = 1; k <= nTakes(l); k++) {
      const raw = path.join(tmp, `${path.basename(l.base)}-${k}.wav`), heard = transcribe(raw);
      // the transcriber writes numbers as digits, so the written line counts too
      const fit = Math.max(match(l.speak, heard), match(plain(l.text), heard));
      // a wrong figure is the worst miss: "1 %" heard for "10 %" halves the score
      const s = wrongFigure(plain(l.text) + ' ' + l.speak, heard.map((h) => h.text).join(' ')) ? fit / 2 : fit;
      console.log(`  take ${k} ${s.toFixed(2)} | ${heard.map((h) => h.text).join(' ')}`);
      if (heard.length && (!best || s > best.s)) best = { s, raw, heard };
    }
    if (!best) throw new Error(`no take of "${l.speak}" was heard`);
    const a0 = Math.max(0, best.heard[0].start - 0.1), b0 = Math.min(probe(best.raw), best.heard[best.heard.length - 1].end + 0.18);
    run('ffmpeg', ['-y', '-v', 'error', '-i', best.raw, '-af', `atrim=${a0.toFixed(3)}:${b0.toFixed(3)},asetpts=N/SR/TB,loudnorm=I=-18:TP=-2:LRA=11,afade=t=in:d=0.02,areverse,afade=t=in:d=0.04,areverse`, '-ar', '24000', '-ac', '1', l.wav]);
    fs.writeFileSync(`${l.base}.words.json`, JSON.stringify(best.heard.map((h) => ({ ...h, start: +(h.start - a0).toFixed(3), end: +(h.end - a0).toFixed(3) }))));
    fs.writeFileSync(`${l.base}.txt`, l.speak);
    if (best.s < 0.9) {
      // keep every take of a doubtful line to listen to: assets/voice/takes/<line>-<k>.wav (copy the chosen one over
      // assets/voice/<line>.wav and delete its .words.json, then run voice.mjs again to re-time it)
      const keep = path.join(out, 'takes'); fs.mkdirSync(keep, { recursive: true });
      for (let k = 1; k <= nTakes(l); k++) { const f = path.join(tmp, `${path.basename(l.base)}-${k}.wav`); if (fs.existsSync(f)) fs.copyFileSync(f, path.join(keep, path.basename(f))); }
      console.log(`WARN take: best match ${best.s.toFixed(2)} for "${l.speak}"; listen to assets/voice/takes/${path.basename(l.base)}-*.wav`);
    }
  }
  fs.rmSync(tmp, { recursive: true });
}

for (const [i, l] of lines.entries()) {
  const base = l.base;
  if (!fs.existsSync(l.wav)) {
    process.stdout.write(`speak ${i + 1}/${lines.length}: ${l.speak}\n`);
    fs.writeFileSync(`${base}.txt`, l.speak);          // the line goes in by file, never on a command line
    const r = JSON.parse(runNpx(['hyperframes', 'tts', `${base}.txt`, '-v', V.name, '-s', String(V.speed), '-o', l.wav, '--json']).trim().split('\n').pop());
    if (!r.ok) throw new Error(`tts failed: ${JSON.stringify(r.error)}`);
  }
  l.dur = probe(l.wav);
  // the heard words, in the line's own time
  if (!fs.existsSync(`${base}.words.json`)) {
    process.stdout.write(`time  ${i + 1}/${lines.length}\n`);
    // the words land in the transcript file the last JSON line names (the streamed 'words' rows can be empty)
    fs.writeFileSync(`${base}.words.json`, JSON.stringify(transcribe(l.wav)));
  }
  l.heard = JSON.parse(fs.readFileSync(`${base}.words.json`, 'utf8'));
}

// align the written words to the heard ones: matches in order keep their times, the rest are spread by length
function align(l) {
  const ws = l.words.map((w) => ({ ...w, n: norm(w.text) })), hs = l.heard.map((h) => ({ ...h, n: norm(h.text) }));
  const n = ws.length, m = hs.length, L = Array.from({ length: n + 1 }, () => new Int16Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = ws[i].n && ws[i].n === hs[j].n ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  for (let i = 0, j = 0; i < n && j < m;) {
    if (ws[i].n && ws[i].n === hs[j].n) { ws[i].start = hs[j].start; ws[i].end = hs[j].end; i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) i++; else j++;
  }
  const t0 = hs.length ? hs[0].start : 0.05, t1 = hs.length ? hs[m - 1].end : l.dur - 0.05;
  let i = 0;
  while (i < n) {                                   // fill each run of unmatched words between known edges
    if (ws[i].start != null) { i++; continue; }
    let j = i; while (j < n && ws[j].start == null) j++;
    const from = i ? ws[i - 1].end : t0, to = j < n ? ws[j].start : t1;
    const len = ws.slice(i, j).map((w) => Math.max(2, w.text.length)), sum = len.reduce((x, y) => x + y, 0);
    let t = from;
    for (let k = i; k < j; k++) { const d = Math.max(0, to - from) * len[k - i] / sum; ws[k].start = t; ws[k].end = t + d; t += d; }
    i = j;
  }
  return { words: ws.map(({ text, mark, start, end }) => ({ text, mark, start, end })), known: L[0][0] };
}

// lay the lines end to end
let t = V.lead;
const timed = [];
lines.forEach((l, i) => {
  if (i && lines[i - 1].si !== l.si) t += V.sceneGap - V.gap;
  const A = align(l);
  timed.push({ scene: l.scene, text: l.text, start: +t.toFixed(3), end: +(t + l.dur).toFixed(3), known: A.known, of: l.words.length,
    words: A.words.map((w) => ({ text: w.text, mark: w.mark, start: +(t + w.start).toFixed(3), end: +(t + w.end).toFixed(3) })) });
  l.at = t;
  t += l.dur + V.gap;
});
const DUR = +(t - V.gap + V.tail).toFixed(2);
const scenes = FILM.scenes.map((s, si) => {
  const first = timed.find((x) => x.scene === s.id);
  return { id: s.id, start: si === 0 ? 0 : first ? +Math.max(0, first.start - 0.2).toFixed(3) : null };
});
for (let k = 0; k < scenes.length; k++) {
  if (scenes[k].start == null) throw new Error(`scene ${scenes[k].id} says nothing: give it a line`);
  scenes[k].end = k + 1 < scenes.length ? null : DUR;
}
for (let k = 0; k + 1 < scenes.length; k++) scenes[k].end = scenes[k + 1].start;

// the mix: the lines in order, each padded with silence up to the next one's start (the last up to DUR), after
// the lead. (A sum of delayed inputs, amix, came out short: it ended a few seconds early and dropped the last lines.)
const RATE = 24000;
const inputs = lines.flatMap((l) => ['-i', l.wav]);
const fc = lines.map((l, i) => {
  const until = (i + 1 < lines.length ? lines[i + 1].at : DUR) - l.at;
  return `[${i}:a]aresample=${RATE},aformat=channel_layouts=mono,apad=whole_dur=${until.toFixed(4)},atrim=0:${until.toFixed(4)}[a${i}]`;
}).join(';')
  + `;anullsrc=r=${RATE}:cl=mono,atrim=0:${lines[0].at.toFixed(4)}[lead]`
  + `;[lead]${lines.map((_, i) => `[a${i}]`).join('')}concat=n=${lines.length + 1}:v=0:a=1[out]`;
const wavOut = path.join(dir, 'assets', 'voice.wav');
run('ffmpeg', ['-y', '-v', 'error', ...inputs, '-filter_complex', fc, '-map', '[out]', '-ar', String(RATE), '-c:a', 'pcm_s16le', wavOut]);
const got = probe(wavOut);
if (Math.abs(got - DUR) > 0.05) throw new Error(`voice.wav is ${got.toFixed(3)} s, expected ${DUR} s`);

const timing = { voice: QW ? 'qwen3-tts voice-design' : CB ? `chatterbox ${V.model || 'mtl'} ${path.basename(V.ref || 'built-in')}` : V.name, speed: V.speed, dur: DUR, scenes, lines: timed };
fs.writeFileSync(path.join(dir, 'assets', 'timing.json'), JSON.stringify(timing, null, 1));

// DUR in the FILM block
const filmAt = html.indexOf('const FILM = {');
const durRe = /DUR: [0-9.]+,/;
const head = html.slice(0, filmAt), rest = html.slice(filmAt);
if (!durRe.test(rest)) throw new Error('DUR: <number>, not found in the FILM block');
fs.writeFileSync(src, head + rest.replace(durRe, `DUR: ${DUR},`));

const weak = timed.filter((x) => x.known < x.of * 0.6);
for (const s of scenes) console.log(`${s.id.padEnd(8)} ${s.start.toFixed(2).padStart(7)} - ${s.end.toFixed(2).padStart(7)} s`);
for (const w of weak) console.log(`WARN timing: only ${w.known} of ${w.of} words heard in "${w.text}" (the rest are spread by length; check the captions against the voice)`);
console.log(`VOICE OK: ${lines.length} lines, ${nWords} words, DUR ${DUR} s -> assets/voice.wav, assets/timing.json`);
