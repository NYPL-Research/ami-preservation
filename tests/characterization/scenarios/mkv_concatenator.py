"""Scenarios for mkv_concatenator.py (FFmpeg concat demuxer over a directory of MKVs).

The concat list comes from tempfile.NamedTemporaryFile; the harness normalizes its random
tmpXXXXXXXX name, so the successful concat path is covered too.
"""
from pathlib import Path
import fixtures as fx

SCENARIOS = [
    {'name': 'mkv_concatenator-no-mkv-files', 'module': 'mkv_concatenator',
     'setup': lambda sb: ((sb / 'in').mkdir(), (sb / 'in' / 'a.mov').write_text('x')),
     'args': lambda sb: ['-d', str(sb / 'in'), '-o', str(sb / 'out.mkv')]},
    {'name': 'mkv_concatenator-missing-directory', 'module': 'mkv_concatenator', 'setup': lambda sb: None,
     'args': lambda sb: ['-d', str(sb / 'nope'), '-o', str(sb / 'out.mkv')]},
    {'name': 'mkv_concatenator-missing-output-dir', 'module': 'mkv_concatenator',
     'setup': lambda sb: fx.video(sb / 'in' / 'myh_123456_v01_pm_part1.mkv', standard=fx.NTSC, seconds=1),
     'args': lambda sb: ['-d', str(sb / 'in'), '-o', str(sb / 'nope' / 'out.mkv')]},
    {'name': 'mkv_concatenator-concat-parts', 'module': 'mkv_concatenator',
     'setup': lambda sb: [fx.video(sb / 'in' / f'myh_123456_v01_pm_part{i}.mkv', standard=fx.NTSC, seconds=1) for i in (1, 2)],
     'args': lambda sb: ['-d', str(sb / 'in'), '-o', str(sb / 'out.mkv')]},
]
