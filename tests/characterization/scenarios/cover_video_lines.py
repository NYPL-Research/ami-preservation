"""Scenarios for cover_video_lines.py (drawbox over top/bottom lines → H.264 MP4)."""
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe

PM = 'myh_123456_v01_pm'
# Tiny frames on purpose: with -b:v/-maxrate/-bufsize (VBV), multi-threaded libx264 output varies
# run to run at SD size; at 96x64 x264 runs effectively single-threaded and is bit-exact.
TINY = (96, 64, '30000/1001', '1/1', 'bt')


def _one(sb: Path):
    fxe.install_gui_stubs()  # ffplay (preview) must never open a window
    fx.video(sb / 'in' / f'{PM}.mkv', standard=TINY, seconds=1)


def _dir(sb: Path):
    fxe.install_gui_stubs()
    fx.video(sb / 'in' / f'{PM}.mkv', standard=TINY, seconds=1)
    (sb / 'in' / 'notes.txt').write_text('ignored')


SCENARIOS = [
    {'name': 'cover_video_lines-file-top-bottom', 'module': 'cover_video_lines', 'setup': _one,
     'args': lambda sb: ['-f', str(sb / 'in' / f'{PM}.mkv'), '-t', '8', '-b', '6', '-s']},
    {'name': 'cover_video_lines-file-top-only', 'module': 'cover_video_lines', 'setup': _one,
     'args': lambda sb: ['-f', str(sb / 'in' / f'{PM}.mkv'), '-t', '4', '-s']},
    # No lines requested: filter chain is just yadif.
    {'name': 'cover_video_lines-dir-no-lines', 'module': 'cover_video_lines', 'setup': _dir,
     'args': lambda sb: ['-d', str(sb / 'in'), '-s']},
    # Preview with ffplay (recorded by a stub into ffplay.calls.txt); --save is ignored when previewing.
    {'name': 'cover_video_lines-preview', 'module': 'cover_video_lines', 'setup': _one,
     'args': lambda sb: ['-f', str(sb / 'in' / f'{PM}.mkv'), '-b', '6', '-p', '-s']},
    {'name': 'cover_video_lines-preview-no-lines', 'module': 'cover_video_lines', 'setup': _one,
     'args': lambda sb: ['-f', str(sb / 'in' / f'{PM}.mkv'), '-p']},
    # Neither --preview nor --save: message only.
    {'name': 'cover_video_lines-no-mode', 'module': 'cover_video_lines', 'setup': _one,
     'args': lambda sb: ['-f', str(sb / 'in' / f'{PM}.mkv'), '-t', '4']},
]
