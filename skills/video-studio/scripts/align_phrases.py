"""Line up the phrases of a narration line with on-screen moments, after a voice change or a re-record.

    python align_phrases.py <project-dir> --line l5 --at 0,3.39,5.52,7.61 [--db -38] [--min 0.12]
    python align_phrases.py <project-dir> --all          # uses video-project.json -> "anchors": {"l5": [...], ...}

Each line's WAV is split at its natural pauses (silencedetect, cut at the middle of each pause). Phrase k is
then placed to start --at[k] seconds after the line starts (relative to the line, not the video). A phrase is
never moved earlier than where it naturally falls, so phrases cannot overlap; only the pauses grow.
The number of anchors must equal the number of phrases found; if not, the script prints what it found and
leaves the line alone (adjust --db/--min, or the anchors).

Keeps the untouched take as vo/<id>.natural.wav (re-running starts from it; tts.py removes it when it records a new take), rewrites vo/<id>.wav and the
line's duration in video-project.json -> voice.lines and vo/timings.json. Run fit_beats.py after it.

Why: the visuals are timed to words (a card on "Rent collected", a tick on "It reads"). A new voice reads
at a different speed, and rebuilding the HTML for that is slower and riskier than moving the phrases.
"""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('project')
ap.add_argument('--line')
ap.add_argument('--at', help='comma list of phrase start offsets in seconds, first is normally 0')
ap.add_argument('--all', action='store_true')
ap.add_argument('--db', type=float, default=-38.0)
ap.add_argument('--min', type=float, default=0.12)
a = ap.parse_args()

proj = Path(a.project)
sf = proj / 'video-project.json'
st = json.loads(sf.read_text(encoding='utf-8'))
if a.all:
    jobs = {k: v for k, v in st.get('anchors', {}).items()}
elif a.line and a.at:
    jobs = {a.line: [float(x) for x in a.at.split(',')]}
    st.setdefault('anchors', {})[a.line] = jobs[a.line]
else:
    sys.exit('give --line and --at, or --all with "anchors" in video-project.json')


def run(args):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-y', *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return r.stderr


def dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


for lid, at in jobs.items():
    wav = proj / 'vo' / f'{lid}.wav'
    nat = proj / 'vo' / f'{lid}.natural.wav'
    if not nat.exists():
        shutil.copy(wav, nat)
    D = dur(nat)
    err = run(['-i', str(nat), '-af', f'silencedetect=n={a.db}dB:d={a.min}', '-f', 'null', '-'])
    s0 = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]
    s1 = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    pauses = [(x, y) for x, y in zip(s0, s1) if 0.05 < x and y < D - 0.05]
    cuts = [0.0] + [(x + y) / 2 for x, y in pauses] + [D]
    starts = [0.0] + [y for _, y in pauses]                     # where each phrase's sound begins
    if len(at) != len(cuts) - 1:
        print(f'{lid}: found {len(cuts) - 1} phrases (pause ends at {[round(y, 2) for _, y in pauses]}), '
              f'got {len(at)} anchors; left unchanged')
        continue
    # shift for phrase k = anchor - natural sound start, never negative and never less than the previous shift
    shifts, prev = [], 0.0
    for k, target in enumerate(at):
        sh = max(prev, target - starts[k], 0.0)
        shifts.append(sh)
        prev = sh
    parts, labels = [], []
    for k in range(len(at)):
        ms = int(round((cuts[k] + shifts[k]) * 1000))
        parts.append(f'[0:a]atrim={cuts[k]:.4f}:{cuts[k + 1]:.4f},asetpts=PTS-STARTPTS,adelay=delays={ms}:all=1[p{k}]')
        labels.append(f'[p{k}]')
    fc = ';'.join(parts) + ';' + ''.join(labels) + f'amix=inputs={len(at)}:normalize=0:duration=longest[o]'
    run(['-i', str(nat), '-filter_complex', fc, '-map', '[o]', '-ac', '1', '-ar', '48000', str(wav)])
    nd = round(dur(wav), 3)
    for l in st.get('voice', {}).get('lines', []):
        if l['id'] == lid:
            l['duration'] = nd
    print(f'{lid}: phrases at {[round(s + h, 2) for s, h in zip(starts, shifts)]} (wanted {at}), {D:.2f}s -> {nd:.2f}s')

sf.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding='utf-8')
tf = proj / 'vo' / 'timings.json'
if tf.exists() and 'voice' in st:
    tf.write_text(json.dumps(st['voice'], indent=2, ensure_ascii=False), encoding='utf-8')
