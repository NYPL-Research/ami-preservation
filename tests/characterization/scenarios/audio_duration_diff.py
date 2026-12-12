"""Scenarios for audio_duration_diff.py (ffprobe PM vs EM durations -> CSV).

tqdm is disabled via env (progress rates are timing-dependent).
"""
from pathlib import Path
import fixtures as fx
import fixtures_audio_extra as fxa

M = 'audio_duration_diff'


def _tree(sb: Path):
    d = sb / 'batch'
    fx.audio(d / 'myd_111111' / 'PreservationMasters' / 'myd_111111_v01f01_pm.wav', seconds=2)
    fx.audio(d / 'myd_111111' / 'EditMasters' / 'myd_111111_v01f01_em.flac', seconds=1.5, codec='flac')
    fx.audio(d / 'myd_222222' / 'myd_222222_v01f01_PM.FLAC', seconds=1, rate=48000, codec='flac')
    fx.audio(d / 'myd_222222' / 'myd_222222_v01f01_em.wav', seconds=1, rate=48000)
    fx.audio(d / 'myd_333333' / 'myd_333333_v01f01_pm.wav', seconds=1)          # unpaired PM
    (d / 'myd_444444').mkdir(parents=True)
    (d / 'myd_444444' / 'myd_444444_v01f01_pm.wav').write_bytes(b'not really audio')  # ffprobe fails
    fx.audio(d / 'myd_444444' / 'myd_444444_v01f01_em.wav', seconds=1)


def _no_pairs(sb: Path):
    fx.audio(sb / 'batch' / 'myd_555555_v01f01_pm.wav', seconds=1)


SCENARIOS = [
    {'name': 'audio_duration_diff-default-csv', 'module': M, 'setup': _tree,
     'args': lambda sb: ['-i', str(sb / 'batch')], 'env': fxa.NO_TQDM},
    {'name': 'audio_duration_diff-output-logfile-debug', 'module': M, 'setup': _tree,
     'args': lambda sb: ['-i', str(sb / 'batch'), '-o', str(sb / 'report.csv'),
                         '--log-file', str(sb / 'run.log'), '--log-level', 'DEBUG'], 'env': fxa.NO_TQDM},
    {'name': 'audio_duration_diff-no-pairs-exit1', 'module': M, 'setup': _no_pairs,
     'args': lambda sb: ['-i', str(sb / 'batch')], 'env': fxa.NO_TQDM},
    {'name': 'audio_duration_diff-missing-dir-exit1', 'module': M, 'setup': lambda sb: None,
     'args': lambda sb: ['-i', str(sb / 'nope')], 'env': fxa.NO_TQDM},
]
