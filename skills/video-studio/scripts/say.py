"""Used by studio.py: one spoken file, and the time of every word in it. Runs in the Python that has edge-tts.

    python say.py <voice> <rate> <pitch> <out.mp3> <words.jsonl>      the text comes in on stdin
"""
import inspect, sys
import edge_tts

voice, rate, pitch, out, marks = sys.argv[1:]
text = sys.stdin.buffer.read().decode('utf-8')
more = {'boundary': 'WordBoundary'} if 'boundary' in inspect.signature(edge_tts.Communicate.__init__).parameters else {}
edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, **more).save_sync(out, marks)
