"""Scenarios for audio_processing.py (WAV -> FLAC via flac CLI, float fallback, MiniDisc, ISO, AAC service copies).

Not covered: -t/--transcribe (loads a Whisper model; heavy compute), -m/-f only matter with -t.
tqdm is disabled via env (progress rates are timing-dependent).
"""
from pathlib import Path
import fixtures as fx
import fixtures_audio_extra as fxa

M = 'audio_processing'


def _standard(sb: Path):
    src = sb / 'src' / 'myd_123456'
    fx.audio(src / 'myd_123456_v01f01_pm.wav', seconds=1.5)
    fx.audio(src / 'myd_123456_v01f01_em.wav', seconds=1.5, tone_hz=880)
    fx.audio(src / 'sub' / 'myd_123456_v01f02_pm.wav', seconds=1, channels=1, rate=48000)
    fx.audio(src / 'sub' / 'myd_123456_v01f02_em.wav', seconds=1, channels=1, rate=48000)
    (src / 'myd_123456_v01f01.cue').write_text('FILE "x.wav" WAVE\n  TRACK 01 AUDIO\n')
    (src / 'myd_123456_v01f01.csv').write_text('track,title\n1,one\n')
    (src / '._myd_123456_v01f01_pm.wav').write_bytes(b'\x00\x05\x16\x07appledouble')
    (sb / 'dest').mkdir()


def _existing_flacs(sb: Path):
    """WAV with a sibling FLAC (skip transcode), pre-made PM/EM FLACs (copied), 44.1 kHz EM (native SC rate)."""
    src = sb / 'src' / 'myd_222222'
    fx.audio(src / 'myd_222222_v01f01_pm.wav', seconds=1, rate=44100, codec='pcm_s16le')
    fx.audio(src / 'myd_222222_v01f01_pm.flac', seconds=1, rate=44100, codec='flac')
    fx.audio(src / 'myd_222222_v01f01_em.flac', seconds=1, rate=44100, codec='flac')
    (sb / 'dest').mkdir()


def _float(sb: Path):
    src = sb / 'src' / 'myd_333333'
    fx.audio(src / 'myd_333333_v01f01_pm.wav', seconds=1, codec='pcm_f32le')
    fx.audio(src / 'myd_333333_v01f01_em.wav', seconds=1, codec='pcm_f32le')
    (sb / 'dest').mkdir()


def _iso(sb: Path):
    src = sb / 'src' / 'myd_444444'
    (src).mkdir(parents=True)
    (src / 'myd_444444_v01f01_pm.iso').write_bytes(b'ISO9660' * 300)
    (sb / 'dest').mkdir()


def _minidisc(sb: Path):
    src = sb / 'src' / 'myd_555555'
    fxa.fake_aea(src / 'myd_555555_v01f01r01_pm.aea')
    fx.audio(src / 'myd_555555_v01f01r01_em.wav', seconds=1, rate=44100, codec='pcm_s16le')
    fx.audio(src / 'myd_555555_v01f01r02_pm.flac', seconds=1, rate=44100, codec='flac')
    fx.audio(src / 'myd_555555_v01f01r02_em.flac', seconds=1, rate=44100, codec='flac')
    fx.audio(src / 'myd_555555_v01f01r03_em.wav', seconds=1, rate=44100, codec='pcm_s16le')
    fx.audio(src / 'myd_555555_v01f01r03_em.flac', seconds=1, rate=44100, codec='flac', tone_hz=660)
    (src / 'myd_555555_v01f01.csv').write_text('track,title\n1,one\n')
    (sb / 'dest').mkdir()


def _mismatch(sb: Path):
    src = sb / 'src' / 'myd_666666'
    fx.audio(src / 'myd_666666_v01f01_pm.wav', seconds=1)
    fx.audio(src / 'myd_666666_v01f02_em.wav', seconds=1)
    (sb / 'dest').mkdir()


def _args(name):
    return lambda sb: ['-s', str(sb / 'src' / name), '-d', str(sb / 'dest')]


SCENARIOS = [
    {'name': 'audio_processing-standard', 'module': M, 'setup': _standard, 'args': _args('myd_123456'),
     'env': fxa.NO_TQDM},
    {'name': 'audio_processing-existing-flacs', 'module': M, 'setup': _existing_flacs, 'args': _args('myd_222222'),
     'env': fxa.NO_TQDM},
    {'name': 'audio_processing-float-fallback', 'module': M, 'setup': _float, 'args': _args('myd_333333'),
     'env': fxa.NO_TQDM},
    {'name': 'audio_processing-iso-data-disc', 'module': M, 'setup': _iso, 'args': _args('myd_444444'),
     'env': fxa.NO_TQDM},
    {'name': 'audio_processing-minidisc', 'module': M, 'setup': _minidisc, 'args': _args('myd_555555'),
     'env': fxa.NO_TQDM},
    {'name': 'audio_processing-mismatch-exit1', 'module': M, 'setup': _mismatch, 'args': _args('myd_666666'),
     'env': fxa.NO_TQDM},
]
