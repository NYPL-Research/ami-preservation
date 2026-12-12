"""Scenarios for trim_colorbars.py (head color-bar detection + FFmpeg trim)."""
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe

PM = 'myh_123456_v01_pm'
# Small frames keep the exact-trim re-encodes well under ffmpeg's 0.5 s stats period, so the number
# of progress lines in stderr is stable (the harness keeps each progress line, and their count
# depends on encode speed at SD/HD sizes). Detection still finds the 3 s bars → content boundary.
SMALL_NTSC = (192, 144, '30000/1001', '1/1', 'bt')
SMALL_PROG = (192, 144, '30000/1001', '1/1', 'progressive')
SMALL_PAL = (160, 128, '25', '1/1', 'tb')


def _bars_mkv(sb: Path):
    fxe.bars_then_content(sb / 'in' / f'{PM}.mkv', standard=SMALL_NTSC)


def _bars_prores(sb: Path):
    fxe.bars_then_content(sb / 'in' / 'myh_123456_v01_mz.mov', standard=SMALL_NTSC, container='mov', vcodec='prores')


def _bars_mp4(sb: Path):
    fxe.bars_then_content(sb / 'in' / 'myh_123456_v01_sc.mp4', standard=SMALL_PROG, container='mp4', vcodec='libx264')


def _dir(sb: Path):
    d = sb / 'in'
    fxe.bars_then_content(d / f'{PM}.mkv', standard=SMALL_NTSC)
    fxe.bars_then_content(d / 'myh_222222_v01_pm.mkv', standard=SMALL_PAL, bars_seconds=0)  # no bars → untouched
    (d / 'notes.txt').write_text('not video')


SCENARIOS = [
    # Stream-copy trim of an intra-frame (FFV1) file, output beside the input.
    {'name': 'trim_colorbars-ffv1-streamcopy', 'module': 'trim_colorbars', 'setup': _bars_mkv,
     'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv')]},
    # --exact-trim: decode/re-encode with FFV1 recipe; --output-dir + --verbose debug logging.
    {'name': 'trim_colorbars-ffv1-exact-outdir', 'module': 'trim_colorbars', 'setup': _bars_mkv,
     'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv'), '--exact-trim', '-o', str(sb / 'out'), '-v']},
    # --dry-run: detection only, logs the would-be command.
    {'name': 'trim_colorbars-dry-run', 'module': 'trim_colorbars', 'setup': _bars_mkv,
     'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv'), '--dry-run']},
    # ProRes MOV, exact trim → prores_ks re-encode recipe; --trim-padding.
    {'name': 'trim_colorbars-prores-exact-padding', 'module': 'trim_colorbars', 'setup': _bars_prores,
     'args': lambda sb: ['-i', str(sb / 'in' / 'myh_123456_v01_mz.mov'), '--exact-trim', '--trim-padding', '0.5']},
    # H.264 MP4 stream copy → predictive codec keyframe-snapping path.
    {'name': 'trim_colorbars-h264-keyframe-snap', 'module': 'trim_colorbars', 'setup': _bars_mp4,
     'args': lambda sb: ['-i', str(sb / 'in' / 'myh_123456_v01_sc.mp4')]},
    # H.264 MP4 exact trim → libx264 re-encode recipe.
    {'name': 'trim_colorbars-h264-exact', 'module': 'trim_colorbars', 'setup': _bars_mp4,
     'args': lambda sb: ['-i', str(sb / 'in' / 'myh_123456_v01_sc.mp4'), '--exact-trim', '-o', str(sb / 'out')]},
    # Directory: one file with bars, one without (no trim), non-video ignored; options passed.
    {'name': 'trim_colorbars-directory', 'module': 'trim_colorbars', 'setup': _dir,
     'args': lambda sb: ['-i', str(sb / 'in'), '-o', str(sb / 'out'), '--min-bar-duration', '1.5',
                         '--max-head-scan', '60']},
    # Missing input path → error exit.
    {'name': 'trim_colorbars-missing-input', 'module': 'trim_colorbars', 'setup': lambda sb: None,
     'args': lambda sb: ['-i', str(sb / 'nope.mkv')]},
]

# --max-head-scan shorter than the bars: detection stops before the bars end (option now takes effect).
SCENARIOS.append({'name': 'trim_colorbars-dry-run-short-scan', 'module': 'trim_colorbars', 'setup': _bars_mkv,
                  'args': lambda sb: ['-i', str(sb / 'in' / f'{PM}.mkv'), '--dry-run', '--max-head-scan', '2']})
