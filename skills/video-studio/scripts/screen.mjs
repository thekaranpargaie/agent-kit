// Takes true pictures of the user's own page, so a product is never drawn from memory.
//
//   node screen.mjs <project-dir> <address> --name home [--size 1280x720] [--full]
//        [--do "type=#email:asha@example.com; click=Send; wait=400"]       before the picture, in this order; click takes the words on a
//                                                                          button or a CSS selector. Ask the user first if it saves or sends
//        [--hide ".customer,.email"]                                       private parts become plain blocks
//        [--mark "price=.price"]                                           a name for a part that has no words of its own
//
// <address>: a file, or http://localhost:... Nothing else: every other address is refused, and so is whatever the page asks
// from the internet. It has none of the user's logins. For any other page, ask the user for a screenshot (see --picture).
//   node screen.mjs <project-dir> --picture their.png --name home          uses a picture the user gave; parts are named with
//                                                                          --mark "Buy=820,410,160,48" (x,y,w,h in its pixels)
//
// Writes shots/<name>.png (twice as sharp) and shots.js: the place of every button, link, field and heading, under its own words.
// The page then uses M.screen(el, { shot: 'home' }) and .spot('Buy'). Also prints the page's colours, fonts and corners.
// Same --size for all pictures of one screen, then M.screen can change from one to the next.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { finder, stop } from './browser.mjs';

const argv = process.argv.slice(2), VALUE = ['name', 'size', 'do', 'hide', 'mark', 'picture', 'modules', 'scroll'];
const opt = (n) => { const i = argv.indexOf('--' + n); return i < 0 ? undefined : VALUE.includes(n) ? argv[i + 1] : true; };
const [dir, address] = argv.filter((x, i) => !x.startsWith('--') && !VALUE.includes((argv[i - 1] ?? '').slice(2)));
const name = opt('name') ?? 'home';
if (!dir || (!address && !opt('picture'))) stop(1, 'node screen.mjs <project-dir> <file or http://localhost:...> --name home');
if (!/^[\w-]+$/.test(name)) stop(1, '--name: letters, numbers, - and _ only');
const project = path.resolve(dir), shots = path.join(project, 'shots'), list = path.join(project, 'shots.js');
fs.mkdirSync(shots, { recursive: true });
const all = fs.existsSync(list) ? JSON.parse(fs.readFileSync(list, 'utf8').replace(/^window\.SHOTS = |;\s*$/g, '')) : {};
const pairs = String(opt('mark') ?? '').split(/;|,(?=[^,=]+=)/).filter(Boolean).map((p) => [p.slice(0, p.indexOf('=')).trim(), p.slice(p.indexOf('=') + 1).trim()]);
const save = (shot) => {
  all[name] = shot;
  fs.writeFileSync(list, 'window.SHOTS = ' + JSON.stringify(all) + ';\n');
  const parts = Object.keys(shot.marks);
  console.log(`${path.join(project, shot.file)}  ${shot.width}x${shot.height}\nparts: ${parts.slice(0, 40).join(' | ') || 'none'}${parts.length > 40 ? ` and ${parts.length - 40} more in shots.js` : ''}`);
  console.log('Open the picture once: is anything private in it?');
};

if (opt('picture')) {
  const from = path.resolve(opt('picture')), b = fs.readFileSync(from), png = b.readUInt32BE(0) === 0x89504e47;
  let width = png ? b.readUInt32BE(16) : 0, height = png ? b.readUInt32BE(20) : 0;
  for (let i = 2; !png && i < b.length - 9;) { if (b[i] !== 0xff) { i++; continue; } if (b[i + 1] >= 0xc0 && b[i + 1] <= 0xc3) { height = b.readUInt16BE(i + 5); width = b.readUInt16BE(i + 7); break; } i += 2 + b.readUInt16BE(i + 2); }
  if (!width) stop(1, 'only PNG and JPG pictures');
  const file = `shots/${name}${png ? '.png' : '.jpg'}`;
  if (path.join(project, file) !== from) fs.copyFileSync(from, path.join(project, file));
  save({ file, width, height, view: height, marks: Object.fromEntries(pairs.map(([n, v]) => { const [x, y, w, h] = v.split(',').map(Number); if (![x, y, w, h].every(Number.isFinite)) stop(1, `--mark ${n}: needs x,y,w,h`); return [n, { x, y, w, h }]; })) });
  process.exit(0);
}

const local = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\]|[\w-]+\.localhost)(:\d+)?(\/|$|\?|#)/i.test(address);
if (/^\w+:\/\//.test(address) && !local && !address.startsWith('file:')) stop(1, `${address} is not on this computer. Ask the user for a screenshot and use --picture`);
if (!local && !address.startsWith('file:') && !fs.existsSync(address)) stop(1, 'no such file: ' + address);
const [width, view] = (opt('size') ?? '1280x720').split('x').map(Number);
const { launch, close } = await finder([opt('modules'), project]), browser = await launch();
const end = async (code, why) => { await close(); if (why) console.error(why); process.exit(code); };
try {
  const page = await browser.newPage(), blocked = new Set();
  page.on('requestfailed', (r) => { if (!/^(data|blob):/.test(r.url())) blocked.add(r.url().split('?')[0].slice(0, 110)); });
  await page.setViewport({ width, height: view, deviceScaleFactor: 2, isMobile: width < 600, hasTouch: width < 600 });
  await page.goto(local || address.startsWith('file:') ? address : pathToFileURL(path.resolve(address)).href, { waitUntil: 'load', timeout: 30000 });
  if (local && !/^https?:\/\/(localhost|127\.0\.0\.1|\[::1\]|[\w-]+\.localhost)/i.test(page.url())) await end(1, 'the page went to another address: ' + page.url());
  const settle = (ms) => page.evaluate(async (m) => { await document.fonts.ready; await new Promise((r) => setTimeout(r, m)); }, ms);
  await settle(500);
  for (const act of String(opt('do') ?? '').split(';').map((x) => x.trim()).filter(Boolean)) {
    const [, verb, rest] = act.match(/^(\w+)=(.*)$/s) ?? await end(1, `--do: cannot read "${act}"`);
    if (verb === 'wait') await settle(Math.min(10000, +rest || 0));
    else if (verb === 'click') {                          // the words on it, or a CSS selector
      const own = await page.evaluateHandle((w) => [...document.querySelectorAll('button,a,label,summary,[role=button],[role=tab],[role=switch],input[type=submit]')].find((e) => (e.getAttribute('aria-label') || e.innerText || e.value || '').replace(/\s+/g, ' ').trim() === w && e.getClientRects().length) ?? null, rest);
      const e = own.asElement() ?? await page.$(rest).catch(() => null);
      if (!e) await end(1, `--do: nothing to click called "${rest}"`);
      await e.click(); await settle(500);
    }
    else if (verb === 'type') { const at = rest.lastIndexOf(':'); await page.type(rest.slice(0, at), rest.slice(at + 1)); }
    else await end(1, `--do knows click, type and wait, not "${verb}"`);
  }
  if (opt('scroll')) { await page.evaluate((y) => window.scrollTo(0, y), +opt('scroll')); await settle(400); }
  const found = await page.evaluate(({ hide, pairs, full }) => {
    const box = (e) => { const r = e.getBoundingClientRect(); return { x: Math.round(r.x + (full ? scrollX : 0)), y: Math.round(r.y + (full ? scrollY : 0)), w: Math.round(r.width), h: Math.round(r.height) }; };
    const seen = (e) => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 4 && r.height > 4 && c.visibility !== 'hidden' && +c.opacity > 0.1 && (full || (r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth)); };
    let hidden = 0;
    const covers = [];
    if (hide) for (const e of document.querySelectorAll(hide)) {        // a solid block on top, whatever it is: words, a photo, a canvas
      hidden++;
      const r = e.getBoundingClientRect(), b = document.createElement('div');
      b.style.cssText = `position:absolute;left:${r.x + scrollX}px;top:${r.y + scrollY}px;width:${r.width}px;height:${r.height}px;background:#c4c8cc;border-radius:4px;z-index:2147483647`;
      covers.push(b); e.style.setProperty('visibility', 'hidden', 'important');
      for (const c of e.querySelectorAll('*')) c.style.setProperty('visibility', 'hidden', 'important');
    }
    document.documentElement.append(...covers);
    const secret = (e) => hide && (e.closest(hide) || e.querySelector(hide));
    const marks = {}, put = (n, e) => { n = n.replace(/\s+/g, ' ').trim().slice(0, 48); if (!n) return; let k = n, i = 2; while (marks[k]) k = `${n} (${i++})`; marks[k] = box(e); };
    const missing = [];
    for (const [n, css] of pairs) { const e = document.querySelector(css); if (e) put(n, e); else missing.push(css); }
    for (const e of document.querySelectorAll('button,a,input,select,textarea,h1,h2,h3,label,summary,[role=button],[role=tab],[role=switch]')) if (seen(e) && Object.keys(marks).length < 120) put(secret(e) ? (e.closest(hide) ? '' : e.innerText) : e.getAttribute('aria-label') || (e.matches('input,select,textarea') ? e.placeholder || e.name || e.id : e.innerText) || '', e);
    const area = new Map(), ink = new Map(), press = new Map(), font = new Map(), round = new Map(), add = (m, k, v) => k && m.set(k, (m.get(k) ?? 0) + v);
    for (const e of document.querySelectorAll('body,body *')) {
      if (!seen(e)) continue;
      const c = getComputedStyle(e), r = e.getBoundingClientRect(), size = Math.min(r.width, innerWidth) * Math.min(r.height, innerHeight), clear = /, 0\)$|transparent/.test(c.backgroundColor);
      if (!clear) add(e.matches('button,a,[role=button],input[type=submit]') ? press : area, c.backgroundColor, size);
      const own = [...e.childNodes].filter((n) => n.nodeType === 3).reduce((n, x) => n + x.data.trim().length, 0);
      if (own) { add(ink, c.color, own); add(font, `${c.fontFamily.split(',')[0].replace(/["']/g, '')} ${c.fontWeight}`, own); }
      if (parseFloat(c.borderRadius) && r.width > 40) add(round, c.borderRadius, 1);
    }
    const hex = (s) => { const m = s.match(/^rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?/); return m ? '#' + m.slice(1, 4).map((x) => (+x).toString(16).padStart(2, '0')).join('') + (m[4] ? ` at ${Math.round(m[4] * 100)}%` : '') : s; };
    const best = (m, n, f = (x) => x) => [...m].sort((a, b) => b[1] - a[1]).slice(0, n).map(([k]) => f(k)).join(', ') || 'none';
    return { marks, missing, hidden, height: full ? document.documentElement.scrollHeight : innerHeight, look: { surfaces: best(area, 3, hex), words: best(ink, 3, hex), buttons: best(press, 3, hex), fonts: best(font, 3), corners: best(round, 2) } };
  }, { hide: opt('hide'), pairs, full: !!opt('full') });
  if (opt('hide') && !found.hidden) await end(1, `--hide "${opt('hide')}" matches nothing, so no picture was taken`);
  if (found.missing.length) console.log('WARN --mark found nothing for: ' + found.missing.join(', '));
  const file = `shots/${name}.png`;
  await page.screenshot({ path: path.join(project, file), type: 'png', fullPage: !!opt('full') });
  save({ file, width, height: found.height, view, marks: found.marks });
  console.log(Object.entries(found.look).map(([k, v]) => `${k}: ${v}`).join('\n'));
  if (blocked.size) console.log(`not loaded (outside this computer, or missing): ${[...blocked].slice(0, 6).join('  ')}${blocked.size > 6 ? ` and ${blocked.size - 6} more` : ''}\nLook whether the picture is still true without it.`);
} catch (e) { await end(2, String(e.message ?? e)); }
await end(0);
