"""Checks the finished file. A person still has to look at the sheets and listen.

    python check.py <project-dir> <final.mp4> [--lufs -14] [--min-gap 6] [--max-gap 18]

  format     H.264, yuv420p, tv range, the right size, the right number of frames and seconds
  loudness   within 1 LU of the target, true peak at most -1.5 dBTP
  music      6 to 18 dB under the voice on every line, and no hole in it
  captions   captions.srt exists and ends before the video does
  sheets     qa/sheet-1.jpg ...: two pictures per beat at phone width
A video without voice, or with no sound at all, is checked for what it has. Writes qa/check.json; exits 1 on a failure.
"""
import argparse, json, math, re, shutil, statistics, subprocess, sys
from pathlib import Path
from studio import ff, load, save, shape, sheets

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('project')
ap.add_argument('video')
ap.add_argument('--lufs', type=float, default=-14.0)
ap.add_argument('--min-gap', type=float, default=6.0)
ap.add_argument('--max-gap', type=float, default=18.0)
a = ap.parse_args()

proj, st = Path(a.project), load(a.project)
W, H, FPS, D = st['width'], st['height'], st['fps'], float(st['duration'])
voice_on, music_on = st.get('voice_on', True), st.get('music_on', True)
qa = proj / 'qa'
qa.mkdir(exist_ok=True)
results = []


def rec(name, passed, detail):
    results.append({'check': name, 'pass': bool(passed), 'detail': detail})
    print(f'{"ok  " if passed else "FAIL"} {name:20} {detail}')


r = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries',
                    'stream=codec_type,codec_name,width,height,pix_fmt,color_range,nb_read_packets,duration', '-of', 'json', a.video],
                   capture_output=True, text=True)
if r.returncode:
    sys.exit(f'cannot read {a.video}: {r.stderr.strip()}')
streams = json.loads(r.stdout)['streams']
v = next(s for s in streams if s['codec_type'] == 'video')
sound = any(s['codec_type'] == 'audio' for s in streams)
rec('format', v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p' and v.get('color_range') == 'tv', f'{v["codec_name"]} {v["pix_fmt"]} {v.get("color_range")}')
rec('size', (v['width'], v['height']) == (W, H), f'{v["width"]}x{v["height"]}, want {W}x{H}')
rec('frames', int(v['nb_read_packets']) == round(D * FPS), f'{v["nb_read_packets"]}, want {round(D * FPS)}')
rec('length', abs(float(v['duration']) - D) < 0.1, f'{float(v["duration"]):.2f} s, want {D:.2f}')


def rms(path, s, d):
    log = ff(['-ss', f'{s:.3f}', '-t', f'{d:.3f}', '-i', path, '-af', 'astats=measure_perchannel=none:measure_overall=RMS_level', '-f', 'null', '-'])
    m = re.findall(r'RMS level dB:\s+(-?[\d.]+|-inf)', log)
    return float(m[-1]) if m else -math.inf


if not sound:
    rec('sound', not voice_on and not music_on, 'none' + ('' if not voice_on and not music_on else ', but the project has voice or music: run mix.py'))
else:
    log = ff(['-i', a.video, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    end = log[log.rfind('Summary:'):]
    loud = float(re.search(r'I:\s+(-?[\d.]+) LUFS', end).group(1))
    peak = float(re.search(r'Peak:\s+(-?[\d.]+|-?inf) dBFS', end).group(1))
    if voice_on or music_on:
        rec('loudness', abs(loud - a.lufs) <= 1.0, f'{loud:.1f} LUFS, want {a.lufs:g}')
    rec('true peak', peak <= -1.5, f'{peak:.1f} dBTP, at most -1.5')
    stems = st.get('outputs', {}).get('mix', {}).get('stems', {})
    music, voice = stems.get('music'), stems.get('voice')
    if music_on and not music:
        rec('music', False, 'no music in the mix')
    if voice_on and not voice:
        rec('voice', False, 'no voice in the mix')
    if voice and music:
        gaps = {b['line']: rms(voice, b['vo_start'], b['vo_end'] - b['vo_start']) - rms(music, b['vo_start'], b['vo_end'] - b['vo_start'])
                for b in st['beats'] if b.get('line')}
        out = {k: round(g, 1) for k, g in gaps.items() if not a.min_gap <= g <= a.max_gap}
        rec('music under voice', not out, f'{min(gaps.values()):.1f} to {max(gaps.values()):.1f} dB under' if not out else f'outside {a.min_gap:g}-{a.max_gap:g} dB: {out}')
    if music:
        log = ff(['-i', music, '-af', 'asetnsamples=48000,astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=RMS_level,ametadata=print:key=lavfi.astats.Overall.RMS_level', '-f', 'null', '-'])
        secs = [float(x) for x in re.findall(r'Overall\.RMS_level=(-?[\d.]+|-inf)', log)][1:int(D - 1.5)]        # one number for each second
        if secs:
            mid = statistics.median(secs)
            holes = [i + 1 for i, x in enumerate(secs) if x < mid - 6]
            rec('music steady', not holes, f'holes at {holes} s' if holes else 'no holes')

if any(b.get('line') for b in st['beats']):
    srt = proj / 'captions.srt'
    times = re.findall(r'--> (\d+):(\d+):(\d+),(\d+)', srt.read_text(encoding='utf-8')) if srt.exists() else []
    last = max((int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in times), default=0)
    rec('captions', times and last <= D + 0.05, f'{len(times)} captions, last ends at {last:.1f} s' if times else 'no captions.srt: run captions.py')

tmp = qa / '.pick'
shutil.rmtree(tmp, ignore_errors=True)
tmp.mkdir()
picks = []
for b in st['beats']:
    for part in (0.45, 0.9):
        f = tmp / f'{len(picks):03d}.jpg'
        ff(['-v', 'error', '-ss', f'{b["start"] + (b["end"] - b["start"]) * part:.3f}', '-i', a.video, '-frames:v', '1', '-q:v', '2', f])
        picks.append(f)
made = sheets(picks, qa, 'sheet', shape(st))
shutil.rmtree(tmp, ignore_errors=True)
print('open and read each sheet:', ', '.join(map(str, made)))
good = all(x['pass'] for x in results)
(qa / 'check.json').write_text(json.dumps({'video': str(Path(a.video).resolve()), 'pass': good, 'results': results}, indent=2), encoding='utf-8')
st.setdefault('outputs', {})['checked'] = str(Path(a.video).resolve()) if good else None
st['stage'] = 'check'
save(proj, st)
print('all checks passed' if good else 'SOMETHING FAILED')
sys.exit(0 if good else 1)
