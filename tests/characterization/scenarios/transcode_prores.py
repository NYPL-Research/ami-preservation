"""Scenarios for transcode_prores.py (MKV/MOV/MP4 → ProRes HQ MOV, optional SD→HD pillarbox)."""
from pathlib import Path
import fixtures as fx

PM = 'myh_123456_v01_pm'


def _one(sb: Path):
    fx.video(sb / 'in' / f'{PM}.mkv', standard=fx.NTSC, seconds=1)


def _short(sb: Path):
    # 12 frames: the --hd recipe upscales to 1920x1080, and a short input keeps the encode under
    # ffmpeg's 0.5 s stats period so the progress-line count in stderr stays stable.
    fx.video(sb / 'in' / f'{PM}.mkv', standard=fx.NTSC, seconds=0.4)


def _dir(sb: Path):
    d = sb / 'in'
    fx.video(d / f'{PM}.mkv', standard=fx.NTSC, seconds=1)
    fx.video(d / 'sub' / 'myh_222222_v01_sc.mp4', standard=fx.NTSC_480, seconds=1, container='mp4', vcodec='libx264')
    fx.video(d / 'myh_333333_v01_prores.mov', standard=fx.NTSC, seconds=1, container='mov', vcodec='prores')
    (d / 'notes.txt').write_text('ignored')


def _video_only(sb: Path):
    fx.video(sb / 'in' / 'myh_444444_v01_mz.mov', standard=fx.NTSC, seconds=1, container='mov',
             vcodec='prores', audio_streams=0)


SCENARIOS = [
    {'name': 'transcode_prores-file', 'module': 'transcode_prores', 'setup': _one,
     'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv'), '-o', str(sb / 'out')]},
    {'name': 'transcode_prores-file-hd', 'module': 'transcode_prores', 'setup': _short,
     'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv'), '-o', str(sb / 'out'), '--hd']},
    # Directory (recursive): skips *_prores files and non-media; _pm suffix stripped from output names.
    {'name': 'transcode_prores-directory', 'module': 'transcode_prores', 'setup': _dir,
     'args': lambda sb: ['-i', str(sb / 'in'), '-o', str(sb / 'out')]},
    # No audio stream (0:a? optional map).
    {'name': 'transcode_prores-video-only', 'module': 'transcode_prores', 'setup': _video_only,
     'args': lambda sb: ['-i', str(sb / 'in' / 'myh_444444_v01_mz.mov'), '-o', str(sb / 'out')]},
    # Unsupported extension → warning, nothing to do.
    {'name': 'transcode_prores-unsupported', 'module': 'transcode_prores',
     'setup': lambda sb: (sb / 'clip.avi').write_text('x'),
     'args': lambda sb: ['-i', str(sb / 'clip.avi'), '-o', str(sb / 'out')]},
]
