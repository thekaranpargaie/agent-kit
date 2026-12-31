"""The project file, the script check and the tool check.

    python project.py init <dir> --type launch|explainer|number|demo|mood|ident --place youtube|shorts|reels|linkedin|site
                      [--size WxH] [--fps 30] [--voice on|off] [--music on|off] [--lang en] [--target SECONDS] [--brief "..."]
    python project.py tools <dir>                    what is missing on this computer; also says one word with the voice service
    python project.py tools <dir> --install          after the user's yes: edge-tts and puppeteer-core, once, in ~/.video-studio
    python project.py script-check <dir>             times, when the point lands, lines that are too full, numbers without a source
    python project.py approve <dir> plan|final       remember the user's yes; changing the words afterwards ends it
    python project.py show <dir>                     what is done and what comes next

What goes into video-project.json before script-check:
    "point":  {"text": "one sentence, 12 words at most", "line": "l3"}
    "facts":  [{"line": "l2", "says": "$20", "source": "the user"}]      one for every number, name or claim; made-up samples:
                                                                         "source": "illustrative", and say so on screen
    "peak":   {"beat": "b4", "word": "knocks", "shows": "what can be seen now that could not before"}
    "look":   {"palette": "... because ...", "type": "...", "words": "where they live", "motion": "how things move"}   from the subject
    "palest": "b5"                                                       the beat with the lightest picture behind words
    "script": [{"id": "l1", "text": "...", "speaker": "A"}]              speaker only when there are two or more
    "beats":  [{"id": "b1", "line": "l1", "show": "what the picture does", "lead": 0.2, "hold": 1.5}]   lead and hold optional
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from datetime import datetime
from pathlib import Path
from studio import KIT, approved, chrome, lay_out, load, mark, reading, rhythm, save, speak, table, unsourced, voice_python, words, write_timeline

NEXT = {'plan': 'the plan and stop 1', 'voice': 'record the voice: make.py --voice NAME', 'build': 'index.html, render.mjs --look, then make.py',
        'check': 'check.py, then stop 2', 'done': 'nothing, the user said yes'}
NO_SPACES = {'ja': 'Japanese', 'zh': 'Chinese', 'th': 'Thai', 'lo': 'Lao', 'km': 'Khmer', 'my': 'Burmese'}      # words are counted by spaces
HELLO = {'hi': ('hi-IN-SwaraNeural', 'नमस्ते'), 'en': ('en-US-EmmaNeural', 'Hello')}
HERE = Path(__file__).parent
PLACES = json.loads((HERE / 'places.json').read_text(encoding='utf-8'))
# latest moment for the main point: share of the length, and seconds
POINT = {'launch': (0.25, 8), 'explainer': (0.20, 20), 'number': (0.20, 5), 'demo': (0.20, 8)}
WPM = {'en': 175, 'hi': 165}                        # words a minute while speaking, until a voice has been heard

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('cmd', choices=['init', 'tools', 'script-check', 'approve', 'show'])
ap.add_argument('dir')
ap.add_argument('value', nargs='?')
ap.add_argument('--type', default='explainer', choices=['launch', 'explainer', 'number', 'demo', 'mood', 'ident'])
ap.add_argument('--place', default='youtube', choices=[k for k in PLACES if k != 'checked'])
ap.add_argument('--size')
ap.add_argument('--fps', type=int, default=30)
ap.add_argument('--voice', default='on', choices=['on', 'off'])
ap.add_argument('--music', default='on', choices=['on', 'off'])
ap.add_argument('--lang', default='en')
ap.add_argument('--target', type=float)
ap.add_argument('--brief', default='')
ap.add_argument('--wpm', type=float)
ap.add_argument('--modules')
ap.add_argument('--install', action='store_true')
a = ap.parse_args()
d = Path(a.dir)

if a.cmd == 'init':
    if (d / 'video-project.json').exists():
        sys.exit(f'{d} already holds a project; use "show" and go on from its stage')
    place = PLACES[a.place]
    try:
        w, h = map(int, (a.size or place['size']).lower().split('x'))
    except ValueError:
        sys.exit('--size must look like 1920x1080')
    if w % 2 or h % 2:
        sys.exit('width and height must be even numbers')
    if not 1 <= a.fps <= 120 or min(w, h) < 200 or (a.target is not None and not 1 <= a.target <= 1800):
        sys.exit('that cannot be a video: fps 1 to 120, at least 200 px, 1 to 1800 seconds')
    if a.lang.split('-')[0].lower() in NO_SPACES:
        sys.exit(f'{NO_SPACES[a.lang.split("-")[0].lower()]} is written without spaces, so lines and captions would be timed wrongly. '
                 'Offer the user another language, or a video without voice whose few words you time by hand with "hold"')
    d.mkdir(parents=True, exist_ok=True)
    save(d, {'brief': a.brief, 'type': a.type, 'place': a.place, 'width': w, 'height': h, 'fps': a.fps, 'lang': a.lang,
             'text_min': place['text_min'], 'text_story': 70 if w > h else 40,
             'voice_on': a.voice == 'on', 'music_on': a.music == 'on', 'target': a.target, 'stage': 'plan', 'approved': {},
             'duration': None, 'point': {}, 'picture': '', 'look': {}, 'facts': [], 'peak': {}, 'palest': '', 'script': [], 'beats': [], 'voice': {}, 'outputs': {}})
    shutil.copy(HERE / 'motion.js', d / 'motion.js')
    if not (d / 'index.html').exists():
        shutil.copy(HERE / 'starter.html', d / 'index.html')
    print(f'created {d / "video-project.json"} ({w}x{h}, {a.place}); motion.js and a starter index.html are beside it')
    if place.get('note'):
        print('note:', place['note'])

elif a.cmd == 'tools':
    st = load(d) if (d / 'video-project.json').exists() else {}
    missing = [f'{t}: needed for sound and the final file' for t in ('ffmpeg', 'ffprobe') if not shutil.which(t)]
    if not shutil.which('node'):
        missing.append('node: draws the frames')
    if not chrome():
        missing.append('Chrome or Edge: draws the frames (if it is installed somewhere else, set CHROME_PATH)')
    if a.install:
        KIT.mkdir(exist_ok=True)
        jobs = [([shutil.which('npm') or 'npm', 'install', '--prefix', str(KIT), '--no-audit', '--no-fund', 'puppeteer-core'], 'puppeteer-core')]
        if st.get('voice_on', True):
            own = KIT / 'venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            jobs += [] if own.exists() else [([sys.executable, '-m', 'venv', str(KIT / 'venv')], 'a Python folder of its own')]
            jobs += [([str(own), '-m', 'pip', 'install', '--quiet', '--upgrade', 'edge-tts'], 'edge-tts')]
        for cmd, what in jobs:
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
                why = (r.stderr.strip() or r.stdout.strip())[-600:] if r.returncode else ''
            except OSError as e:
                why = str(e)
            print(f'{what}: ' + (f'FAILED\n{why}' if why else f'ready in {KIT}'))
    kit = []
    if st.get('voice_on', True) and not voice_python():
        kit.append('edge-tts: a free helper that records the voice')
    if not any((Path(p) / 'node_modules' / 'puppeteer-core').exists() for p in (a.modules or d, d, KIT)):
        kit.append('puppeteer-core: a free helper that draws the pictures')
    if missing or kit:
        print('MISSING. Ask the user once, for all of it, in plain words (what for, free, only on this computer):')
        print('\n'.join('  ' + m for m in missing + kit))
        if kit:
            print('After the yes: project.py tools <dir> --install puts the helpers into', KIT, 'for this and every later video.')
        sys.exit(1)
    if st.get('voice_on', True):
        voice, word = HELLO.get(st.get('lang', 'en').split('-')[0], HELLO['en'])
        with tempfile.TemporaryDirectory() as tmp:
            why = speak(word, voice, Path(tmp) / 'hello.mp3', wait=25)
        if why:
            print(f'THE VOICE DOES NOT WORK HERE NOW: {why}\n  1. Ask, then update it: project.py tools <dir> --install\n'
                  '  2. Still not? Let the user choose: words on screen without a voice, or wait. Never change the voice silently.')
            sys.exit(1)
    print('all tools found' + (', and the voice answered' if st.get('voice_on', True) else ''))

elif a.cmd == 'script-check':
    st = load(d)
    if not st['beats'] or (st['voice_on'] and not st['script']):
        sys.exit('write "beats" (and "script", unless nothing is said or read) into video-project.json first')
    ids = [l['id'] for l in st['script']]
    used = [b['line'] for b in st['beats'] if b.get('line')]
    if set(ids) != set(used) or len(set(ids)) != len(ids) or len(set(used)) != len(used):
        sys.exit(f'every line needs exactly one beat. Unknown: {sorted(set(used) - set(ids))}, without a beat: {sorted(set(ids) - set(used))}, or an id is used twice')
    pace = (a.wpm or st.get('heard', {}).get('wpm') or WPM.get(st.get('lang', 'en'), 165)) / 60
    real = {l['id']: l['duration'] for l in st.get('voice', {}).get('lines', []) if any(l['id'] == n['id'] and l.get('text') == n['text'] for n in st['script'])}
    recorded = st['voice_on'] and set(ids) <= set(real) and st.get('times') == 'recorded' and all('start' in b for b in st['beats'])
    if not recorded:                                # recorded times are never replaced by estimates
        st['times'] = 'estimated'
        lay_out(st, {l['id']: real.get(l['id'], words(l['text']) / pace) if st['voice_on'] else reading(l['text']) for l in st['script']})
        save(d, st)
        write_timeline(d, st)
    table(st)
    total, warn = st['duration'], []
    print(f'about {total:.1f} s' + (f', asked for {st["target"]:g} s' if st.get('target') else '') + (' (the recorded times)' if recorded else
          f' (estimate at {pace * 60:.0f} words a minute' + (', the voice they heard)' if st.get('heard') else '; the voice sample makes it exact)') if st['voice_on'] else ' (reading time)'))
    if not st.get('target'):
        warn.append('no length was agreed: state one to the user and set "target"')
    for l in unsourced(st):
        warn.append(f'WHO SAID THIS? {l["id"]}: "{l["text"][:70]}" states a number. Add a fact with its source, or take it out')
    if not st.get('peak', {}).get('beat') and st['type'] != 'ident':
        warn.append('no "peak": name the beat where the most important thing becomes visible, and what is seen there')
    gone = [k for k in ('palette', 'type', 'words', 'motion') if not (st.get('look') or {}).get(k)]
    if gone:
        warn.append(f'"look" does not say {", ".join(gone)}. Choose from the subject, with the reason: without a choice every film gets the same face')
    if st.get('target') and abs(total - st['target']) > 0.1 * st['target']:
        warn.append(f'{total - st["target"]:+.1f} s against the asked length: cut or add words before you touch the pauses')
    p = st.get('point') or {}
    at = next((b['vo_start'] for b in st['beats'] if b.get('line') and b['line'] == p.get('line')), None)
    if st['type'] in POINT:
        if at is None or not p.get('text'):
            warn.append('no "point": write it in one sentence and name the line that says it')
        else:
            share, most = POINT[st['type']]
            limit = max(3.0, min(share * total, most))
            print(f'the point lands at {at:.1f} s: {p["text"]}')
            if at > limit:
                warn.append(f'the point comes late: {at:.1f} s, aim for {limit:.1f} s')
            if words(p['text']) > 12:
                warn.append('the point is longer than 12 words')
    warn += [f'{l["id"]} has {words(l["text"])} words: split it or cut it' for l in st['script'] if words(l['text']) > 20]
    warn += [f'{b["id"]} has no "show": say what the picture does' for b in st['beats'] if not b.get('show')]
    place = PLACES.get(st.get('place'), {})
    if place.get('max_seconds') and total > place['max_seconds']:
        warn.append(f'{st["place"]}: over {place["max_seconds"]} s, {place["max_note"]}')
    warn += rhythm(st)
    print('\n'.join('WARN ' + w for w in warn) if warn else 'no warnings')
    print('A number is all this can see. Claims without one ("the best", "every morning") you must add to "facts" yourself.')

elif a.cmd == 'approve':
    if a.value not in ('plan', 'final'):
        sys.exit('approve what: plan or final')
    st = load(d)
    now = datetime.now().isoformat(timespec='seconds')
    if a.value == 'plan':
        if not st.get('beats') or (st['voice_on'] and not any(l['text'].strip() for l in st.get('script', []))):
            sys.exit('there is no script yet, so there is nothing to say yes to')
        if unsourced(st):
            sys.exit('not approved, a number has no source: ' + ', '.join(l['id'] for l in unsourced(st)) + '. Ask the user, add it to "facts", or take it out')
        if not (d / 'stills' / 'draft-1.jpg').exists() and st['type'] != 'ident':
            sys.exit('not approved: the user has not seen a picture yet. Run render.mjs --draft and show it')
        same = approved(st)
        st.setdefault('approved', {})['plan'] = {'at': now, 'mark': mark(st)}
        if not same or st.get('stage') == 'plan':
            st['stage'] = 'voice'
    else:
        if not st.get('outputs', {}).get('checked'):
            sys.exit('not approved: check.py has not passed for this video yet')
        st.setdefault('approved', {})['final'] = {'at': now}
        st['stage'] = 'done'
    save(d, st)
    print(a.value, 'approved. Next:', NEXT[st['stage']])

else:
    st = load(d)
    print(f'{st.get("type")} for {st.get("place", "?")}, {st["width"]}x{st["height"]}, {st.get("duration")} s ({st.get("times", "timed by hand")})')
    if st.get('approved', {}).get('plan') and not approved(st):
        print('plan: the words, point, picture or facts CHANGED after the user said yes. Show them the new ones, then approve again')
    else:
        print('plan:', 'approved' if approved(st) else 'not approved yet')
    print('final:', 'approved' if st.get('approved', {}).get('final') else 'not approved yet', ' next:', NEXT.get(st.get('stage'), st.get('stage')))
    print('there already:', ', '.join(f for f in ('stills/draft-1.jpg', 'vo', 'captions.srt', 'index.html', 'frames', 'silent.mp4') if (d / f).exists()) or 'nothing')
    if st.get('beats') and all('start' in b for b in st['beats']):
        table(st)
