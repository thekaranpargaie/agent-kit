"""A folder the user can post from. Run it after check.py passed.

    python ready.py <project-dir> [--small MB] [--gif 2,7]

  ready/NAME.mp4            the video
  ready/NAME-small.mp4      for messengers: at most 15 MB, 720 px on the short side
  ready/cover.jpg           the peak at full size (the first frame, if there is no peak)
  ready/subtitles.srt       to upload beside the video
  ready/post.txt            words for the post: write D/post.txt first, only from the approved "facts"
  ready/NAME.gif            --gif from,to: a silent loop of these seconds, for a README or a mail
"""
import argparse, shutil, sys
from pathlib import Path
from studio import ff, load, place_words

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('project')
ap.add_argument('--small', type=float, default=15)
ap.add_argument('--gif')
a = ap.parse_args()
D, st = Path(a.project), load(a.project)
video = st.get('outputs', {}).get('checked')
if not video or not Path(video).exists():
    sys.exit('no checked video yet: run make.py first')
video, out, L = Path(video), D / 'ready', float(st['duration'])
out.mkdir(exist_ok=True)
shutil.copy(video, out / video.name)

short = min(720, st['width'], st['height'])
size = f'scale=-2:{short}' if st['width'] > st['height'] else f'scale={short}:-2'
small = out / f'{video.stem}-small.mp4'
most = int(min(2500, a.small * 8 * 1000 * 0.92 / L - 128))          # kilobits a second that still fit
if most < 200:
    sys.exit(f'{L:.0f} s do not fit into {a.small:g} MB in a quality worth watching. Give more: --small {L * 0.05:.0f}')
ff(['-i', video, '-vf', size + ':flags=lanczos', '-c:v', 'libx264', '-crf', '22', '-maxrate', f'{most}k', '-bufsize', f'{most * 2}k', '-preset', 'slow',
    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', small])

peak, at = st.get('peak') or {}, 0.0
beat = next((b for b in st['beats'] if b['id'] == peak.get('beat')), None)
if beat:
    text = next((l['text'] for l in st['script'] if l['id'] == beat.get('line')), '')
    said = next((l.get('words') for l in st.get('voice', {}).get('lines', []) if l['id'] == beat.get('line')), None)
    i = text.lower().find(peak['word'].lower()) if peak.get('word') else -1
    word = next((s for w, s, e in reversed(place_words(text, said) or []) if w <= i), None) if i >= 0 else None
    at = min(beat['end'] - 0.15, beat['vo_start'] + word + 1 if word is not None else (beat['start'] + beat['end']) / 2)
frame = D / 'frames' / f'{int(at * st["fps"]):05d}.jpg'
if frame.exists():
    shutil.copy(frame, out / 'cover.jpg')
else:
    ff(['-ss', f'{at:.3f}', '-i', video, '-frames:v', '1', '-q:v', '2', out / 'cover.jpg'])

for name, new in (('captions.srt', 'subtitles.srt'), ('post.txt', 'post.txt')):
    if (D / name).exists():
        shutil.copy(D / name, out / new)
if a.gif:
    s, e = map(float, a.gif.split(','))
    if not 0 <= s < e <= L + 0.05:
        sys.exit('--gif needs two seconds of this video, like 2,7')
    ff(['-ss', s, '-t', e - s, '-i', video, '-filter_complex', 'fps=15,scale=min(720\\,iw):-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', out / f'{video.stem}.gif'])
for f in sorted(out.iterdir()):
    print(f'{f}  {f.stat().st_size / 1e6:.1f} MB')
if not (D / 'post.txt').exists():
    print(f'NOTE no words for the post yet: write {D / "post.txt"} from the approved facts, two or three sentences, and run this again')
