"""Scenarios for make_anamorphic_scs.py (MKV → 16:9 H.264 service copy)."""
from pathlib import Path
import fixtures as fx

PM = 'myh_123456_v01_pm'
# Tiny frames on purpose: with -b:v/-maxrate/-bufsize (VBV), multi-threaded libx264 output varies
# run to run at SD size; at 96x64 x264 runs effectively single-threaded and is bit-exact.
TINY = (96, 64, '30000/1001', '1/1', 'bt')


def _one(sb: Path):
    fx.video(sb / 'in' / f'{PM}.mkv', standard=TINY, seconds=1)


def _dir(sb: Path):
    fx.video(sb / 'in' / f'{PM}.mkv', standard=TINY, seconds=1)
    fx.video(sb / 'in' / 'myh_123456_v01_mz.mov', standard=TINY, seconds=1, container='mov', vcodec='prores')
    (sb / 'out').mkdir()


SCENARIOS = [
    {'name': 'make_anamorphic_scs-file', 'module': 'make_anamorphic_scs', 'setup': _one,
     'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv')]},
    # Directory: only .mkv files processed; output to -o directory.
    {'name': 'make_anamorphic_scs-dir-outdir', 'module': 'make_anamorphic_scs', 'setup': _dir,
     'args': lambda sb: ['-i', str(sb / 'in'), '-o', str(sb / 'out')]},
    {'name': 'make_anamorphic_scs-no-input', 'module': 'make_anamorphic_scs', 'setup': lambda sb: None,
     'args': lambda sb: []},
]
