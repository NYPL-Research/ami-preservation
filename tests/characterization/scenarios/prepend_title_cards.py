"""Scenarios for prepend_title_cards.py (NYPL/LPA/Schomburg title cards + fades before a video).

The encoding scenarios are DISABLED (DISABLED_SCENARIOS) until the harness changes:
  * Every run encodes 5.5 s per title card from the repo's 4096x3112 PNGs, which takes several
    seconds; ffmpeg prints a progress line per 0.5 s stats period, and the harness keeps each one
    as a separate <PROGRESS> line, so their count (and the stderr diff) varies with machine load.
    Fix: collapse consecutive <PROGRESS> lines in Normalizer.text.
  * The harness pattern for `fps=` swallows the rest of the argument, so the whole
    -filter_complex graph (the part of this script most worth pinning) is recorded as
    "[0:v]fps=<N>". Fix: limit that pattern to the number, e.g. r'\b(fps|...)=\s*[\d.:N/A-]+'.
"""
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe

ANAMORPHIC_NTSC = (720, 480, '30000/1001', '853/720', 'bt')
ANAMORPHIC_PAL = (720, 576, '25', '64/45', 'tb')
HD_SMALL = (1920, 1080, '30000/1001', '1/1', 'progressive')


def _myh_mp4(sb: Path):
    fx.video(sb / 'in' / 'myh_123456_v01_sc.mp4', standard=fx.NTSC_480, seconds=1, container='mp4', vcodec='libx264')


def _mao_mov(sb: Path):
    fx.video(sb / 'in' / 'mao_234567_v01_mz.mov', standard=fx.NTSC, seconds=1, container='mov', vcodec='prores')


def _scb_anamorphic_two_audio(sb: Path):
    # Needs SAR stored exactly as 853:720 (fx.video's setsar would round it to 77:65).
    fxe.exact_sar_mov(sb / 'in' / 'scb_345678_v01_mz.mov', standard=ANAMORPHIC_NTSC, audio_streams=2)


def _pal_anamorphic(sb: Path):
    fx.video(sb / 'in' / 'xyz_456789_v01_mz.mov', standard=ANAMORPHIC_PAL, seconds=1, container='mov', vcodec='prores')


def _hd(sb: Path):
    fx.video(sb / 'in' / 'myd_567890_v01_sc.mp4', standard=HD_SMALL, seconds=1, container='mp4', vcodec='libx264')


def _dir(sb: Path):
    d = sb / 'in'
    fx.video(d / 'scd_111111_v01_sc.mp4', standard=fx.NTSC_480, seconds=1, container='mp4', vcodec='libx264')
    fx.video(d / 'mym_222222_v01_mz.mov', standard=fx.NTSC, seconds=1, container='mov', vcodec='prores')
    fx.video(d / 'myh_333333_v01_pm.mkv', standard=fx.NTSC, seconds=1)  # .mkv ignored in directory mode


def _f(name, *extra):
    return lambda sb: ['-f', str(sb / 'in' / name), *extra]


DISABLED_SCENARIOS = [
    # myh → NYPL + LPA cards with xfade; generic SD branch; MP4 → libx264/aac.
    {'name': 'prepend_title_cards-myh-mp4', 'module': 'prepend_title_cards', 'setup': _myh_mp4,
     'args': _f('myh_123456_v01_sc.mp4')},
    # mao → single NYPL card; MOV → ProRes/PCM; --asset drawtext overlay.
    {'name': 'prepend_title_cards-mao-mov-asset', 'module': 'prepend_title_cards', 'setup': _mao_mov,
     'args': _f('mao_234567_v01_mz.mov', '-a')},
    # scb → NYPL + Schomburg; 720x480 SAR 853:720 branch; two audio streams.
    {'name': 'prepend_title_cards-scb-anamorphic-2audio', 'module': 'prepend_title_cards',
     'setup': _scb_anamorphic_two_audio, 'args': _f('scb_345678_v01_mz.mov')},
    # Unknown prefix → NYPL only; 720x576 SAR 64:45 branch.
    {'name': 'prepend_title_cards-pal-anamorphic', 'module': 'prepend_title_cards', 'setup': _pal_anamorphic,
     'args': _f('xyz_456789_v01_mz.mov')},
    # 1920x1080 branch (pillarboxed cards), with --asset.
    {'name': 'prepend_title_cards-hd-asset', 'module': 'prepend_title_cards', 'setup': _hd,
     'args': _f('myd_567890_v01_sc.mp4', '--asset'), 'timeout': 900},
    # Directory mode: MP4 + MOV processed in sorted order, MKV ignored.
    {'name': 'prepend_title_cards-directory', 'module': 'prepend_title_cards', 'setup': _dir,
     'args': lambda sb: ['-d', str(sb / 'in')]},
]

SCENARIOS = [
    {'name': 'prepend_title_cards-empty-directory', 'module': 'prepend_title_cards',
     'setup': lambda sb: (sb / 'in').mkdir(), 'args': lambda sb: ['-d', str(sb / 'in')]},
    {'name': 'prepend_title_cards-no-args', 'module': 'prepend_title_cards', 'setup': lambda sb: None,
     'args': lambda sb: []},
]

# Re-enabled after the harness normalization upgrade (progress lines, fps=, temp names, dates).
SCENARIOS = SCENARIOS + DISABLED_SCENARIOS
DISABLED_SCENARIOS = []
