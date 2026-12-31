"""Small sounds for things that happen in the picture. Used by mix.py; the page names them with M.sound('click', at).

    python sounds.py <folder>        writes one WAV of each, to listen to

click a press, key one letter typed, tick a step or a number that moves. Only for something you can see happen. Turns in the
story already have a whoosh and a chime in the music. Made here, seeded, standard library only.
"""
import array, math, random, sys, wave

SR, TAU = 48000, 2 * math.pi
#        seconds, level against a click in dB
KINDS = {'click': (0.06, 0), 'key': (0.05, -6), 'tick': (0.04, -4)}


def one(name, n):
    """One sound as numbers from -1 to 1. n changes it a little, so that ten keys are not the same key ten times."""
    size, rnd = int(KINDS[name][0] * SR), random.Random(f'{name}{n}')
    vary, out, low = 1 + 0.08 * (rnd.random() - 0.5), [], 0.0
    for i in range(size):
        t, hiss = i / SR, rnd.uniform(-1, 1)
        if name == 'click':                                   # down, then a softer up
            up = t - 0.032
            x = math.exp(-t * 420) * (0.6 * hiss + 0.7 * math.sin(TAU * 1900 * vary * t))
            x += 0.45 * math.exp(-up * 520) * (0.5 * hiss + 0.6 * math.sin(TAU * 2500 * vary * up)) if up > 0 else 0
        elif name == 'key':
            low += 0.35 * (hiss - low)
            x = math.exp(-t * 230) * (1.1 * low + 0.35 * math.sin(TAU * 820 * vary * t))
        else:
            x = math.exp(-t * 300) * math.sin(TAU * 2300 * vary * t)
        out.append(x * min(1, i / 48) * min(1, (size - i) / 240))
    top = max(map(abs, out)) or 1
    return [x / top for x in out]


def stem(cues, seconds, loud, path):
    """All cues in one stereo file. loud(cue) gives the peak in dBFS for a click at that moment."""
    left = array.array('d', bytes(8 * (int(seconds * SR) + 1)))
    for n, c in enumerate(cues):
        amp, start = 10 ** ((loud(c) + KINDS[c['name']][1] + c.get('gain', 0)) / 20), int(c['at'] * SR)
        for i, x in enumerate(one(c['name'], n % 7)):
            if 0 <= start + i < len(left):
                left[start + i] += x * amp
    data = array.array('h', (int(max(-1, min(1, x)) * 32767) for x in left for _ in (0, 1)))
    if sys.byteorder == 'big':
        data.byteswap()
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(data.tobytes())


def clean(cues, end):
    """What can be played: known names, inside the video, not on top of each other. Returns (cues, notes)."""
    good, notes, last = [], [], -1.0
    for c in sorted(cues, key=lambda c: c['at']):
        if c['name'] not in KINDS:
            sys.exit(f'no sound called "{c["name"]}". There are: {", ".join(KINDS)}')
        if not 0 <= c['at'] < end:
            notes.append(f'{c["name"]} at {c["at"]:.2f} s is outside the video')
        elif c['name'] != 'key' and c['at'] - last < 0.12:
            notes.append(f'{c["name"]} at {c["at"]:.2f} s is on top of another sound')
        else:
            good.append(c)
            last = c['at'] if c['name'] != 'key' else last
    return good, notes


if __name__ == '__main__':
    from pathlib import Path
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    for kind in KINDS:
        stem([{'name': kind, 'at': 0.05}], 0.9, lambda c: -6, Path(sys.argv[1]) / f'{kind}.wav')
    print('one WAV of each in', sys.argv[1])
