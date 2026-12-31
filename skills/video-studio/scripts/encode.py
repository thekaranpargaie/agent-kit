"""Encode a folder of numbered JPG frames to a delivery-grade silent H.264 MP4.

    python encode.py <frames-dir> <out.mp4> [--fps 30]     fps comes from the project beside the frames

H.264 high, crf 17, yuv420p, limited (tv) range, bt709 tags, faststart.
Frames are full-range sRGB JPGs; the scale filter converts to tv range explicitly.
"""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('frames')
ap.add_argument('out')
ap.add_argument('--fps', type=float)
a = ap.parse_args()
if a.fps is None:                                         # the project knows it; a typed number can only be wrong
    state = Path(a.frames).resolve().parent / 'video-project.json'
    a.fps = json.loads(state.read_text(encoding='utf-8'))['fps'] if state.exists() else 30

frames = Path(a.frames)
n = len(list(frames.glob('*.jpg')))
if n == 0:
    sys.exit(f'no .jpg frames in {frames}')
COLOUR = ['-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']


def job(first, count, out):
    return ['ffmpeg', '-y', '-v', 'error', '-framerate', str(a.fps), '-start_number', str(first), '-i', str(frames / '%05d.jpg'), '-frames:v', str(count),
            '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
            '-c:v', 'libx264', '-profile:v', 'high', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', *COLOUR, '-movflags', '+faststart', str(out)]


# Reading the pictures is the slow part and uses one core, so long videos are encoded in pieces side by side.
pieces = max(1, min(4, (os.cpu_count() or 2) // 4, n // 90))
with tempfile.TemporaryDirectory(dir=Path(a.out).resolve().parent) as tmp:
    tmp = Path(tmp)
    cuts = [round(n * i / pieces) for i in range(pieces + 1)]
    parts = [tmp / f'{i}.mp4' for i in range(pieces)]
    crew = [subprocess.Popen(job(s, e - s, p)) for s, e, p in zip(cuts, cuts[1:], parts)]
    if any([c.wait() for c in crew]):
        sys.exit('ffmpeg could not encode the frames')
    if pieces == 1:
        os.replace(parts[0], a.out)
    else:
        (tmp / 'list.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts), encoding='utf-8')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-i', str(tmp / 'list.txt'), '-c', 'copy', '-movflags', '+faststart', a.out], check=True)
print(f'encoded {n} frames at {a.fps} fps -> {a.out}')
