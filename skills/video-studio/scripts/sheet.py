"""Used by render.mjs --look and --draft: python sheet.py <project-dir> <folder> <name> <picture> ...  makes phone-size sheets."""
import sys
from pathlib import Path
from studio import load, shape, sheets

proj, folder, name, *pictures = sys.argv[1:]
made = sheets(pictures, Path(proj) / folder, name, shape(load(proj)))
print('four moments, at phone width:' if name == 'draft' else 'two pictures per beat, left to right, at phone width. Open and read each one:')
print('\n'.join(map(str, made)))
