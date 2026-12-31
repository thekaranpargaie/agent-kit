"""Mix the voice and the music, and put them on the silent video. Works with voice only or music only too.

    python mix.py <project-dir> --video silent.mp4 [--music score.wav] --out final.mp4 [--style explainer|trailer]
                  [--under LU] [--lufs -14] [--no-hall]

Reads video-project.json: "voice.lines" (files) and "beats[].vo_start" (from fit_beats.py), "duration".
Writes in <project-dir>/audio/: voice-bus.wav, music-bed.wav (the music at its final relative level),
mix.wav (loudness-normalised), and the muxed MP4 (video stream copied, not re-encoded).

Rules, learned from mixes that went wrong:
  * Music is ONE steady bed, `under` LU below the voice. NO sidechain ducking: ducking 8:1 under speech
    made the music vanish in the first cut. Explainer default 14 LU (guides say 15-25 for narration-heavy
    video; 14 plus the 2 kHz carve below keeps a synthetic bed audible on laptop speakers). Trailer default 9.
  * explainer voice bus (default; podcast/voiceover chain): highpass 90, -3 dB @250 Hz (mud), +2 dB wide
    @3.5 kHz (presence), +1.5 dB shelf @9 kHz (air), deesser, compressor 3:1 @-24 dB with medium attack,
    a short small-room echo (no hall). Music gets a -4 dB wide dip @2 kHz so the voice sits in front of it.
  * trailer voice bus: highpass 75, +4 dB @140 Hz (body), -2.5 dB @420 Hz, +3.5 dB @3.2 kHz, 4:1, hall echo.
    The +140 Hz body and the hall made a friendly product intro sound heavy.
  * Master: loudnorm (I=-14, TP=-2) measures, then one static gain to -14 LUFS and alimiter at 0.74 at 192 kHz
    so true peak holds. Not dynamic loudnorm: it rides the gain (see below).
"""
import argparse, json, math, re, subprocess, sys
from pathlib import Path
from studio import ff, load, save

ap = argparse.ArgumentParser()
ap.add_argument('project')
ap.add_argument('--video', required=True)
ap.add_argument('--music')
ap.add_argument('--out', required=True)
ap.add_argument('--style', choices=['explainer', 'trailer'], default='explainer')
ap.add_argument('--under', type=float, help='music this many LU below the voice (explainer 14, trailer 9)')
ap.add_argument('--lufs', type=float, default=-14.0)
ap.add_argument('--no-hall', action='store_true')
a = ap.parse_args()
if a.under is None:
    a.under = 14.0 if a.style == 'explainer' else 9.0

proj = Path(a.project)
st = load(proj)
D = float(st['duration'])
voiced = st.get('voice_on', True)
if not voiced and not a.music:
    sys.exit('this project has no voice and no music: the silent video is the final one')
if voiced and not st.get('voice', {}).get('lines'):
    sys.exit('no recorded voice; run tts.py and fit_beats.py first')
files = {l['id']: proj / l['file'] for l in st['voice']['lines']} if voiced else {}
place = [(b['line'], b['vo_start']) for b in st['beats'] if b.get('line') and 'vo_start' in b] if voiced else []
if voiced and not place:
    sys.exit('no beats with vo_start; run fit_beats.py first')
aud = proj / 'audio'
aud.mkdir(exist_ok=True)


def integrated(path):
    err = ff(['-i', str(path), '-af', 'ebur128', '-f', 'null', '-'])
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', err)
    return float(m[-1])


# 1. voice bus ------------------------------------------------------------------------------
voice_bus = aud / 'voice-bus.wav' if voiced else None
if voiced:
    inputs, chains = [], []
    for i, (lid, at) in enumerate(place):
        inputs += ['-i', str(files[lid])]
        ms = int(round(at * 1000))
        chains.append(f'[{i}:a]aresample=48000,adelay=delays={ms}:all=1[v{i}]')
    n = len(place)
    if a.style == 'explainer':
        room = '' if a.no_hall else ',aecho=0.9:0.6:18|31:0.10|0.06'
        vchain = ('highpass=f=90,equalizer=f=250:t=q:w=1:g=-3,equalizer=f=3500:t=o:w=1.8:g=2,'
                  'treble=g=1.5:f=9000,deesser=i=0.4,acompressor=threshold=-24dB:ratio=3:attack=12:release=150' + room)
    else:
        hall = '' if a.no_hall else ',aecho=0.8:0.72:45|95|170|260:0.30|0.20|0.12|0.06'
        vchain = ('highpass=f=75,equalizer=f=140:t=q:w=1:g=4,equalizer=f=420:t=q:w=1:g=-2.5,'
                  'equalizer=f=3200:t=q:w=1:g=3.5,acompressor=threshold=-26dB:ratio=4:attack=5:release=120' + hall)
    bus = (';'.join(chains) + ';' + ''.join(f'[v{i}]' for i in range(n)) +
           f'amix=inputs={n}:normalize=0:duration=longest,apad=whole_dur={D},atrim=0:{D},'
           f'{vchain},pan=stereo|c0=c0|c1=c0[vb]')
    ff([*inputs, '-filter_complex', bus, '-map', '[vb]', '-ar', '48000', '-c:a', 'pcm_s16le', str(voice_bus)])

# 2. music bed at one steady level, `under` LU below the voice -------------------------------------
Iv = integrated(voice_bus) if voiced else None
Im = gain = music_bed = None
if a.music:
    music_raw, music_bed = aud / 'music-48k.wav', aud / 'music-bed.wav'
    carve = ',equalizer=f=2000:t=o:w=1.5:g=-4' if voiced and a.style == 'explainer' else ''
    ff(['-i', a.music, '-af', f'aresample=48000,apad=whole_dur={D},atrim=0:{D}{carve}', '-ac', '2', '-c:a', 'pcm_s24le', str(music_raw)])
    Im = integrated(music_raw)
    gain = (Iv - a.under if voiced else a.lufs) - Im
    ff(['-i', str(music_raw), '-af', f'volume={gain:.2f}dB', '-c:a', 'pcm_s24le', str(music_bed)])

# 3. sum, then one gain + limiter ---------------------------------------------------------------
premix = aud / 'premix.wav'
if voiced and a.music:
    ff(['-i', str(voice_bus), '-i', str(music_bed), '-filter_complex', '[0:a][1:a]amix=inputs=2:normalize=0:duration=first[m]',
        '-map', '[m]', '-c:a', 'pcm_s24le', str(premix)])
else:
    ff(['-i', str(voice_bus or music_bed), '-c:a', 'pcm_s24le', str(premix)])
# loudnorm I=-14 TP=-2 measures; the gain is then applied as ONE static volume change. loudnorm's own
# linear mode falls back to "dynamic" whenever the peaks need taming, and dynamic loudnorm rides the gain
# through the clip, which is ducking by another name. A static gain + an oversampled limiter keeps the
# voice/music balance exactly as mixed. Limit 0.74 (-2.6 dBFS at 192 kHz): AAC encoding adds up to ~0.8 dB of
# true peak, and 0.8 measured -1.1 to -1.3 dBTP after encoding.
def loudnorm_measure(path):
    err = ff(['-i', str(path), '-af', f'loudnorm=I={a.lufs}:TP=-2:LRA=11:print_format=json', '-f', 'null', '-'])
    return json.loads(err[err.rindex('{'):err.rindex('}') + 1])


m1 = loudnorm_measure(premix)
mix = aud / 'mix.wav'
gain_master = a.lufs - float(m1['input_i'])
for attempt in range(3):              # the limiter shaves a little loudness; correct up to twice
    ff(['-i', str(premix), '-af', f'volume={gain_master:.2f}dB,aresample=192000,'
        'alimiter=limit=0.74:attack=5:release=60:level=disabled,aresample=48000', '-c:a', 'pcm_s24le', str(mix)])
    got = integrated(mix)
    if abs(got - a.lufs) <= 0.3:
        break
    gain_master += a.lufs - got
m2 = {'normalization_type': f'static gain {gain_master:+.2f} dB + limiter 0.74 @192k', 'premix_I': m1['input_i'],
      'premix_TP': m1['input_tp'], 'final_I': got}

# 4. mux -------------------------------------------------------------------------------------
ff(['-i', a.video, '-i', str(mix), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
    '-movflags', '+faststart', a.out])

report = {'style': a.style, 'voice_I': Iv, 'music_raw_I': Im, 'music_gain_db': gain and round(gain, 2), 'music_under_voice_LU': a.under,
          'master': m2, 'out': str(Path(a.out).resolve()),
          'stems': {'voice': voice_bus and str(voice_bus), 'music': music_bed and str(music_bed), 'mix': str(mix)}}
st.setdefault('outputs', {})['mix'] = report
st['stage'] = 'check'
st.get('approved', {}).pop('final', None)                  # a new file needs a new yes
st['outputs'].pop('checked', None)
save(proj, st)
print(f'{report["out"]}: {got:.1f} LUFS' + (f', music {a.under:g} LU under the voice' if voiced and a.music else ''))
