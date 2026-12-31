"""Fit the beats to the real voice, and write timeline.js for the page.

    python fit_beats.py <project-dir> [--lead 0.2] [--tail 0.25] [--end-lead 0.6] [--lock SECONDS]

Each beat lasts lead + line + tail + hold. "lead" and "hold" may be set per beat in video-project.json; that is
where the rhythm comes from. The last beat waits longer before it speaks, so the music's last hit lands first.
Without a voice, a line lasts as long as it takes to read.
--lock keeps an exact length: spare time goes to the beats that already hold, else to the last one. If the lines
do not fit, it stops: cut words, not the pauses.
"""
import argparse, sys
from studio import END_LEAD, LEAD, TAIL, lay_out, load, reading, rhythm, save, table, write_timeline

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('project')
ap.add_argument('--lead', type=float, default=LEAD)
ap.add_argument('--tail', type=float, default=TAIL)
ap.add_argument('--end-lead', type=float, default=END_LEAD)
ap.add_argument('--lock', type=float)
a = ap.parse_args()

st = load(a.project)
if not st.get('beats'):
    sys.exit('video-project.json has no "beats"')
if st.get('voice_on', True):
    dur = {l['id']: l['duration'] for l in st.get('voice', {}).get('lines', [])}
    missing = [b['line'] for b in st['beats'] if b.get('line') and b['line'] not in dur]
    if missing:
        sys.exit(f'no recording for lines {missing}; run tts.py first')
    now = {l['id']: l['text'] for l in st['script']}
    stale = [l['id'] for l in st['voice']['lines'] if l['id'] in now and l.get('text', now[l['id']]) != now[l['id']]]
    if stale:
        sys.exit(f'the words of {stale} changed after the recording; run tts.py --only {",".join(stale)} first')
else:
    dur = {l['id']: reading(l['text']) for l in st['script']}

before, planned = st.get('duration'), st.get('times') == 'estimated'
lay_out(st, dur, a.lead, a.tail, a.end_lead)
if a.lock:
    spare = a.lock - st['duration']
    if spare < -0.005:
        sys.exit(f'{-spare:.2f} s too long for {a.lock:g} s; cut words in the script, or shorten a hold on purpose')
    held = [b['id'] for b in st['beats'] if b.get('hold')] or [st['beats'][-1]['id']]
    t = 0.0
    for b in st['beats']:
        size = b['end'] - b['start'] + (spare / len(held) if b['id'] in held else 0)
        shift = t - b['start']
        b['start'], b['end'] = round(t, 3), round(t + size, 3)
        if b.get('line'):
            b['vo_start'], b['vo_end'] = round(b['vo_start'] + shift, 3), round(b['vo_end'] + shift, 3)
        t += size
    st['duration'] = st['beats'][-1]['end'] = round(a.lock, 3)
if 'times' in st:
    st['times'] = 'recorded' if st.get('voice_on', True) else 'reading time'
save(a.project, st)
write_timeline(a.project, st)
table(st)
print(f'{st["duration"]:.2f} s; timeline.js written')
if planned and before and abs(st['duration'] - before) > 0.1 * before:
    print(f'NOTE the plan said {before:.1f} s. Tell the user.')
if st.get('target') and abs(st['duration'] - st['target']) > 0.1 * st['target']:
    print(f'ASK THE USER before you build: {st["duration"]:.1f} s, they wanted {st["target"]:g} s. Fine for them? Set "target" to it. If not, change words or "hold".')
for w in rhythm(st):
    print('WARN', w)
