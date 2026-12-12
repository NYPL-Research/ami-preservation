"""Scenarios for audio_processing_parallel.py (like audio_processing, but parallel AAC service copies
with per-file ServiceCopies/*.ffmpeg.log files and --sc-workers).

Not covered: -t/--transcribe (loads a Whisper model; heavy compute).
tqdm is disabled via env (progress rates are timing-dependent).
"""
from pathlib import Path
import fixtures as fx
import fixtures_audio_extra as fxa

M = 'audio_processing_parallel'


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


def _many(sb: Path):
    """Four EM files so two SC workers really run concurrently."""
    src = sb / 'src' / 'myd_777777'
    for n in range(1, 5):
        fx.audio(src / f'myd_777777_v01f0{n}_pm.wav', seconds=1, rate=44100, codec='pcm_s16le')
        fx.audio(src / f'myd_777777_v01f0{n}_em.wav', seconds=1, rate=44100, codec='pcm_s16le')
    (sb / 'dest').mkdir()


def _existing_flacs(sb: Path):
    """Unlike the serial script, sibling FLACs do not skip transcoding and pre-made FLACs are not copied."""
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


def _minidisc(sb: Path):
    src = sb / 'src' / 'myd_555555'
    fxa.fake_aea(src / 'myd_555555_v01f01r01_pm.aea')
    fx.audio(src / 'myd_555555_v01f01r01_em.wav', seconds=1, rate=44100, codec='pcm_s16le')
    fx.audio(src / 'myd_555555_v01f01r02_pm.flac', seconds=1, rate=44100, codec='flac')
    fx.audio(src / 'myd_555555_v01f01r02_em.flac', seconds=1, rate=44100, codec='flac')
    (src / 'myd_555555_v01f01.csv').write_text('track,title\n1,one\n')
    (sb / 'dest').mkdir()


def _iso(sb: Path):
    src = sb / 'src' / 'myd_444444'
    src.mkdir(parents=True)
    (src / 'myd_444444_v01f01_pm.iso').write_bytes(b'ISO9660' * 300)
    (sb / 'dest').mkdir()


def _args(name, *extra):
    return lambda sb: ['-i', str(sb / 'src' / name), '-o', str(sb / 'dest'), *extra]


SCENARIOS = [
    {'name': 'audio_processing_parallel-standard-1worker', 'module': M, 'setup': _standard,
     'args': _args('myd_123456', '--sc-workers', '1'), 'env': fxa.NO_TQDM},
    {'name': 'audio_processing_parallel-2workers', 'unordered_commands': True, 'module': M, 'setup': _many,
     'args': _args('myd_777777', '--sc-workers', '2'), 'env': fxa.NO_TQDM},
    {'name': 'audio_processing_parallel-existing-flacs', 'module': M, 'setup': _existing_flacs,
     'args': _args('myd_222222', '--sc-workers', '1'), 'env': fxa.NO_TQDM},
    {'name': 'audio_processing_parallel-float', 'module': M, 'setup': _float,
     'args': _args('myd_333333', '--sc-workers', '1'), 'env': fxa.NO_TQDM},
    {'name': 'audio_processing_parallel-minidisc', 'module': M, 'setup': _minidisc,
     'args': _args('myd_555555', '--sc-workers', '1'), 'env': fxa.NO_TQDM},
    {'name': 'audio_processing_parallel-iso-default-workers', 'module': M, 'setup': _iso,
     'args': _args('myd_444444'), 'env': fxa.NO_TQDM},
]
