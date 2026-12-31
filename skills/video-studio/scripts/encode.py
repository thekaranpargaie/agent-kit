"""Encode a folder of numbered JPG frames to a delivery-grade silent H.264 MP4.

    python encode.py <frames-dir> <out.mp4> [--fps 30]

H.264 high, crf 17, yuv420p, limited (tv) range, bt709 tags, faststart.
Frames are full-range sRGB JPGs; the scale filter converts to tv range explicitly.
"""
import argparse, subprocess, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('frames')
ap.add_argument('out')
ap.add_argument('--fps', type=float, default=30)
a = ap.parse_args()

frames = Path(a.frames)
n = len(list(frames.glob('*.jpg')))
if n == 0:
    sys.exit(f'no .jpg frames in {frames}')
cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', str(a.fps), '-i', str(frames / '%05d.jpg'),
       '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
       '-c:v', 'libx264', '-profile:v', 'high', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p',
       '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
       '-movflags', '+faststart', a.out]
subprocess.run(cmd, check=True)
print(f'encoded {n} frames at {a.fps} fps -> {a.out}')
