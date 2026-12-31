"""Record one WAV per line with edge-tts, trim the silence, measure it, and keep the time of every word.

    python tts.py <project-dir> --audition [--voices a,b] [--rate=-10%]     the longest line in each voice, in vo-audition/,
                                                      with the length the whole video would have; the project keeps the speed
    python tts.py <project-dir> --voice en-US-EmmaNeural [--rate=-10%]   records at the speed they heard, unless you give one
                                [--pitch=+0Hz] [--style explainer|trailer]
    python tts.py <project-dir> --only l3,l5          record these again, in the voice they already had

Two or more speakers: "speakers": {"A": {"voice": "...", "rate": "-4%"}, "B": {...}} in video-project.json, and
"speaker" on each script line.
    python tts.py <project-dir> --list hi              every voice for a language

Styles. explainer (default): natural pitch, close to normal speed. trailer: slow, lower and deepened, for cinematic
openings only; under a friendly explainer it sounds heavy.

The words of the script go to Microsoft's free read-aloud service. Nothing else leaves this computer.
"""
import argparse, copy, json, re, subprocess, sys
from pathlib import Path
from studio import HEAD, approved, ff, lay_out, load, save, seconds, speak as service, spoken, voice_python, words

argv, i = [], 1
while i < len(sys.argv):                       # accept "--rate -10%" as well as "--rate=-10%"
    if sys.argv[i] in ('--rate', '--pitch') and i + 1 < len(sys.argv):
        argv.append(f'{sys.argv[i]}={sys.argv[i + 1]}')
        i += 2
    else:
        argv.append(sys.argv[i])
        i += 1
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('project')
ap.add_argument('--style', choices=['explainer', 'trailer'])
for flag in ('--voice', '--rate', '--pitch', '--only', '--voices', '--list'):
    ap.add_argument(flag)
ap.add_argument('--audition', nargs='?', const='')
a = ap.parse_args(argv)

STYLES = {'explainer': {'voice': 'en-US-AndrewNeural', 'rate': '-4%', 'pitch': '+0Hz'},
          'trailer': {'voice': 'en-US-ChristopherNeural', 'rate': '-14%', 'pitch': '-12Hz'}}
SAMPLES = {'en': 'en-US-AndrewNeural,en-US-EmmaNeural', 'hi': 'hi-IN-SwaraNeural,hi-IN-MadhurNeural'}
TRIM = (f'silenceremove=start_periods=1:start_threshold=-50dB:start_silence={HEAD},areverse,'
        'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,areverse')
DEEPEN = ',asetrate=24000*0.93,aresample=48000,atempo=1.0752'
KEYS = ('voice', 'rate', 'pitch')


def speak(text, voice, rate, pitch, out):
    why = service(text, voice, out, rate, pitch)
    if why:
        sys.exit(f'the voice service failed ({voice}): {why}\nDo not switch to another voice by yourself. Run project.py tools, then let the user choose.')


def trimmed(mp3, wav, deep=False):
    ff(['-v', 'error', '-i', mp3, '-af', 'aresample=24000,' + TRIM + (DEEPEN if deep else '') + ',aresample=48000', '-ac', '1', '-ar', '48000', wav])
    return seconds(wav)


def on_the_sound(marks, wav):
    """The service's times drift by up to a tenth of a second. Where a word follows a real pause, the recording knows better."""
    log = ff(['-i', wav, '-af', 'silencedetect=n=-40dB:d=0.2', '-f', 'null', '-'])
    begins = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    off = [min((b - m[1] for b in begins), key=abs) for p, m in zip(marks, marks[1:]) if begins and m[1] - p[2] > 0.15]
    off = sorted(x for x in off if abs(x) < 0.25)
    shift = off[len(off) // 2] if off else 0.0
    return [[w, round(max(0.0, s + shift), 3), round(e + shift, 3)] for w, s, e in marks]


proj, st = Path(a.project), load(a.project)
lang = st.get('lang', 'en')
if a.list:
    r = subprocess.run([voice_python() or sys.exit('run project.py tools first'), '-m', 'edge_tts', '--list-voices'], capture_output=True, text=True, encoding='utf-8')
    print('\n'.join(l for l in r.stdout.splitlines() if l.lower().startswith(a.list.lower() + '-')) or f'no voice for "{a.list}"')
    sys.exit(0)
if a.audition is not None:
    line = a.audition or max((l['text'] for l in st.get('script', [])), key=words, default='')
    if not line:
        sys.exit('write the script first, or give a line: --audition "..."')
    names = [v.strip() for v in (a.voices or SAMPLES.get(lang, '')).split(',') if v.strip()]
    if not names:
        sys.exit(f'name the voices for "{lang}" with --voices; see them with --list {lang}')
    folder = proj / 'vo-audition'
    folder.mkdir(exist_ok=True)
    base = STYLES[a.style or 'explainer']
    heard = {}
    for v in names:
        rate, mp3 = a.rate or base['rate'], folder / f'{v}.mp3'
        speak(line, v, rate, a.pitch or base['pitch'], mp3)
        wpm = words(line) / trimmed(mp3, folder / f'.{v}.wav', a.style == 'trailer') * 60
        (folder / f'.{v}.wav').unlink()
        heard[v] = {'rate': rate, 'pitch': a.pitch or base['pitch'], 'wpm': round(wpm)}
        total = ''
        if st.get('script') and st.get('beats'):
            plan = copy.deepcopy(st)
            plan['times'] = 'estimated'
            lay_out(plan, {l['id']: words(l['text']) / wpm * 60 for l in st['script']})
            total = f', the whole video about {plan["duration"]:.0f} s' + (f' (asked for {st["target"]:g})' if st.get('target') else '')
        print(f'{mp3}: {wpm:.0f} words a minute while speaking{total}')
    st['auditions'] = {**st.get('auditions', {}), **heard}
    st['heard'] = heard[names[0]]
    save(proj, st)
    print('The numbers inform, the ear decides. After they pick: tts.py --voice NAME records at the speed they heard.')
    sys.exit(0)

lines = st.get('script') or []
if not lines:
    sys.exit('video-project.json has no "script" lines')
only = set(a.only.split(',')) if a.only else None
if only and only - {l['id'] for l in lines}:
    sys.exit(f'no such line: {sorted(only - {l["id"] for l in lines})}')
if not approved(st):
    sys.exit('the user has not said yes to these words (or they changed since). Show them, then: project.py approve <dir> plan')
old, speakers = st.get('voice') or {}, st.get('speakers') or {}
had = {l['id']: l for l in old.get('lines', [])}
unknown = {l['speaker'] for l in lines if l.get('speaker')} - set(speakers) if speakers else set()
if unknown:
    sys.exit(f'no voice given for speaker {sorted(unknown)} in "speakers"')
style = a.style or old.get('style') or 'explainer'
# what the project uses: a new choice, else what it used before, else the style's own voice
heard = st.get('auditions', {}).get(a.voice or '', {})       # a voice they picked keeps the speed they heard
base = {k: getattr(a, k) or heard.get(k) or (None if a.style else old.get(k)) or STYLES[style][k] for k in KEYS}
if lang != 'en' and not (a.voice or old.get('voice') or speakers):
    sys.exit(f'choose a voice for "{lang}" first: --audition, then --voice')
vo = proj / 'vo'
vo.mkdir(exist_ok=True)
out = []
for ln in lines:
    lid, who, prev = ln['id'], speakers.get(ln.get('speaker'), {}), had.get(ln['id'], {})
    wav = vo / f'{lid}.wav'
    if only is None or lid in only or not wav.exists():
        use = {k: getattr(a, k) or who.get(k) or prev.get(k) or base[k] for k in KEYS} if only else {k: who.get(k) or base[k] for k in KEYS}
        speak(ln['text'], use['voice'], use['rate'], use['pitch'], vo / f'{lid}.mp3')
        trimmed(vo / f'{lid}.mp3', wav, style == 'trailer')
    else:
        use = {k: prev.get(k) or base[k] for k in KEYS}
        if prev.get('text', ln['text']) != ln['text']:
            sys.exit(f'{lid}: the words changed but the recording did not. Add it: --only {",".join(sorted(only | {lid}))}')
    dur = round(seconds(wav), 3)
    marks = spoken(vo / f'{lid}.jsonl')
    marks = on_the_sound(marks, wav)
    if marks and (marks[-1][1] > dur - 0.05 or abs(marks[-1][2] - (dur - 0.06)) > 0.4):        # the last word ends about where the sound does; soft endings fade early
        print(f'NOTE {lid}: its word times are {marks[-1][2] - dur + 0.06:+.2f} s off the sound, so they are not used')
        marks = []
    out.append({'id': lid, 'text': ln['text'], 'file': f'vo/{lid}.wav', 'duration': dur, **use, 'words': marks})
    if not marks and not ((vo / f'{lid}.jsonl').exists() and (vo / f'{lid}.jsonl').stat().st_size):
        print(f'NOTE {lid}: no word times came back, so M.at() estimates. An update of edge-tts brings them: project.py tools <dir> --install, after a yes')
    print(f'{lid:5}{dur:7.2f} s  {len(ln["text"].split()) / dur * 60:4.0f} words a minute  {ln["text"][:70]}')
print(f'{sum(words(l["text"]) for l in out) / sum(l["duration"] for l in out) * 60:.0f} words a minute while speaking, pauses not counted')
main = {k: old.get(k) or base[k] for k in KEYS} if only else base      # a redo of some lines does not change the project's voice
st['voice'] = {'style': style, **main, 'lines': out}
st['stage'] = 'voice'
save(proj, st)
(vo / 'timings.json').write_text(json.dumps(st['voice'], indent=2, ensure_ascii=False), encoding='utf-8')
print('next: fit_beats.py, captions.py')
