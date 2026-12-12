"""Scenarios for rawcooked_check_mkv.py (rawcooked --check on a random sample of MKVs).

The script samples with an unseeded random.sample, so only single-file directories give a
reproducible command order; multi-file sampling is not covered.
"""
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe


def _rawcooked(sb: Path):
    fxe.install_rawcooked_progress_filter()
    fxe.rawcooked_mkv(sb / 'in' / 'sub' / 'myh_123456_v01f01_pm.mkv')
    (sb / 'in' / 'notes.txt').write_text('ignored')


def _plain(sb: Path):
    fxe.install_rawcooked_progress_filter()
    fx.video(sb / 'in' / 'myh_234567_v01_pm.mkv', standard=fx.NTSC, seconds=1)


SCENARIOS = [
    # RAWcooked MKV → "no issue detected" → success count.
    {'name': 'rawcooked_check_mkv-rawcooked-file', 'module': 'rawcooked_check_mkv', 'setup': _rawcooked,
     'args': lambda sb: ['-d', str(sb / 'in')], 'env': fxe.RAWCOOKED_ENV},
    # Plain FFV1 MKV (no RAWcooked attachment): counted as neither success nor failure; -p 100.
    {'name': 'rawcooked_check_mkv-plain-ffv1', 'module': 'rawcooked_check_mkv', 'setup': _plain,
     'args': lambda sb: ['-d', str(sb / 'in'), '-p', '100'], 'env': fxe.RAWCOOKED_ENV},
    # No MKVs: the script forces number_to_process=1 and random.sample raises ValueError (exit 1).
    {'name': 'rawcooked_check_mkv-empty-dir', 'module': 'rawcooked_check_mkv',
     'setup': lambda sb: (sb / 'in').mkdir(), 'args': lambda sb: ['-d', str(sb / 'in')]},
]
