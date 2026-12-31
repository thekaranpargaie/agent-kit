"""From the finished page to the checked video, in one command. Run it again after any change: it does only what the change needs.

    python make.py <project-dir> [--name NAME]       music and frames together, then encode, mix, check
        [--style bright|cinematic]                   the music
        [--music FILE | --no-music]                  the user's own track, or none
        [--range 12,15]                              the picture changed only there: draw only these seconds again
        [--force]                                    do everything again
    python make.py <project-dir> --voice NAME [--rate=...]     record, time and caption: tts.py, fit_beats.py, captions.py
        [--lock SECONDS]                             an exact length

It stops when the plan has no yes, when a step fails, or when the film fails its check. It never says yes for the user.
--style, --name and the music choice are remembered.
"""
import argparse, hashlib, json, re, subprocess, sys, time
from pathlib import Path
from studio import approved, line_text, load

HERE = Path(__file__).parent
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('project')
for flag in ('--name', '--music', '--range', '--voice', '--rate', '--lock', '--modules'):
    ap.add_argument(flag)
ap.add_argument('--style', choices=['bright', 'cinematic'])
ap.add_argument('--no-music', action='store_true')
ap.add_argument('--force', action='store_true')
a = ap.parse_args()
D, st = Path(a.project), load(a.project)


def command(script, *args):
    return ['node' if script.endswith('.mjs') else sys.executable, str(HERE / script), *map(str, args)]


def run(name, cmd):
    began = time.time()
    if subprocess.run(cmd).returncode:
        sys.exit(f'STOPPED at {name}. Fix what it says and run make.py again; what is finished stays finished.')
    print(f'{name}: {time.time() - began:.0f} s\n', flush=True)


if a.voice or a.lock or a.rate:
    if a.voice or a.rate:
        run('voice', command('tts.py', D, *(['--voice', a.voice] if a.voice else []), *([f'--rate={a.rate}'] if a.rate else [])))
    run('times', command('fit_beats.py', D, *(['--lock', a.lock] if a.lock else [])))
    run('captions', command('captions.py', D))
    sys.exit(0)

if not approved(st):
    sys.exit('the user has not said yes to these words (or they changed since). Show them, then: project.py approve <dir> plan')
if st.get('times') == 'estimated':
    sys.exit('the times are still estimates: make.py <dir> --voice NAME first (without a voice: fit_beats.py, captions.py)')

if st.get('voice_on', True):
    spoken = {l['id']: l.get('text') for l in st.get('voice', {}).get('lines', [])}
    old = [l['id'] for l in st['script'] if spoken.get(l['id']) != l['text']]
    if old:
        sys.exit(f'the voice does not say the words of {", ".join(old)} yet: tts.py <dir> --only {",".join(old)}, fit_beats.py, captions.py')
timeline = D / 'timeline.js'
known = json.loads(timeline.read_text(encoding='utf-8').partition('=')[2].strip().rstrip(';')) if timeline.exists() else {}
if [(b['id'], b['start'], b['text']) for b in known.get('beats', [])] != [(b['id'], b['start'], line_text(st, b)) for b in st['beats']] or (st.get('voice_on', True) and st.get('stage') == 'voice'):
    sys.exit('the voice or the words are newer than the times: run fit_beats.py and captions.py, then this again')

memory = D / '.make.json'
done = json.loads(memory.read_text(encoding='utf-8')) if memory.exists() and not a.force else {}
was = json.loads(memory.read_text(encoding='utf-8')).get('choice', {}) if memory.exists() else {}
choice = {'style': a.style or was.get('style', 'bright'), 'name': (a.name or was.get('name') or D.resolve().name).removesuffix('.mp4'),
          'music': str(Path(a.music).resolve()) if a.music else None if a.no_music or a.style else was.get('music'),
          'none': a.no_music or (not a.music and not a.style and was.get('none', not st.get('music_on', True)))}
if choice['name'] == 'silent':
    choice['name'] = 'video'
done['choice'] = choice


def remember():
    memory.write_text(json.dumps(done, indent=1), encoding='utf-8')


def code(*things):
    h = hashlib.sha1()
    for x in things:
        h.update(x.read_bytes() if isinstance(x, Path) and x.exists() else json.dumps(str(x) if isinstance(x, Path) else x, sort_keys=True).encode())
        h.update(b'|')
    return h.hexdigest()[:16]


remember()
MADE = {'frames', 'stills', 'qa', 'vo', 'vo-audition', 'audio', 'ready'}
page = sorted(f for f in D.rglob('*') if f.is_file() and f.relative_to(D).parts[0] not in MADE and not f.name.startswith('.')
              and f.suffix.lower() not in ('.mp4', '.srt', '.md', '.txt') and f.name not in ('video-project.json', 'captions.json', 'sounds.json'))
# a line that only names a sound changes no picture, so moving a click draws nothing again
seen = [re.sub(rb'(?m)^\s*M\.sound\([^\n;]*\);?[ \t\r]*$', b'', f.read_bytes()).hex() if f.suffix == '.html' else f for f in page]
total = round(st['duration'] * st['fps'])
drawn = lambda: len(list((D / 'frames').glob('*.jpg')))
score = D / 'audio' / 'score.wav'
music = None if choice['none'] else Path(choice['music']) if choice['music'] else score
if music and choice['music'] and not music.exists():
    sys.exit(f'no such music: {music}')
modules = ['--modules', a.modules] if a.modules else []
want = {'frames': code(*[str(f.relative_to(D)) for f in page], *seen, total, st['width'], st['height'], (HERE / 'render.mjs').stat().st_size),
        'score': code([(b['start'], b.get('turn')) for b in st['beats']], st['duration'], choice['style'], HERE / 'score.py'),
        'sounds': code(*[f for f in page if f.suffix in ('.html', '.js')])}
need = {'frames': done.get('frames') != want['frames'] or drawn() != total or bool(a.range),
        'score': music == score and (done.get('score') != want['score'] or not score.exists())}
if a.range and drawn() != total:
    sys.exit('--range needs all the frames there already: run make.py without it once')

began, jobs = time.time(), {}
if need['frames']:
    done.pop('frames', None)                              # a stopped render leaves half a folder; it must not count
    remember()
    jobs['frames'] = command('render.mjs', D, *(['--range', a.range] if a.range else []), *modules)
elif done.get('sounds') != want['sounds']:
    jobs['sounds'] = command('render.mjs', D, '--sounds', *modules)
if need['score']:
    jobs['score'] = command('score.py', score, '--project', D, '--style', choice['style'])
crew = {n: subprocess.Popen(c) for n, c in jobs.items()}
failed = [n for n, p in crew.items() if p.wait()]
for n in crew:
    if n not in failed:
        done[n] = want[n]
        if n == 'frames':
            done['sounds'] = want['sounds']
remember()
if failed:
    sys.exit(f'STOPPED at {" and ".join(failed)}. Fix what it says and run make.py again; what is finished stays finished.')
if drawn() != total:
    sys.exit(f'STOPPED: {drawn()} frames, the film needs {total}. Run make.py --force')
print(f'{" and ".join(jobs) or "frames and music: nothing changed"}: {time.time() - began:.0f} s\n', flush=True)

silent, final = D / 'silent.mp4', D / f'{choice["name"]}.mp4'
encoded = code(want['frames'], st['fps'], HERE / 'encode.py')
if need['frames'] or done.get('encode') != encoded or not silent.exists():
    run('encode', command('encode.py', D / 'frames', silent, '--fps', st['fps']))
    done['encode'] = encoded
    remember()
mixed = code(encoded, [(b.get('line'), b.get('vo_start')) for b in st['beats']], st['duration'], *sorted((D / 'vo').glob('*.wav')), choice, music or 'none',
             D / 'sounds.json', HERE / 'mix.py', HERE / 'sounds.py')
if need['frames'] or done.get('mix') != mixed or not final.exists():
    run('mix', command('mix.py', D, '--video', silent, *(['--music', music] if music else []), '--out', final,
                       '--style', 'trailer' if choice['style'] == 'cinematic' else 'explainer'))
    done['mix'] = mixed
    remember()
run('check', command('check.py', D, final))
print(f'{final}: ready in {time.time() - began:.0f} s. Open the sheet, then STOP 2.')
