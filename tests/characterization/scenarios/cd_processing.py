"""Scenarios for cd_processing.py (CUE-ordered shntool join -> PM WAV + CUE, optional two-pass loudnorm
EMs, MiniDisc .aea packaging, shnsplit split mode). Purely file-based; no optical drive is used.

shntool / shnsplit run for real but are not in the harness shim list, so their calls are not recorded
(their effects - joined/split WAVs - are). MiniDisc .aea inputs are placeholder bytes (no ATRAC encoder).
"""
from pathlib import Path
import fixtures as fx
import fixtures_audio_extra as fxa

M = 'cd_processing'


def _cd(dest: Path, seconds: float = 1.0, tone_hz: int = 440):
    return fx.audio(dest, seconds=seconds, rate=44100, codec='pcm_s16le', tone_hz=tone_hz)


def _join_root(root: Path):
    # 123456: three CUE tracks; exact, accent-folded, and unmatched (filled with the leftover WAV)
    d = root / '123456'
    fxa.cue_sheet(d / 'disc.cue', [('Artist A', 'Song One'), ('Artist B', 'Café Song'), ('Nobody', 'Missing Song')])
    _cd(d / 'Artist A - Song One.wav', tone_hz=440)
    _cd(d / 'Cafe Song.wav', tone_hz=550)
    _cd(d / 'bonus.wav', tone_hz=660)
    (d / '._disc.cue').write_text('appledouble')
    # 654321: single WAV -> copied, not joined; tone loud enough to land within +/-1 LU of -23
    d = root / '654321'
    fxa.cue_sheet(d / 'single.cue', [('Solo', 'Only Track')])
    fxa.noisy_tone(d / 'Only Track.wav', seconds=2, rate=44100, codec='pcm_s16le', tone_amp=0.61)
    # 222222: assets one directory down
    d = root / '222222' / 'CD Rip'
    fxa.cue_sheet(d / 'rip.cue', [('X', 'First'), ('X', 'Second')])
    _cd(d / '02 Second.wav', tone_hz=330)
    _cd(d / '01 First.wav', tone_hz=220)
    # skipped folders
    _cd(root / 'notanid' / 'x.wav')
    _cd(root / '111111' / 'no_cue.wav')
    (root / '333333').mkdir()
    fxa.cue_sheet(root / '333333' / 'nowavs.cue', [('Y', 'Z')])


def _minidisc_root(root: Path):
    d = root / '444444'
    fxa.fake_aea(d / 'track 2.aea', b'AEA2')
    fxa.fake_aea(d / 'track 1.aea', b'AEA1')
    (d / 'tracklist.csv').write_text('track,title\n1,a\n2,b\n')


def _split_pm(pm: Path):
    # multi-track WAV (CD quality) + CUE -> shnsplit
    _cd(pm / 'myd_123456_v01f01_pm.wav', seconds=3)
    fxa.cue_sheet(pm / 'myd_123456_v01f01_pm.cue', [('A', 'One'), ('A', 'Two'), ('A', 'Three')])
    # multi-track FLAC master
    fx.audio(pm / 'myd_234567_v01f01_pm.flac', seconds=2, rate=44100, codec='flac')
    fxa.cue_sheet(pm / 'myd_234567_v01f01_pm.cue', [('B', 'One'), ('B', 'Two')])
    # single-track -> copied to Track01.wav
    _cd(pm / 'myd_345678_v01f01_pm.wav', seconds=1)
    fxa.cue_sheet(pm / 'myd_345678_v01f01_pm.cue', [('C', 'Only')])
    # no CUE / no six-digit id -> skipped
    _cd(pm / 'myd_456789_v01f01_pm.wav', seconds=1)
    _cd(pm / 'noid_pm.wav', seconds=1)


SCENARIOS = [
    {'name': 'cd_processing-join', 'module': M, 'setup': lambda sb: _join_root(sb / 'discs'),
     'args': lambda sb: ['-i', str(sb / 'discs'), '-p', 'myd']},
    {'name': 'cd_processing-join-editmasters', 'module': M, 'setup': lambda sb: _join_root(sb / 'discs'),
     'args': lambda sb: ['-i', str(sb / 'discs'), '-p', 'myd', '-e']},
    {'name': 'cd_processing-minidisc-editmasters', 'module': M, 'setup': lambda sb: _minidisc_root(sb / 'discs'),
     'args': lambda sb: ['-i', str(sb / 'discs'), '-p', 'myd', '-e']},
    {'name': 'cd_processing-split', 'module': M,
     'setup': lambda sb: _split_pm(sb / 'batch' / 'PreservationMasters'),
     'args': lambda sb: ['-i', str(sb / 'batch' / 'PreservationMasters'), '-s']},
]
