"""Shared helpers for the video-studio scripts. Not run on its own."""
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, unicodedata
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, 'reconfigure'):
        _s.reconfigure(encoding='utf-8')          # Hindi and other scripts on a Windows console

KIT = Path.home() / '.video-studio'                 # installed once, used by every video
HEAD = 0.03                                         # silence kept before the first word of a recording
LEAD, TAIL, END_LEAD = 0.2, 0.25, 0.6             # seconds before and after a spoken line; the end card waits longer


def load(proj):
    f = Path(proj) / 'video-project.json'
    if not f.exists():
        sys.exit(f'{f} not found. Start with: python project.py init "{proj}" ...')
    return json.loads(f.read_text(encoding='utf-8'))


def save(proj, st):
    (Path(proj) / 'video-project.json').write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding='utf-8')


def ff(args, tool='ffmpeg'):
    """Run ffmpeg quietly, stop with its own words when it fails, return its log."""
    if not shutil.which(tool):
        sys.exit(f'{tool} is not installed or not on PATH. Ask the user before installing it.')
    r = subprocess.run([tool, '-hide_banner', '-nostats', '-y', *map(str, args)], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if r.returncode:
        sys.exit(r.stderr[-2500:])
    return r.stderr


def seconds(path):
    if not shutil.which('ffprobe'):
        sys.exit('ffprobe is not installed or not on PATH (it comes with ffmpeg).')
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'cannot read {path}: {r.stderr.strip()}')
    return float(r.stdout.strip())


def chrome():
    """The browser that render.mjs will use (Chrome, else Edge), or None."""
    if os.environ.get('CHROME_PATH'):
        return os.environ['CHROME_PATH'] if Path(os.environ['CHROME_PATH']).exists() else None
    for c in json.loads((Path(__file__).parent / 'browsers.json').read_text(encoding='utf-8')):
        c = c.replace('LOCALAPPDATA', os.environ.get('LOCALAPPDATA', '-')).replace('HOME', str(Path.home()))
        if Path(c).exists():
            return c
    return None


def voice_python():
    """The Python that has edge-tts: the kit's own one first, else this one. None when neither has it."""
    own = KIT / 'venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    return str(own) if own.exists() else sys.executable if importlib.util.find_spec('edge_tts') else None


def speak(text, voice, out, rate='+0%', pitch='+0Hz', wait=90):
    """One spoken file from the read-aloud service, and its word times beside it (.jsonl). Returns what went wrong, or None."""
    py = voice_python()
    if not py:
        return 'edge-tts is not installed; run project.py tools'
    try:
        r = subprocess.run([py, str(Path(__file__).parent / 'say.py'), voice, rate, pitch, str(out), str(Path(out).with_suffix('.jsonl'))],
                           input=text, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=wait)
    except subprocess.TimeoutExpired:
        return f'no answer in {wait} s'
    if r.returncode or not Path(out).exists() or not Path(out).stat().st_size:
        return (r.stderr.strip().splitlines() or ['no reason given'])[-1]
    return None


def mark(st):
    """A short code for what the user said yes to: the words, the point, the picture and the facts."""
    said = [[l['id'], l['text'], l.get('speaker')] for l in st.get('script', [])]
    return hashlib.sha1(json.dumps([said, st.get('point'), st.get('picture'), st.get('facts')], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def approved(st):
    """True while the plan is still the one the user said yes to."""
    yes = st.get('approved', {}).get('plan')
    return isinstance(yes, dict) and yes.get('mark') == mark(st)


NUMBER = re.compile(r"[$€£¥₹%]|\d|\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty|"
                    r"sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|billions?|percent|half|twice|double[ds]?|triple[ds]?)\b|"
                    r"प्रतिशत|फ़ीसदी|फीसदी|सौ|हज़ार|हजार|लाख|करोड़", re.I)


def unsourced(st):
    """Lines that state a number while no fact says where it comes from. Claims without a number are not seen here."""
    have = {f.get('line') for f in st.get('facts', []) if f.get('source')}
    return [l for l in st.get('script', []) if NUMBER.search(l['text']) and l['id'] not in have]


def letters(text):
    """Length as the eye counts it: marks that sit on another letter (Hindi matras, accents) are free."""
    return sum(1 for ch in text if unicodedata.category(ch) not in ('Mn', 'Me', 'Cf'))


def words(text):
    return len(re.findall(r'\S+', text))


def reading(text):
    """Seconds an ordinary viewer needs for words on screen."""
    return max(1.5, 0.4 * words(text))


def spoken(marks):
    """Word times of a trimmed recording: [[word, start, end], ...] in seconds. The first word begins where the sound does."""
    f = Path(marks)
    got = [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines() if x.strip()] if f.exists() else []
    got = [w for w in got if w.get('type') == 'WordBoundary']
    return [[w['text'], round((w['offset'] - got[0]['offset']) / 1e7 + HEAD, 3), round((w['offset'] - got[0]['offset'] + w['duration']) / 1e7 + HEAD, 3)] for w in got]


def place_words(text, said):
    """Where each spoken word stands in the text: [[letter, start, end], ...]. None when too few are found, so nobody trusts a bad match."""
    out, pos, low = [], 0, text.lower()
    for word, s, e in said or []:
        i = low.find(word.lower(), pos)
        if 0 <= i <= pos + 40:
            out.append([i, s, e])
            pos = i + len(word)
    return out if said and len(out) >= 0.9 * len(said) else None


def line_text(st, beat):
    return next((l['text'] for l in st.get('script', []) if l['id'] == beat.get('line')), '')


def lay_out(st, dur, lead=LEAD, tail=TAIL, end_lead=END_LEAD):
    """Give every beat its start, end and voice times from the line lengths in `dur` ({line id: seconds}).

    A beat may carry "lead" (picture before the voice) and "hold" (picture after it). Without a voice, a
    line lasts as long as it takes to read. A beat with no line lasts for its hold.
    Beats timed by hand in an older project (start and end, no lead or hold) keep their times and only grow.
    """
    beats, voiced = st['beats'], st.get('voice_on', True)
    by_hand = (st.get('times') is None and all('start' in b and 'end' in b for b in beats)
               and not any('hold' in b or 'lead' in b for b in beats))
    t = beats[0].get('start', 0.0) if by_hand else 0.0
    for i, b in enumerate(beats):
        last = i == len(beats) - 1
        d = dur.get(b.get('line'), 0.0)
        ld = b.get('lead', end_lead if last and voiced else lead)
        if by_hand and 'vo_start' in b:
            ld = b['vo_start'] - b['start']
        need = ld + d + tail + b.get('hold', 0.0) if b.get('line') else b.get('hold', 1.5)
        size = max(need, b['end'] - b['start']) if by_hand else need
        b['start'], b['end'] = round(t, 3), round(t + size, 3)
        b.pop('vo_start', None), b.pop('vo_end', None)
        if b.get('line'):
            b['vo_start'], b['vo_end'] = round(t + ld, 3), round(t + ld + d, 3)
        t += size
    st['duration'] = round(t, 3)
    if not by_hand:
        st.setdefault('times', 'estimated')


def table(st):
    print(f'{"beat":6}{"start":>7}{"end":>7}{"quiet":>7}  line')
    for b in st['beats']:
        quiet = (b['end'] - b['start']) - (b.get('vo_end', b['start']) - b.get('vo_start', b['start']))
        print(f'{b["id"]:6}{b["start"]:7.2f}{b["end"]:7.2f}{quiet:7.2f}  {line_text(st, b)[:70]}')


def rhythm(st):
    """Warnings about flat timing. A video where every pause is the same feels like a slide show."""
    out, beats = [], st['beats']
    after = [b['end'] - b['vo_end'] for b in beats[:-1] if 'vo_end' in b]
    if st['duration'] > 20 and st.get('voice_on', True) and not any(g >= 1.5 for g in after):
        out.append('no picture gets 1.5 s without speech; give "hold" to the one that matters most')
    if len(after) >= 5:
        mid = sorted(after)[len(after) // 2]
        if sum(abs(g - mid) < 0.06 for g in after) / len(after) > 0.8:
            out.append('nearly every pause is the same length; vary "lead" and "hold" with the meaning')
    out += [f'{b["id"]} lasts {b["end"] - b["start"]:.1f} s: the main picture must change inside it' for b in beats if b['end'] - b['start'] > 8]
    return out


def write_timeline(proj, st):
    """timeline.js: the page reads its times from here, so nothing is copied by hand."""
    if st.pop('anchors', None):
        print('NOTE this older project had "anchors". The real word times replace them: record again (tts.py), or M.at() estimates')
    proj = Path(proj)
    cap = proj / 'captions.json'
    said = {l['id']: l.get('words') for l in st.get('voice', {}).get('lines', [])} if st.get('times') == 'recorded' else {}
    beats = []
    for b in st['beats']:
        text = line_text(st, b)
        one = {**{k: b[k] for k in ('id', 'start', 'end', 'vo_start', 'vo_end', 'line') if k in b}, 'text': text}
        marks = place_words(text, said.get(b.get('line')))
        if marks:
            one['words'] = [[i, round(b['vo_start'] + s, 3), round(b['vo_start'] + e, 3)] for i, s, e in marks]
        beats.append(one)
    data = {'duration': st['duration'], 'fps': st['fps'], 'width': st['width'], 'height': st['height'], 'lang': st.get('lang', 'en'), 'beats': beats,
            'captions': json.loads(cap.read_text(encoding='utf-8')) if cap.exists() else []}
    (proj / 'timeline.js').write_text('window.TIMELINE = ' + json.dumps(data, ensure_ascii=False) + ';\n', encoding='utf-8')


def sheets(pictures, out_dir, name, wide):
    """Tile pictures at phone width (390 px) into sheets small enough to be read without shrinking."""
    out_dir = Path(out_dir)
    seq = out_dir / f'.{name}'
    shutil.rmtree(seq, ignore_errors=True)
    seq.mkdir(parents=True)
    for old in out_dir.glob(f'{name}-*.jpg'):
        old.unlink()
    for i, p in enumerate(pictures):
        shutil.copy(p, seq / f'{i:03d}.jpg')
    rows = min({'wide': 7, 'square': 3, 'tall': 2}[wide], -(-len(pictures) // 4))
    ff(['-v', 'error', '-i', seq / '%03d.jpg', '-vf', f'scale=390:-2,tile=4x{rows}:padding=2', out_dir / f'{name}-%d.jpg'])
    shutil.rmtree(seq, ignore_errors=True)
    return sorted(out_dir.glob(f'{name}-*.jpg'))


def shape(st):
    r = st['width'] / st['height']
    return 'wide' if r > 1.2 else 'square' if r > 0.7 else 'tall'
