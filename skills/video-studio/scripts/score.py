"""Generate a music bed on the video's own beat timings. Standard library only, seeded.

    python score.py <out.wav> --project <dir> [--style bright|cinematic]      times from the project's beats
    python score.py <out.wav> --duration 15 --changes 3.0,6.6,9.6 --final 12.2
                    [--bpm N] [--root Hz] [--seed 7]

  --style     bright (default): product intros, explainers, UI demos. Major key (I-V-vi-IV), 108 BPM, plucked
              arpeggio, warm pad, soft bass, light kick/hat/shaker; a whoosh into each change and a chime on it;
              a bright chord + bell on the end card. Guides for SaaS explainers: 95-115 BPM, major, helpful and
              light, never cinematic or heavy.
              cinematic: trailers and 3D title sequences only. A minor, 120 BPM, braam hits, ticking clock,
              riser. It read heavy under a friendly product intro.

  --changes   beat-change times (seconds) before the end card: a braam hit and a chord change on each
  --final     the end-card time: a beat of air, then a big hit, bright chord and shimmer
  --root      tonic in Hz (bright default 293.66 = D major; cinematic default 220 = A minor)

THE LESSON THIS ENCODES: the first trailer's bed was almost all below 250 Hz, so on laptop and
phone speakers it vanished. Everything here is harmonic-rich (saw-ish partials, a pad with 2nd and
3rd harmonics, a 2.4 kHz clock tick, a shimmer), and the script measures the share of energy above
250 Hz at the end. Below 25% it exits 3: rebalance before mixing. Do not "fix" this with more bass.

LEVEL: the bed is meant to sit at one level. Hits are kept modest (the end-card hit lands
under the last line), and the build starts at 60% so the open has no hole. check.py flags any second
more than 6 dB under the median and any line with less than 6 dB of voice over music.
"""
import argparse, array, math, os, random, subprocess, sys, wave

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--project', help='take length, changes and the end from its beats; a beat with "turn": true is a change')
ap.add_argument('--duration', type=float)
ap.add_argument('--changes', default='')
ap.add_argument('--final', type=float)
ap.add_argument('--style', choices=['bright', 'cinematic'], default='bright')
ap.add_argument('--bpm', type=float)
ap.add_argument('--root', type=float)
ap.add_argument('--seed', type=int, default=7)
ap.add_argument('--sr', type=int, default=48000)
ap.add_argument('--piece', help=argparse.SUPPRESS)          # from,to in samples: used by the script itself
a = ap.parse_args()
if a.project:
    from studio import load
    _st = load(a.project)
    _b = _st['beats']
    a.duration, a.final = float(_st['duration']), float(_b[-1]['start'])
    _turns = [x['start'] for x in _b[1:-1] if x.get('turn')]
    if not _turns:                                      # none marked: every beat that starts 5 s after the last one
        for x in _b[1:-1]:
            if x['start'] - (_turns[-1] if _turns else 0) >= 5 and a.final - x['start'] >= 3:
                _turns.append(x['start'])
    a.changes = ','.join(map(str, _turns))
if a.duration is None or a.final is None:
    sys.exit('give --project, or --duration and --final')
from pathlib import Path
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
BRIGHT = a.style == 'bright'
if a.bpm is None:
    a.bpm = 108.0 if BRIGHT else 120.0
if a.root is None:
    a.root = 293.66 if BRIGHT else 220.0

SR, DUR, FINAL = a.sr, a.duration, a.final
TAU = 2 * math.pi
random.seed(f'{a.seed}/{a.piece}')
HITS = [float(x) for x in a.changes.split(',') if x.strip()]
R = a.root
semi = lambda n: R * 2 ** (n / 12)
# minor-key progression as semitone offsets from the tonic: i, VI, III, VII (repeats if more sections)
PROG = ([[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]] if BRIGHT     # I - V - vi - IV
        else [[0, 3, 7], [-4, 0, 3, 8], [-2, 3, 7, 10], [-2, 2, 5, 10]])  # i - VI - III - VII
starts = [0.0] + HITS
CHORDS = [(s, [semi(n) for n in PROG[i % len(PROG)]]) for i, s in enumerate(starts)]
CHORDS.append((FINAL, [semi(n) for n in (0, 7, 12, 14, 19)]))      # bright add9 voicing on the end card
STEP = 60.0 / a.bpm / 2                                                # 8th notes
TICK = 60.0 / a.bpm                                                    # quarter notes
RISE0 = max(FINAL - 1.4, HITS[-1] + 0.3 if HITS else 0.0)
F_PULSE, F_SUB = R / 2, R / 4                                          # 110 / 55 Hz for A


def chord_at(t):
    cur = CHORDS[0][1]
    for s, notes in CHORDS:
        if t >= s:
            cur = notes
    return cur


def saw(phase, n):
    return sum(math.sin(phase * k) / k for k in range(1, n + 1))


def braam(t, at, amp, dur=2.2):
    d = t - at
    if d < 0 or d > dur:
        return 0.0
    env = min(1.0, d / 0.02) * math.exp(-d * 1.6)
    return amp * env * (0.6 * saw(TAU * F_SUB * d, 14) + 0.5 * saw(TAU * F_PULSE * 1.0036 * d, 10) + 0.3 * saw(TAU * F_SUB * 1.498 * d, 10))


noise = [0.0, 0.0]


def render(t, ch):
    det = 1.0 + 0.004 * ch
    fade = min(1.0, t / 0.8) * min(1.0, (DUR - t) / 1.2)
    tension = 0.6 + 0.4 * min(1.0, t / max(FINAL, 0.1))      # a build, but no quiet hole at the open

    d = t % STEP
    pulse = (1.0 if t >= 0.5 else 0.0) * math.exp(-d * 14) * (0.55 * saw(TAU * F_PULSE * t, 9) + 0.35 * saw(TAU * F_SUB * t, 12)) * 0.16 * tension
    if FINAL - STEP <= t < FINAL:
        pulse = 0.0                                                    # air before the final hit

    notes = chord_at(t)
    swell = 0.85 + 0.15 * math.sin(TAU * 0.25 * t)
    pad = sum(math.sin(TAU * f * det * t) + 0.35 * math.sin(TAU * f * 2 * t) + 0.15 * math.sin(TAU * f * 3.01 * t) for f in notes)
    pad *= 0.055 * swell * (0.8 + 0.4 * tension) * math.sqrt(3 / len(notes))   # same level whatever the voicing size

    tick = 0.0
    if HITS and HITS[0] <= t < FINAL:
        q = t % TICK
        tick = 0.10 * math.sin(TAU * 2400 * q) * math.exp(-q * 90)

    b = sum(braam(t, h, 0.18) for h in HITS) + braam(t, FINAL, 0.22, dur=2.8)

    rise = 0.0
    if RISE0 <= t < FINAL:
        k = (t - RISE0) / (FINAL - RISE0)
        noise[ch] = 0.85 * noise[ch] + 0.15 * random.uniform(-1, 1)
        x = t - RISE0
        rise = 0.35 * k * k * noise[ch] + 0.06 * k * math.sin(TAU * (300 * x + 400 * x * x))

    shim = 0.0
    if t >= FINAL:
        e = math.exp(-(t - FINAL) * 0.6)
        shim = 0.05 * e * (math.sin(TAU * 4 * R * t) + math.sin(TAU * 4 * R * 1.4983 * det * t))

    return fade * (pulse + pad + tick + b + rise + shim)


BAR = 4 * TICK
SIXT = TICK / 4


def pluck(d, f, amp):
    if d < 0:
        return 0.0
    env = min(1.0, d / 0.004) * math.exp(-d * 7.5)
    return amp * env * (math.sin(TAU * f * d) + 0.45 * math.sin(TAU * 2 * f * d) * math.exp(-d * 6) + 0.2 * math.sin(TAU * 3 * f * d) * math.exp(-d * 10))


def bell(d, f, amp):
    if d < 0 or d > 3.5:
        return 0.0
    env = min(1.0, d / 0.003) * math.exp(-d * 2.2)
    return amp * env * (math.sin(TAU * f * d) + 0.5 * math.sin(TAU * f * 2.76 * d) * math.exp(-d * 2) + 0.25 * math.sin(TAU * f * 5.4 * d) * math.exp(-d * 4))


hp_state = [[0.0, 0.0], [0.0, 0.0]]


def hiss(ch):
    # seeded white noise, crude high-pass so it reads as a hat/shaker, not a rumble
    x = random.uniform(-1, 1)
    px, py = hp_state[ch]
    y = 0.6 * (py + x - px)
    hp_state[ch] = [x, y]
    return y


def render_bright(t, ch):
    det = 1.0 + 0.003 * ch
    fade = min(1.0, t / 0.6) * min(1.0, (DUR - t) / 1.4)
    lift = 0.75 + 0.25 * min(1.0, t / max(FINAL, 0.1))
    notes = chord_at(t)
    air = FINAL - TICK <= t < FINAL                                          # a beat of air before the end card
    # plucked 8th-note arpeggio, chord tones an octave up, gently panned
    i = int(t / STEP)
    d = t - i * STEP
    arp = [notes[k % len(notes)] * (2 if (k // len(notes)) % 2 == 0 else 4) for k in range(8)]
    f = arp[i % 8]
    pan = 0.75 + 0.25 * (1 if (i % 2) == ch else -1)
    pl = 0.0 if air else pluck(d, f * det, 0.11 * pan * lift)
    # warm pad (sine + soft 2nd harmonic), slow swell
    swell = 0.8 + 0.2 * math.sin(TAU * 0.125 * t)
    pad = sum(math.sin(TAU * n * det * t) + 0.25 * math.sin(TAU * 2 * n * t) for n in notes)
    pad *= 0.035 * swell * math.sqrt(3 / len(notes))
    # soft bass on the beat: chord root an octave down
    q = t % TICK
    root = min(notes) / 2
    bass = 0.0 if air else 0.09 * math.exp(-q * 5) * (math.sin(TAU * root * t) + 0.3 * math.sin(TAU * 2 * root * t))
    # light drums from the first change: kick on 1 and 3, hat on the off-beats, shaker 16ths
    drums = 0.0
    if HITS and HITS[0] <= t < FINAL and not air:
        beat = int(t / TICK) % 4
        if beat in (0, 2):
            drums += 0.20 * math.exp(-q * 22) * math.sin(TAU * (55 + 70 * math.exp(-q * 30)) * q)
        n = hiss(ch)
        h = (t - TICK / 2) % TICK
        drums += 0.05 * math.exp(-h * 70) * n
        drums += 0.018 * math.exp(-(t % SIXT) * 90) * n
    # whoosh into each change, chime on it
    fx = 0.0
    for h in HITS:
        if h - 0.6 <= t < h:
            k = (t - (h - 0.6)) / 0.6
            fx += 0.08 * k * k * hiss(ch)
        fx += bell(t - h, 2 * chord_at(h + 0.01)[0] * det, 0.05)
    # end card: bright add9 chord strum + bell, then it rings out
    end = 0.0
    if t >= FINAL:
        dd = t - FINAL
        end = sum(pluck(dd - k * 0.035, n * 2, 0.07) for k, n in enumerate(CHORDS[-1][1]))
        end += bell(dd, 4 * R * det, 0.07)
    return fade * (pl + pad + bass + drums + fx + end)


if BRIGHT:
    render = render_bright


if a.piece:                                              # a helper: only these samples, raw, to the one that asked
    lo, hi = map(int, a.piece.split(','))
    raw = array.array('d')
    for n in range(max(0, lo - 200), hi):                # a little earlier, so the noise filters have settled
        pair = render(n / SR, 0), render(n / SR, 1)
        if n >= lo:
            raw.extend(pair)
    sys.stdout.buffer.write(raw.tobytes())
    sys.exit(0)

total = int(SR * DUR)
crew = max(1, min(8, (os.cpu_count() or 2) // 2, total // SR))
cuts = [total * i // crew for i in range(crew + 1)]
me = [sys.executable, os.path.abspath(__file__), a.out, '--duration', repr(DUR), '--final', repr(FINAL), '--changes=' + ','.join(map(repr, HITS)),
      '--style', a.style, '--bpm', repr(a.bpm), '--root', repr(a.root), '--seed', str(a.seed), '--sr', str(SR)]
jobs = [subprocess.Popen([*me, '--piece', f'{lo},{hi}'], stdout=subprocess.PIPE) for lo, hi in zip(cuts, cuts[1:])]
wide = array.array('d')
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(crew) as pool:                   # read them all at once, or a full pipe would make them wait for each other
    for part in pool.map(lambda j: j.communicate()[0], jobs):
        wide.frombytes(part)
if len(wide) != 2 * total or any(j.returncode for j in jobs):
    sys.exit('a part of the music could not be made')

# one-pole high-pass at 250 Hz to measure what small speakers can actually reproduce
alpha = 1.0 / (1.0 + 2 * math.pi * 250 / SR)
px = py = e_all = e_hi = 0.0
for l in wide[::2]:
    py, px = alpha * (py + l - px), l
    e_all += l * l
    e_hi += py * py
buf = array.array('h', (int(max(-1, min(1, x * 0.9)) * 32000) for x in wide))
if sys.byteorder == 'big':
    buf.byteswap()
with wave.open(a.out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(buf.tobytes())
share = e_hi / e_all if e_all else 0
print(f'wrote {a.out}  {DUR}s  hits={HITS} final={FINAL}  energy above 250 Hz: {share:.0%}')
if share < 0.25:
    print('FAIL: less than 25% of the bed is above 250 Hz; laptop and phone speakers will not hear it', file=sys.stderr)
    sys.exit(3)
