"""Subtitles from the times the project already has. Run it after fit_beats.py.

    python captions.py <project-dir>

Writes captions.srt (upload it with the video) and captions.json (and adds it to timeline.js, so the page can draw
them with M.caption(t)). Long lines are split at sentence ends, then commas, then words: at most 2 lines of 42
letters, 0.83 to 7 seconds. The splits snap to real pauses in the voice. With two or more speakers, every spoken
line starts with the name. A script line may have its own "caption" text, for example Hindi in another script.
"""
import argparse, json, re, textwrap
from pathlib import Path
from studio import ff, letters, load, save, write_timeline

WIDE, LINES, SHORT, LONG = 42, 2, 0.83, 7.0
FAST = {'hi': 22}                                    # letters a second, 20 for the rest

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('project')
a = ap.parse_args()
proj, st = Path(a.project), load(a.project)
names = [l['speaker'] for l in st['script'] if l.get('speaker')]
many = len(set(names)) > 1


def lines_of(text):
    """The text on 1 or 2 lines of about equal length, broken after a comma or full stop when that is near."""
    if letters(text) <= WIDE:
        return [text]
    best = None
    for m in re.finditer(r'\s+', text):
        two = [text[:m.start()], text[m.end():]]
        worst = max(map(letters, two))
        cost = worst + (100 if worst > WIDE else 0) - (12 if two[0][-1] in '.,;:!?।' else 0)
        if best is None or cost < best[0]:
            best = (cost, two)
    return best[1] if best else [text]


def fits(text):
    two = lines_of(text)
    return len(two) <= LINES and max(map(letters, two)) <= WIDE


def split(text):
    if fits(text):
        return [text]
    for marks in (r'(?<=[.!?।…])\s+', r'(?<=[,;:])\s+|\s+(?=[-–—]\s)'):
        parts = [p for p in re.split(marks, text) if p]
        if len(parts) > 1:                           # join neighbours again while they fit
            out = []
            for p in (q for part in parts for q in split(part)):
                if out and fits(out[-1] + ' ' + p):
                    out[-1] += ' ' + p
                else:
                    out.append(p)
            return out
    ws = text.split()
    if len(ws) < 2:
        return [text]
    half = min(range(1, len(ws)), key=lambda i: abs(letters(' '.join(ws[:i])) - letters(text) / 2))
    return split(' '.join(ws[:half])) + split(' '.join(ws[half:]))


def pauses(wav):
    log = ff(['-i', wav, '-af', 'silencedetect=n=-38dB:d=0.12', '-f', 'null', '-'])
    return [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]


files = {l['id']: proj / l['file'] for l in st.get('voice', {}).get('lines', []) if l.get('file')}
script = {l['id']: l for l in st['script']}
out, warn = [], []
for b in st['beats']:
    if not b.get('line'):
        continue
    ln = script[b['line']]
    text = re.sub(r'\s+', ' ', ln.get('caption') or ln['text']).strip()
    if many and ln.get('speaker'):
        text = f'{ln["speaker"]}: {text}'
    parts, s, e = split(text), b['vo_start'], b['vo_end']
    total, cuts, done = sum(map(letters, parts)), [s], 0
    stops = [s + p for p in pauses(files[b['line']])] if len(parts) > 1 and b['line'] in files else []
    for p in parts[:-1]:
        done += letters(p)
        guess = s + (e - s) * done / total
        near = min(stops, key=lambda x: abs(x - guess), default=None)
        cut = near if near is not None and abs(near - guess) < 0.7 and near > cuts[-1] + 0.4 else guess
        cuts.append(max(cut, cuts[-1] + 0.4))
    cuts.append(max(e, cuts[-1] + 0.4))
    for i, p in enumerate(parts):
        out.append({'start': cuts[i], 'end': cuts[i + 1], 'lines': lines_of(p), 'line': b['line'], 'speaker': ln.get('speaker')})
for c, after in zip(out, out[1:] + [None]):          # short ones may stay longer, up to the next one
    room = (after['start'] - 0.07 if after else st['duration']) - c['start']
    c['end'] = c['start'] + max(min(c['end'] - c['start'], room), min(SHORT, room))
    c['start'], c['end'] = round(c['start'], 3), round(c['end'], 3)
    span, size = c['end'] - c['start'], sum(map(letters, c['lines']))
    if size / span > FAST.get(st.get('lang'), 20):
        warn.append(f'{c["line"]} at {c["start"]:.1f} s: {size / span:.0f} letters a second is fast to read')
    if span > LONG:
        warn.append(f'{c["line"]} at {c["start"]:.1f} s stays {span:.1f} s')


def stamp(t):
    ms = round(t * 1000)
    return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'


srt = '\n'.join(f'{i}\n{stamp(c["start"])} --> {stamp(c["end"])}\n' + '\n'.join(c['lines']) + '\n' for i, c in enumerate(out, 1))
(proj / 'captions.srt').write_text(srt, encoding='utf-8')
(proj / 'captions.json').write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
st.setdefault('outputs', {})['captions'] = 'captions.srt'
if st.get('times') != 'estimated':
    st['stage'] = 'build'
save(proj, st)
write_timeline(proj, st)
print(f'{len(out)} captions in captions.srt; timeline.js updated')
for w in warn:
    print('WARN', w)
