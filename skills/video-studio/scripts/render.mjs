// Draws the page's frames in Chrome. The page gives window.seek(seconds) and window.VIDEO (motion.js does both).
//
//   node render.mjs <project-dir> --draft           four moments before the user's first yes: first, peak, palest, last.
//                                                   stills/draft-1.jpg (all four, for you), draft-peak.jpg and draft-last.jpg (for the user)
//   node render.mjs <project-dir> --look            checks the words, then one or more phone-size sheets: stills/sheet-1.jpg ...
//   node render.mjs <project-dir> --stills 1.5,8    full-size stills: stills/still-1.5.jpg
//   node render.mjs <project-dir>                   every frame: frames/00000.jpg ...
//   node render.mjs <project-dir> --range 12,15     only these seconds again, the other frames stay
//   node render.mjs <project-dir> --sounds          only sounds.json, the list of M.sound; every other way writes it too
// Options: --html index.html  --workers N  --modules <folder that has node_modules/puppeteer-core>
//
// --look reports text that is too small, on screen too short, outside the frame, overlapping or too close in colour to
// what is behind it, and headlines that never move. It cannot see words inside a canvas or a picture, and it does not judge
// beauty: look at the sheets too.
//   data-decor     texture nobody has to read (it is listed, so do not hide the story there)
//   data-caption   captions: they follow the voice, so their reading time is not checked
//   data-peak      what must be seen at the peak ("peak" in the project file): its size and colour are compared with what is behind it
// Exit codes: 0 fine, 2 the page has an error or misses a file, 3 puppeteer-core or Chrome is missing, 4 no seek or VIDEO.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { finder, stop } from './browser.mjs';

const argv = process.argv.slice(2), VALUE = ['stills', 'range', 'html', 'workers', 'modules'];
const opt = (name) => { const i = argv.indexOf('--' + name); return i < 0 ? undefined : VALUE.includes(name) ? argv[i + 1] : true; };
const project = path.resolve(argv.find((x, i) => !x.startsWith('--') && !VALUE.includes((argv[i - 1] ?? '').slice(2))) ?? '.');
const html = path.resolve(project, opt('html') ?? 'index.html');
if (!fs.existsSync(html)) stop(1, 'no such file: ' + html);
const stateFile = path.join(project, 'video-project.json');
const st = fs.existsSync(stateFile) ? JSON.parse(fs.readFileSync(stateFile, 'utf8')) : {};

const here = path.dirname(fileURLToPath(import.meta.url));
const { launch, close } = await finder([opt('modules'), project]);

const quit = async (code, why) => { await close(); if (why) console.error(why); process.exit(code); };

/** A browser with the page loaded and ready. Its problems stop the run at once, not after the last frame. */
const open = async () => {
  const browser = await launch();
  const page = await browser.newPage(), bad = [];
  page.on('pageerror', (e) => bad.push(e.message ?? String(e)));
  page.on('requestfailed', (r) => bad.push('not loaded: ' + r.url()));
  page.on('response', (r) => { if (r.status() >= 400) bad.push(`not loaded (${r.status()}): ${r.url()}`); });
  const size = { width: st.width ?? 1920, height: st.height ?? 1080, deviceScaleFactor: 1 };
  await page.setViewport(size);
  await page.goto(pathToFileURL(html).href + '?render', { waitUntil: 'load' });
  const video = await page.evaluate(async () => { await window.ready; return typeof window.seek === 'function' && window.VIDEO ? window.VIDEO : null; }).catch(() => null);
  if (bad.length) await quit(2, 'page errors:\n' + bad.join('\n'));
  if (!video) await quit(4, 'the page must give window.seek(t) and window.VIDEO = {duration, fps, width, height}');
  const { width = size.width, height = size.height } = video;
  await page.setViewport({ width, height, deviceScaleFactor: 1 });
  const seek = async (t) => {
    await page.evaluate(async (x) => { window.seek(x); if (document.fonts.status !== 'loaded') await document.fonts.ready; }, t);
    if (bad.length) await quit(2, `page errors at ${t.toFixed(2)} s:\n` + bad.join('\n'));
  };
  await seek(0);
  await page.evaluate(() => Promise.all([...document.images].map((i) => i.decode().catch(() => {}))));
  const fonts = await page.evaluate(() => [...document.fonts].filter((f) => f.status === 'error').map((f) => f.family));
  if (fonts.length) await quit(2, 'fonts not loaded: ' + fonts.join(', '));
  const shoot = (file) => page.screenshot({ ...(file ? { path: file } : {}), type: 'jpeg', quality: 95, captureBeyondViewport: false });   // the frame is the viewport: a third faster, same picture
  return { page, seek, shoot, video: { ...video, width, height } };
};

/** Runs in the page: every block of words that can be seen now, with its real size on the frame. */
const WORDS = () => {
  const W = innerWidth, H = innerHeight, groups = new Map(), seen = new Map();
  const opacity = (el) => {
    if (!el || el === document.documentElement) return 1;
    if (!seen.has(el)) { const c = getComputedStyle(el); seen.set(el, c.display === 'none' ? 0 : +c.opacity * opacity(el.parentElement)); }
    return seen.get(el);
  };
  const block = (el) => { while (el.parentElement && !(el instanceof SVGTextElement) && /^(inline|contents)/.test(getComputedStyle(el).display)) el = el.parentElement; return el; };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const text = n.data.trim(), el = n.parentElement;
    if (!text || el.closest('script,style,noscript,title,desc')) continue;
    const own = block(el), c = getComputedStyle(el);
    const g = groups.get(own) ?? { text: '', all: 0, shown: 0, size: 0, box: null, parts: [], decor: !!own.closest('[data-decor]'), caption: !!own.closest('[data-caption]') };
    groups.set(own, g);
    g.text += (g.text ? ' ' : '') + text; g.all += text.length;
    const range = document.createRange(); range.selectNodeContents(n);
    const r = range.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
    if (!r.width || c.visibility === 'hidden' || opacity(el) < 0.6 || x < 0 || y < 0 || x > W || y > H) continue;
    let scale = 1;
    if (el instanceof SVGElement) { const m = el.getScreenCTM?.(); if (m) scale = Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)); }
    else { const host = el.offsetHeight ? el : own; if (host.offsetHeight) scale = host.getBoundingClientRect().height / host.offsetHeight; }
    g.shown += text.length;
    g.size = Math.max(g.size, parseFloat(c.fontSize) * scale);
    const em = parseFloat(c.fontSize) * scale, tight = (q) => { const cut = Math.max(0, (q.height - em * 0.85) / 2); return [q.left, q.top + cut, q.right, q.bottom - cut]; };   // letters, without the empty space of the line
    for (const q of range.getClientRects()) g.parts.push({ box: tight(q), em, colour: el instanceof SVGElement ? c.fill : c.webkitTextFillColor });
    const [l, u, e, d] = tight(r);
    g.box = g.box ? [Math.min(g.box[0], l), Math.min(g.box[1], u), Math.max(g.box[2], e), Math.max(g.box[3], d)] : [l, u, e, d];
  }
  const canvas = [...document.querySelectorAll('canvas:not([data-decor])')].some((c) => { const r = c.getBoundingClientRect(); return r.width * r.height > W * H * 0.4; });
  return { canvas, groups: [...groups.values()].filter((g) => g.shown >= g.all * 0.9).map(({ text, size, box, parts, decor, caption }) => ({ text, size, box, parts, decor, caption })) };
};

/** Runs in the page: the weakest contrast of each block, measured on a picture of the frame without its words. */
const CONTRAST = async (picture, groups) => {
  const img = new Image(); img.src = picture; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
  const light = (rgb) => { const [r, v, b] = rgb.map((x) => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * v + 0.0722 * b; };
  return groups.map(({ parts }) => {
    let worst = 21;
    for (const { box: [l, u, r, d], em, colour } of parts) {
      const m = colour.match(/^rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)/);
      if (!m || (m[4] ?? 1) < 0.6) continue;                    // a gradient or picture inside the letters: not measurable here
      const a = light(m.slice(1, 4).map(Number)), wide = Math.max(4, em * 0.5);
      for (let x = Math.max(0, l); x < Math.min(c.width, r) - 2; x += wide) {      // piece by piece: one bad letter is enough
        const top = Math.max(0, Math.floor(u)), w = Math.floor(Math.min(wide, r - x, c.width - x)), h = Math.floor(Math.min(c.height, d) - top);
        if (w < 2 || h < 2) continue;
        const px = g.getImageData(Math.floor(x), top, w, h).data, sum = [0, 0, 0];
        for (let i = 0; i < px.length; i += 4) for (const k of [0, 1, 2]) sum[k] += px[i + k];
        const b = light(sum.map((s) => s / (px.length / 4)));
        worst = Math.min(worst, (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05));
      }
    }
    return worst;
  });
};
const NO_WORDS = '*{-webkit-text-fill-color:transparent!important}text,tspan{fill:transparent!important;stroke:transparent!important}';

/** Runs in the page: how much of the frame changes when the peak is taken away, and how different its colours are (0 to 100). */
const DIFFERENCE = async (withIt, without) => {
  const read = async (src) => { const img = new Image(); img.src = src; await img.decode(); const c = document.createElement('canvas'); c.width = img.width >> 1; c.height = img.height >> 1; const g = c.getContext('2d'); g.drawImage(img, 0, 0, c.width, c.height); return g.getImageData(0, 0, c.width, c.height).data; };
  const a = await read(withIt), b = await read(without), far = [];
  for (let i = 0; i < a.length; i += 4) {
    const m = (a[i] + b[i]) / 2, r = a[i] - b[i], g = a[i + 1] - b[i + 1], v = a[i + 2] - b[i + 2];
    const d = Math.sqrt((2 + m / 256) * r * r + 4 * g * g + (2 + (255 - m) / 256) * v * v) / 7.65;     // weighted as the eye weighs colours
    if (d > 3) far.push(d);
  }
  far.sort((x, y) => x - y);
  return { share: far.length / (a.length / 4) * 100, colour: far[far.length >> 1] ?? 0 };
};

const look = async ({ page, seek, shoot, video }, draft) => {
  const beats = st.beats?.every((b) => 'start' in b) && st.beats.length ? st.beats : Array.from({ length: Math.ceil(video.duration / 4) }, (_, i) => ({ id: `${i * 4}s`, start: i * 4, end: Math.min(video.duration, i * 4 + 4) }));
  const min = st.text_min ?? 40, story = st.text_story ?? (video.width > video.height ? 70 : 40), step = 0.2, notes = new Map(), decor = new Set();
  const note = (kind, key, line) => { const k = notes.get(kind) ?? new Map(); notes.set(kind, k); if (!k.has(key)) k.set(key, line); };
  const runs = new Map(), short = (s) => `"${s.length > 46 ? s.slice(0, 44) + '…' : s}"`, name = (t) => (beats.findLast((b) => t >= b.start - 0.001) ?? beats[0]).id;
  let canvas = false;
  const heads = new Map();
  const end = (r, typing) => {
    const count = r.text.split(/\s+/).length, need = Math.max(1.5, 0.4 * count), have = r.last - r.first + step;
    if (!typing && !r.caption && have + step < need && /\p{L}/u.test(r.text)) note('too short', r.text, `${r.beat} ${short(r.text)} is up for ${have.toFixed(1)} s, reading it takes ${need.toFixed(1)} s`);
    if (typing) return;
    if (r.size < min - 0.5) note('too small', r.text, `${r.beat} ${short(r.text)} is ${Math.round(r.size)} px, the least is ${min}`);
    else if (r.size < story - 0.5) note('small on a phone held upright', r.text, `${r.beat} ${short(r.text)} is ${Math.round(r.size)} px, story words want ${story}`);
  };
  for (let t = 0; t < video.duration && !draft; t += step) {
    await seek(t);
    const now = await page.evaluate(WORDS), here = new Set();
    canvas ||= now.canvas;
    for (const g of now.groups) {
      if (g.decor) { decor.add(g.text); continue; }
      const key = g.text.replace(/[\d.,]+/g, '#');            // a number that counts up is one text
      here.add(key);
      const r = runs.get(key) ?? { text: g.text, first: t, beat: name(t), size: 0, caption: g.caption };
      Object.assign(r, { last: t, text: g.text, size: Math.max(r.size, g.size) });
      runs.set(key, r);
    }
    for (const [k, r] of runs) if (!here.has(k)) { end(r, [...here].some((h) => h.startsWith(k) || k.startsWith(h))); runs.delete(k); }   // typed letter by letter: only the whole text counts
  }
  for (const r of runs.values()) end(r);
  const dir = path.join(project, 'stills'), files = [];
  fs.mkdirSync(dir, { recursive: true });
  const find = (id) => beats.find((b) => b.id === id), named = st.peak?.beat, peakBeat = find(named), pale = find(st.palest);
  if (named && !peakBeat) await quit(1, `"peak" names the beat ${named}, which does not exist`);
  let peakAt = null;
  if (peakBeat) {
    const said = st.peak.word ? await page.evaluate((b, w) => { try { return M.at(b, w); } catch { return null; } }, named, st.peak.word) : null;
    if (st.peak.word && said == null) note('peak', 'word', `${named} does not say "${st.peak.word}", so its middle is used`);
    peakAt = Math.min(peakBeat.end - 0.15, said == null ? (peakBeat.start + peakBeat.end) / 2 : said + 1);
  } else if (draft && st.type !== 'ident') await quit(1, 'set "peak" in the project file first: the beat, the word, and what becomes visible there');
  const last = beats.at(-1), moments = draft
    ? [[beats[0], 0], [peakBeat ?? beats[beats.length >> 1], peakAt ?? video.duration / 2], [pale ?? beats[1] ?? beats[0], ((b) => b.start + (b.end - b.start) * 0.7)(pale ?? beats[1] ?? beats[0])], [last, video.duration - 0.1]]
    : beats.flatMap((b) => [0.45, 0.9].map((part) => [b, b.start + (b.end - b.start) * part]));       // the middle, and just before the cut
  if (draft && !pale) note('peak', 'pale', 'no "palest" beat is named, so the second beat is used. Words fail on the lightest picture first: name it');
  if (peakAt != null) {
    await seek(peakAt);
    const uri = async () => 'data:image/jpeg;base64,' + Buffer.from(await shoot()).toString('base64');
    const parts = await page.evaluate(() => document.querySelectorAll('[data-peak]').length);
    if (!parts) note('peak', 'mark', `nothing carries data-peak, so nobody measured whether "${st.peak.shows ?? 'the peak'}" can be seen`);
    else {
      const full = await uri(), style = await page.addStyleTag({ content: '[data-peak],[data-peak] *{visibility:hidden!important}' }), without = await uri();
      await style.evaluate((s) => s.remove());
      const { share, colour } = await page.evaluate(DIFFERENCE, full, without);
      console.log(`peak at ${peakAt.toFixed(1)} s: ${share.toFixed(1)}% of the frame, colour difference ${colour.toFixed(0)} of 100`);
      if (share < 1) note('peak', 'share', `only ${share.toFixed(1)}% of the frame shows it. Make it larger, or more of it`);
      if (colour < 18) note('peak', 'colour', `it hardly differs from what is behind it (${colour.toFixed(0)} of 100, the least is 18). Change its colour or the background`);
    }
  }
  for (const [b, t] of moments) {
    await seek(t);
    const { groups } = await page.evaluate(WORDS), f = path.join(dir, `.look-${String(files.length).padStart(3, '0')}.jpg`);
    await shoot(f); files.push(f);
    const style = await page.addStyleTag({ content: NO_WORDS }), bare = Buffer.from(await shoot()).toString('base64');
    await style.evaluate((s) => s.remove());
    const contrast = await page.evaluate(CONTRAST, 'data:image/jpeg;base64,' + bare, groups);
    const top = groups.filter((g) => !g.decor && !g.caption && g.size >= story).sort((x, y) => y.size - x.size)[0];
    if (top) { const [l, u, r, d] = top.box; heads.set(b.id, { text: top.text, place: `${['left', 'middle', 'right'][Math.min(2, Math.floor((l + r) / 2 / video.width * 3))]} ${['top', 'centre', 'bottom'][Math.min(2, Math.floor((u + d) / 2 / video.height * 3))]}`, left: l, top: u }); }
    for (const [i, g] of groups.entries()) {
      const [l, u, r, d] = g.box;
      if (draft && !g.decor && g.size < min - 0.5) note('too small', g.text, `${b.id} ${short(g.text)} is ${Math.round(g.size)} px, the least is ${min}`);
      if (!g.decor && contrast[i] < (g.size >= 60 ? 3 : 4.5)) note('hard to read against the picture', g.text, `${b.id} ${short(g.text)} at ${t.toFixed(1)} s: contrast ${contrast[i].toFixed(1)}, the least is ${g.size >= 60 ? 3 : 4.5}. Move the words or put a shade behind them`);
      if (l < -4 || u < -4 || r > video.width + 4 || d > video.height + 4) note('cut off', g.text, `${b.id} ${short(g.text)} leaves the frame at ${t.toFixed(1)} s`);
      for (const h of groups.slice(i + 1)) {
        const w = Math.min(r, h.box[2]) - Math.max(l, h.box[0]), v = Math.min(d, h.box[3]) - Math.max(u, h.box[1]);
        const least = Math.min((r - l) * (d - u), (h.box[2] - h.box[0]) * (h.box[3] - h.box[1]));
        if (w > 0 && v > 0 && w * v > least * 0.15) note('overlap', g.text + '|' + h.text, `${b.id} ${short(g.text)} and ${short(h.text)} at ${t.toFixed(1)} s`);
      }
    }
  }
  let row = [];
  for (const b of beats) {                                  // the same place again and again is what makes a video look like slides
    const h = heads.get(b.id), before = row.at(-1);
    if (!h) continue;
    if (before && h.text === before.text) continue;
    row = before && Math.abs(h.left - before.left) < video.width * 0.04 && Math.abs(h.top - before.top) < video.height * 0.06 ? [...row, h] : [h];
    if (row.length === 3 && !draft) note('same layout', h.place, `three headlines in a row start in one place (${h.place}), up to ${b.id}. Move the words, or let the picture speak`);
  }
  for (const kind of ['same layout', 'peak', 'cut off', 'overlap', 'hard to read against the picture', 'too small', 'too short', 'small on a phone held upright']) {
    const k = [...(notes.get(kind)?.values() ?? [])];
    if (k.length) console.log(`WARN ${kind}: ${k.length}\n` + k.slice(0, 6).map((x) => '  ' + x).join('\n') + (k.length > 6 ? `\n  ... and ${k.length - 6} more of this kind` : ''));
  }
  if (!notes.size) console.log(draft ? 'words in these four moments are fine' : 'words: size, reading time, place and contrast are fine');
  if (canvas) console.log('NOT CHECKED: a large canvas. Words drawn in it cannot be measured; read them on the sheet.');
  if (decor.size) console.log(`marked as decoration, not checked: ${[...decor].slice(0, 6).map(short).join(', ')}${decor.size > 6 ? ` and ${decor.size - 6} more` : ''}`);
  const py = path.join(here, 'sheet.py');
  for (const cmd of process.platform === 'win32' ? ['python', 'py'] : ['python3', 'python']) {
    const r = spawnSync(cmd, [py, project, 'stills', draft ? 'draft' : 'sheet', ...files], { encoding: 'utf8' });
    if (r.error) continue;
    console.log((r.stdout + r.stderr).trim());
    if (draft) console.log(`first, peak, palest, last. Cover the words: does "${st.peak?.shows ?? 'the main thing'}" really happen in the second picture?\nFor the user, full size: ${path.join(dir, 'draft-peak.jpg')} and draft-last.jpg`);
    break;
  }
  if (draft) { fs.copyFileSync(files[1], path.join(dir, 'draft-peak.jpg')); fs.copyFileSync(files[3], path.join(dir, 'draft-last.jpg')); }
  for (const f of files) fs.rmSync(f, { force: true });
};

const first = await open(), { video } = first;
{ // the sounds the page named while it loaded: one list, written by one browser, for mix.py
  const cues = await first.page.evaluate(() => window.SOUNDS ?? []);
  fs.writeFileSync(path.join(project, 'sounds.json'), JSON.stringify(cues));
  if (opt('sounds')) { console.log(`${cues.length} sounds in sounds.json`); await quit(0); }
}
if (opt('look') || opt('draft')) { await look(first, !!opt('draft')); await quit(0); }
if (opt('stills')) {
  const dir = path.join(project, 'stills');
  fs.mkdirSync(dir, { recursive: true });
  for (const t of String(opt('stills')).split(',').map(Number)) {
    if (!(t >= 0 && t <= video.duration)) await quit(1, `${t} is not a second of this video`);
    await first.seek(t); await first.shoot(path.join(dir, `still-${t}.jpg`));
    console.log(path.join(dir, `still-${t}.jpg`));
  }
  await quit(0);
}

const total = Math.round(video.duration * video.fps), dir = path.join(project, 'frames');
let [from, to] = [0, total];
if (opt('range')) {
  const [s, e] = String(opt('range')).split(',').map(Number);
  if (!(s >= 0 && e > s)) await quit(1, '--range needs two seconds, like 12,15');
  [from, to] = [Math.floor(s * video.fps), Math.min(total, Math.ceil(e * video.fps))];
  if (from >= to) await quit(1, `--range ${s},${e} is outside the video, which lasts ${video.duration} s`);
}
/** Runs in the page: soft edges and blur may come out a shade different each time; anything more is a real difference. */
const SAME = async (one, two) => {
  const read = async (src) => { const img = new Image(); img.src = src; await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; const g = c.getContext('2d'); g.drawImage(img, 0, 0); return g.getImageData(0, 0, c.width, c.height).data; };
  const a = await read(one), b = await read(two);
  let far = 0;
  for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 16) far++;
  return far < 30;
};
// The same time must give the same picture whichever frame came before; only then may several browsers share the work.
let workers = Math.max(1, +(opt('workers') ?? Math.min(8, Math.floor(os.cpus().length / 2), Math.floor((process.platform === 'darwin' ? os.totalmem() / 3 : os.freemem()) / 6e8))) || 1);      // about 600 MB each
workers = Math.min(workers, Math.ceil((to - from) / 30));
const others = Promise.all(Array.from({ length: workers - 1 }, open));
const probe = [0.15, 0.4, 0.65, 0.9].map((k) => Math.round(k * total) / video.fps), forward = [];
const still = async () => 'data:image/jpeg;base64,' + Buffer.from(await first.shoot()).toString('base64');
for (const t of probe) { await first.seek(t); forward.push(await still()); }
let steady = true;
for (let i = probe.length - 1; i >= 0; i--) { await first.seek(probe[i]); const again = await still(); steady &&= again === forward[i] || await first.page.evaluate(SAME, again, forward[i]); }
if (!steady) { console.log('WARN the same second gives different pictures depending on what came before (state or unseeded chance in the page). One browser is used; fix the page.'); workers = 1; }

fs.mkdirSync(dir, { recursive: true });
if (!opt('range')) for (const f of fs.readdirSync(dir)) if (f.endsWith('.jpg')) fs.unlinkSync(path.join(dir, f));
const began = Date.now(), crew = [first, ...(workers > 1 ? await others : [])], share = Math.ceil((to - from) / workers);
let done = 0, told = 0;
await Promise.all(crew.map(async (w, n) => {
  for (let i = from + n * share; i < Math.min(to, from + (n + 1) * share); i++) {
    await w.seek(i / video.fps);
    await w.shoot(path.join(dir, String(i).padStart(5, '0') + '.jpg'));
    if (++done / (to - from) >= told + 0.25) { told += 0.25; console.log(`${done}/${to - from}`); }
  }
})).catch((e) => quit(2, String(e.message ?? e)));
console.log(`${to - from} frames ${video.width}x${video.height} in ${((Date.now() - began) / 1000).toFixed(0)} s with ${workers} browser${workers > 1 ? 's' : ''}`);
await quit(0);
