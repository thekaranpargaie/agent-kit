/* Motion kit. Load timeline.js, then this, then the page's own script. You do not need to read below the list.
 *
 * M.start(t => { ... })            draw one frame for time t; gives window.seek and window.VIDEO, previews in a loop
 * M.beat('b2')                     { start, end, vo_start, vo_end, text }
 * M.at('b2', 'red')                second at which a phrase of that beat's line is said (estimate, or exact from anchors)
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
    const marks = T.anchors[b.line], ends = [...b.text.matchAll(/[.,;:!?।]\s+/g)].map((m) => m.index + m[0].length);
    if (marks && marks.length === ends.length + 1) {          // anchors: one start per phrase
      const p = ends.filter((e) => e <= i).length, a = p ? ends[p - 1] : 0, z = ends[p] ?? b.text.length;
      const from = b.vo_start + marks[p], to = marks[p + 1] != null ? b.vo_start + marks[p + 1] : b.vo_end;
      return mix(from, to, (i - a) / (z - a));
    }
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
  const start = (frame) => {
    window.VIDEO = { duration: T.duration, fps: T.fps, width: T.width, height: T.height };
    window.seek = (t) => frame(clamp(t, 0, T.duration));
    window.seek(0);
    if (new URLSearchParams(location.search).has('render')) return;
    const fit = () => { document.body.style.zoom = Math.min(innerWidth / T.width, innerHeight / T.height); };
    fit(); addEventListener('resize', fit);
    const begin = performance.now();
    const loop = (now) => { window.seek(((now - begin) / 1000) % T.duration); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  };
  return { start, paper, beat, at, set, rise, words, pop, draw, travel, camera, become, change, gone, mix, colour, seg, rnd, caption, clamp };
})();
