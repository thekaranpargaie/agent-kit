/* Motion kit. Load timeline.js, then this, then the page's own script. You do not need to read below the list.
 *
 * M.start(t => { ... })            draw one frame for time t; gives window.seek and window.VIDEO, previews in a loop
 * M.beat('b2')                     { start, end, vo_start, vo_end, text }
 * M.at('b2', 'red')                second at which a phrase of that beat's line is said (the real word, once the voice is recorded)
 * M.set(el, { o, x, y, s, r })     opacity, move in px, scale, turn in degrees
 *
 * Each move takes t and the moment it begins, and returns numbers, so it works for elements, SVG and canvas:
 * M.rise(t, at)                    { o, y }    something arrives: 0.45 s
 * M.words(t, at, i)                { o, y }    word number i of a headline: 0.38 s each, 0.07 s apart
 * M.pop(t, at)                     { o, s }    the ONE thing just named, 10% over: 0.45 s
 * M.draw(t, at)                    0..1        a line, ring or underline draws itself: 0.45 s
 * M.travel(t, at, from, to)        number      one thing goes to its next place: 0.8 s, 1.2 s when far
 * M.camera(t, at, from, to)        number      the view moves or zooms: 1.4 s
 * M.become(t, at)                  0..1        one thing turns into another; mix sizes and colours with it: 0.8 s
 * M.change(t, at)                  { out, k }  next chapter: old words gone in 0.2 s (out), new picture in 0.6 s (k)
 * M.paper(el, { grain, edge, cell })   once, before M.start: darker edges and paper grain over the picture el, under what follows it
 * Pieces for screens, numbers and data. They give place and time; the page gives colour and drawing:
 * M.screen(el, { kind, shot, w, peak })  puts a true picture from screen.mjs into el: kind 'plain' 'browser' 'phone' 'terminal'; colours and
 *                                  corners from the CSS variables --frame, --frame-ink, --frame-radius. Gives { spot('Sign in', { of: 'shot2', pad }), show('shot2', k), view }: the box of a marked
 *                                  part, and the next picture faded in (k 0..1). peak: the name of the picture that is the peak
 * M.focus(t, [[0, null], [3, box]])  { x, y, s, dim }   the view goes to a box at that second, null is the whole frame; M.set it on a world
 *                                  with transform-origin 0 0; dim (0..1) says how much to darken the rest
 * M.pointer(t, [{ at, x, y, press }])  { x, y, s, down }   arrives, stops and presses exactly at `at`, so the result starts at `at` too
 * M.type(t, at, text, 16)          the text so far, 16 letters a second
 * M.count(t, at, from, to, { d, format })   text of a number that ends on the exact value; format(n) for units, else 1,234.5
 * M.scale(values, px)              { at(v), zero, max, ticks }   honest places from zero, for bars, lines and axes
 * M.sound('click', at)             click, key or tick, for something you SEE happen; on its own line beside the setup, not in the frame
 * M.subtitle(el, t, { now })       draws the caption; now: '#ffd166' also colours the word being said
 * Also: M.gone(t, at) 1..0 in 0.25 s, M.mix(a, b, k), M.colour('#a', '#b', k), M.seg(t, a, b) 0..1, M.rnd(i), M.caption(t)
 * Every move takes a last argument for its length in seconds, when a scene really needs another one.
 */
const M = (() => {
  const T = window.TIMELINE;
  if (!T) throw new Error('timeline.js is missing: run project.py script-check or fit_beats.py, and load it before motion.js');
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const seg = (t, a, b) => (b <= a ? +(t >= a) : clamp((t - a) / (b - a)));
  const mix = (a, b, k) => a + (b - a) * k;
  const out = (k) => 1 - (1 - k) ** 3, inout = (k) => (k < 0.5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2);
  const back = (k) => 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2;
  const rnd = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const hex = (c) => { const h = c.slice(1), f = h.length === 3 ? [...h].map((x) => x + x).join('') : h; return [0, 2, 4].map((i) => parseInt(f.slice(i, i + 2), 16)); };
  const colour = (a, b, k) => { const [x, y] = [hex(a), hex(b)]; return `rgb(${x.map((v, i) => Math.round(mix(v, y[i], k))).join(',')})`; };
  const beat = (id) => T.beats.find((b) => b.id === id) ?? (() => { throw new Error('no beat ' + id); })();
  const at = (id, phrase) => {
    const b = beat(id), i = b.text.toLowerCase().indexOf(String(phrase).toLowerCase());
    if (i < 0) throw new Error(`beat ${id} does not say "${phrase}"`);
    const said = b.words?.findLast((w) => w[0] <= i);
    if (said) return said[1];
    return mix(b.vo_start, b.vo_end, i / b.text.length);
  };
  const rise = (t, a, d = 0.45, y = 28) => ({ o: seg(t, a, a + Math.min(0.25, d)), y: mix(y, 0, out(seg(t, a, a + d))) });
  const words = (t, a, i, d = 0.38, y = 44) => rise(t, a + i * 0.07, d, y);
  const pop = (t, a, d = 0.45) => ({ o: +(t >= a), s: t < a ? 0 : back(seg(t, a, a + d)) });
  const draw = (t, a, d = 0.45) => out(seg(t, a, a + d));
  const travel = (t, a, from, to, d = Math.abs(to - from) > 800 ? 1.2 : 0.8) => mix(from, to, inout(seg(t, a, a + d)));
  const camera = (t, a, from, to, d = 1.4) => mix(from, to, inout(seg(t, a, a + d)));
  const become = (t, a, d = 0.8) => out(seg(t, a, a + d));
  const change = (t, a, d = 0.6) => ({ out: 1 - seg(t, a, a + 0.2), k: inout(seg(t, a, a + d)) });
  const gone = (t, a, d = 0.25) => 1 - seg(t, a, a + d);
  const set = (el, { o, x = 0, y = 0, s = 1, r = 0 }) => {
    if (o != null) { el.style.opacity = o; el.style.visibility = o > 0 ? 'visible' : 'hidden'; }
    el.style.transform = `translate(${x}px,${y}px) scale(${s}) rotate(${r}deg)`;
  };
  const caption = (t) => T.captions.find((c) => t >= c.start && t < c.end) ?? null;
  const paper = (el, { grain = 0.2, edge = 0.5, cell = 2 } = {}) => {
    const dark = document.createElement('div'), c = document.createElement('canvas');
    dark.style.cssText = `position:absolute;inset:0;background:radial-gradient(ellipse at 55% 42%,#0000 52%,rgba(10,5,26,${edge}) 100%)`;
    c.width = Math.ceil(T.width / cell); c.height = Math.ceil(T.height / cell); c.dataset.decor = 'paper';
    c.style.cssText = `position:absolute;left:0;top:0;width:${T.width}px;height:${T.height}px;mix-blend-mode:overlay;opacity:${grain}`;
    const g = c.getContext('2d'), im = g.createImageData(c.width, c.height);
    for (let i = 0, s = 7; i < im.data.length; i += 4) { s = (s * 16807) % 2147483647; im.data[i] = im.data[i + 1] = im.data[i + 2] = 128 + (s / 2147483647 - 0.5) * 120; im.data[i + 3] = 255; }
    g.putImageData(im, 0, 0);
    el.after(dark, c);
  };
  const { width: W, height: H } = T, inside = { now: false };
  /** Where a list of [second, value] stands at t: the last one, the one before it, and how far between them. */
  const step = (t, list, d) => { const n = Math.max(0, list.findLastIndex(([at]) => t >= at)); return [list[Math.max(0, n - 1)][1], list[n][1], n ? inout(seg(t, list[n][0], list[n][0] + d)) : 1]; };
  const focus = (t, list, d = 1.1) => {
    const [from, to, k] = step(t, list, d), all = { x: 0, y: 0, w: W, h: H }, a = from ?? all, b = to ?? all;
    const size = (q) => Math.min(W / q.w, H / q.h), s = Math.exp(mix(Math.log(size(a)), Math.log(size(b)), k));   // equal steps for the eye
    const [sa, sb] = [size(a), size(b)], u = Math.abs(sa - sb) < 1e-6 ? k : (1 / s - 1 / sa) / (1 / sb - 1 / sa);   // the target stays on a straight way
    const cx = mix(a.x + a.w / 2, b.x + b.w / 2, u), cy = mix(a.y + a.h / 2, b.y + b.h / 2, u);
    return { x: W / 2 - cx * s, y: H / 2 - cy * s, s, dim: mix(+!!from, +!!to, k) };
  };
  const pointer = (t, path, d = 0.7) => {
    const [a, b, k] = step(t, path.map((p, i) => [i ? p.at - 0.15 - d : -1, p]), d), hit = path.find((p) => p.press && t >= p.at - 0.1 && t < p.at + 0.15);
    const down = hit ? (t < hit.at ? seg(t, hit.at - 0.1, hit.at) : 1 - seg(t, hit.at, hit.at + 0.15)) : 0;
    return { x: mix(a.x, b.x, k), y: mix(a.y, b.y, k), s: 1 - 0.14 * down, down };
  };
  const type = (t, at, text, speed = 16) => { const all = [...text]; return all.slice(0, Math.max(0, Math.floor((t - at) * speed + 1e-6))).join(''); };
  const count = (t, at, from, to, { d = 1.2, format } = {}) => {
    const k = seg(t, at, at + d), digits = Math.max(...[from, to].map((n) => (String(n).split('.')[1] ?? '').length)), n = k >= 1 ? to : +mix(from, to, out(k)).toFixed(digits);
    return format ? format(n) : n.toLocaleString(T.lang === 'hi' ? 'en-IN' : 'en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
  };
  const scale = (values, px) => {
    const top = Math.max(0, ...values), low = Math.min(0, ...values), raw = (top - low || 1) / 4, p10 = 10 ** Math.floor(Math.log10(raw)), unit = [1, 2, 2.5, 5, 10].find((m) => m * p10 >= raw * 0.999) * p10;
    const max = Math.ceil(top / unit - 1e-9) * unit, min = Math.floor(low / unit + 1e-9) * unit, place = (v) => ((v - min) / (max - min || 1)) * px;
    return { at: place, zero: place(0), max, min, ticks: Array.from({ length: Math.round((max - min) / unit) + 1 }, (_, i) => +(min + i * unit).toPrecision(12)) };
  };
  const screen = (el, { kind = 'plain', shot, w, title = '', peak }) => {
    const all = window.SHOTS ?? {}, get = (n) => all[n] ?? (() => { throw new Error(`no shot "${n}": make it with screen.mjs, and load shots.js before motion.js`); })();
    const first = get(shot), k = w / first.width, bar = { browser: 52, terminal: 44, phone: 0, plain: 0 }[kind], rim = kind === 'phone' ? 14 : 0;
    el.style.cssText += `;width:${w + rim * 2}px;box-sizing:border-box;padding:${rim}px;overflow:hidden;background:var(--frame,#e9e7e2);border-radius:${kind === 'phone' ? w * 0.11 + 'px' : 'var(--frame-radius,0px)'}`;
    el.innerHTML = (bar ? `<div data-decor style="height:${bar}px;display:flex;align-items:center;gap:10px;padding:0 20px;color:var(--frame-ink,#6b6862);font:500 22px system-ui,sans-serif">${'<i style="width:13px;height:13px;border-radius:50%;background:currentColor;opacity:.45"></i>'.repeat(3)}<span style="margin-left:14px"></span></div>` : '')
      + `<div style="position:relative;overflow:hidden;width:${w}px;height:${Math.round(first.view * k)}px;border-radius:${rim ? w * 0.11 - rim : 0}px"></div>`;
    if (bar) el.querySelector('span').textContent = title;
    const view = el.lastElementChild, pictures = {};
    for (const n of Object.keys(all)) if (all[n].width === first.width) { const i = pictures[n] = new Image(); i.src = all[n].file; i.style.cssText = `position:absolute;left:0;top:0;width:${w}px;visibility:${n === shot ? 'visible' : 'hidden'}`; if (n === peak) i.dataset.peak = ''; view.append(i); }
    return { view,
      show: (n, k2 = 1, scroll = 0) => {                 // k2 fades it in over the one before; scroll in px of the real page
        get(n);
        for (const m in pictures) if (m === n) { pictures[m].style.zIndex = 1; pictures[m].style.opacity = k2; pictures[m].style.visibility = k2 > 0 ? 'visible' : 'hidden'; pictures[m].style.transform = `translateY(${-scroll * k}px)`; } else { pictures[m].style.zIndex = 0; }
      },
      spot: (name, { of = shot, pad = 0, scroll = 0 } = {}) => {
        const s = get(of), key = Object.keys(s.marks).find((m) => m === name) ?? Object.keys(s.marks).find((m) => m.toLowerCase().includes(name.toLowerCase()));
        if (!key) throw new Error(`shot "${of}" has no part "${name}". It has: ${Object.keys(s.marks).slice(0, 20).join(' | ')}`);
        const m = s.marks[key], x = el.offsetLeft + rim + m.x * k - pad, y = el.offsetTop + rim + bar + (m.y - scroll) * k - pad;
        return { x, y, w: m.w * k + pad * 2, h: m.h * k + pad * 2, cx: x + m.w * k / 2 + pad, cy: y + m.h * k / 2 + pad };
      } };
  };
  window.SOUNDS = [];
  const sound = (name, at, gain = 0) => { if (inside.now) throw new Error('M.sound belongs beside the setup, not inside M.start: a frame is drawn many times'); window.SOUNDS.push({ name, at: +(+at).toFixed(3), gain }); return at; };
  const subtitle = (el, t, { now } = {}) => {
    const c = caption(t); el.replaceChildren(); if (!c) return;
    c.lines.forEach((line, n) => {
      if (n) el.append('\n');
      const own = now ? (c.words ?? []).filter((w) => w[0] === n) : []; let from = 0;
      for (const [, i, len, s, e] of own) { el.append(line.slice(from, i)); const b = document.createElement('span'); b.textContent = line.slice(i, i + len); if (t >= s && t < e) b.style.color = now; el.append(b); from = i + len; }
      el.append(line.slice(from));
    });
  };
  const start = (frame) => {
    window.VIDEO = { duration: T.duration, fps: T.fps, width: T.width, height: T.height };
    window.seek = (t) => { inside.now = true; try { frame(clamp(t, 0, T.duration)); } finally { inside.now = false; } };
    window.seek(0);
    if (new URLSearchParams(location.search).has('render')) return;
    const fit = () => { document.body.style.zoom = Math.min(innerWidth / T.width, innerHeight / T.height); };
    fit(); addEventListener('resize', fit);
    const begin = performance.now();
    const loop = (now) => { window.seek(((now - begin) / 1000) % T.duration); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  };
  return { focus, pointer, type, count, scale, screen, sound, subtitle, start, paper, beat, at, set, rise, words, pop, draw, travel, camera, become, change, gone, mix, colour, seg, rnd, caption, clamp };
})();
