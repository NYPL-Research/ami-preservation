"""Scenarios for video_processing.py (service copies, framemd5, file moves, MediaInfo CSV)."""
from pathlib import Path
import fixtures as fx

PM = 'myh_123456_v01_pm'


def _ntsc(sb: Path):
    d = sb / 'batch'
    fx.video(d / f'{PM}.mkv', standard=fx.NTSC)
    (d / f'{PM}.log').write_text('capture log')
    (d / f'{PM}.xml').write_text('<xml/>')
    (d / '.DS_Store').write_text('junk')


def _pal_left(sb: Path):
    fx.video(sb / 'batch' / f'{PM}.mkv', standard=fx.PAL, active_audio='left')


def _auto_pan(sb: Path):
    fx.video(sb / 'batch' / f'{PM}.mkv', standard=fx.NTSC, active_audio='right', seconds=3)


def _hd_mov(sb: Path):
    fx.video(sb / 'batch' / 'myh_222222_v01_pm.mov', standard=fx.HD, container='mov', vcodec='prores')


def _parts(sb: Path):
    d = sb / 'batch'
    fx.video(d / f'{PM}_part1.mkv', standard=fx.NTSC, seconds=1)
    fx.video(d / f'{PM}_part2.mkv', standard=fx.NTSC, seconds=1, pattern='testsrc')
    fx.video(d / 'myh_333333_v01_pm_part1.mkv', standard=fx.NTSC, seconds=1)


def _hdv(sb: Path):
    fx.video(sb / 'batch' / 'myh_444444_v01_pm.m2t', standard=(1440, 1080, '30000/1001', '4/3', 'tb'),
             container='m2t', vcodec='mpeg2')


def _bars(sb: Path):
    fx.video(sb / 'batch' / f'{PM}.mkv', standard=fx.NTSC, bars_seconds=4, seconds=3, pattern='mandelbrot')


def _args(*extra):
    return lambda sb: ['-i', str(sb / 'batch'), *extra]


SCENARIOS = [
    {'name': 'video_processing-ntsc-csv', 'module': 'video_processing', 'setup': _ntsc,
     'args': lambda sb: ['-i', str(sb / 'batch'), '-o', str(sb / 'mediainfo.csv')]},
    {'name': 'video_processing-pal-left-16x9', 'module': 'video_processing', 'setup': _pal_left,
     'args': _args('-p', 'left', '--force-16x9')},
    {'name': 'video_processing-auto-pan', 'module': 'video_processing', 'setup': _auto_pan,
     'args': _args('-p', 'auto'), 'unordered_commands': True},  # ffmpeg | ltcdump: log order varies
    {'name': 'video_processing-hd-mov', 'module': 'video_processing', 'setup': _hd_mov, 'args': _args()},
    {'name': 'video_processing-parts', 'module': 'video_processing', 'setup': _parts, 'args': _args()},
    {'name': 'video_processing-hdv', 'module': 'video_processing', 'setup': _hdv, 'args': _args()},
    {'name': 'video_processing-trim-colorbars', 'module': 'video_processing', 'setup': _bars,
     'args': _args('--trim-colorbars')},
]

# -p auto with real LTC on the right channel: the right channel is dropped, left used on both sides.
import fixtures_audio_extra as _fxa
SCENARIOS.append({'name': 'video_processing-auto-pan-ltc', 'module': 'video_processing',
                  'setup': lambda sb: _fxa.ltc_stereo(sb / 'batch' / f'{PM}.mkv', video=True),
                  'args': _args('-p', 'auto'), 'timeout': 300,
                  'unordered_commands': True})  # ffmpeg | ltcdump start together: log order varies
