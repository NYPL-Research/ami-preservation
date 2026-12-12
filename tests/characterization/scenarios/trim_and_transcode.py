"""Scenarios for trim_and_transcode.py (trim with fades → ProRes MOV or H.264 MP4, optional HD pillarbox)."""
from pathlib import Path
import fixtures as fx

PM = 'myh_123456_v01_pm'


def _src(sb: Path):
    fx.video(sb / 'in' / f'{PM}.mkv', standard=fx.NTSC_480, seconds=3)


def _args(*extra, end='00:00:02'):
    return lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv'), '-o', str(sb / 'out'),
                       '-t', '00:00:00', end, *extra]


SCENARIOS = [
    {'name': 'trim_and_transcode-prores', 'module': 'trim_and_transcode', 'setup': _src, 'args': _args('--prores')},
    {'name': 'trim_and_transcode-mp4', 'module': 'trim_and_transcode', 'setup': _src, 'args': _args('--mp4')},
    {'name': 'trim_and_transcode-prores-hd', 'module': 'trim_and_transcode', 'setup': _src,
     'args': _args('--prores', '--HD', end='00:00:01')},  # 1 s keeps the 1080p encode short
    {'name': 'trim_and_transcode-mp4-hd', 'module': 'trim_and_transcode', 'setup': _src,
     'args': _args('--mp4', '--HD', end='00:00:01')},
    # Clip shorter than the 2 s fade: fade-out start clamps to 0.
    {'name': 'trim_and_transcode-short-clip', 'module': 'trim_and_transcode', 'setup': _src,
     'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv'), '-o', str(sb / 'out'),
                         '-t', '00:00:01', '00:00:02', '--mp4']},
]
