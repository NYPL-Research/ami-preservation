"""Scenarios for qc_audio.py (ffprobe astats/ebur128/aphasemeter, ffmpeg aspectralstats/silencedetect -> CSV).

Always passes -o into the sandbox (the default output dir is ~/Desktop).
KNOWN NONDETERMINISM: the report is named audioqc_report_<YYYY-MM-DD_HH-MM-SS>.csv (and the -v folder
<YYYY-MM-DD_HH-MM-SS>_visualizations); the harness normalizes the date but not '_HH-MM-SS', so file
names and the 'Report saved to' line differ between runs a second or more apart.
"""
from pathlib import Path
import fixtures as fx
import fixtures_audio_extra as fxa

M = 'qc_audio'


def _batch(sb: Path):
    d = sb / 'batch'
    fxa.noisy_tone(d / 'myd_111111_v01f01_pm.wav', seconds=1, silence_head=1, silence_tail=1)
    fx.audio(d / 'myd_111111_v01f01_em.flac', seconds=2, rate=48000, codec='flac', channels=1)
    fx.audio(d / 'sub' / 'myd_222222_v01f01_pm.wav', seconds=2, active='left')            # one dead channel
    fxa.noisy_tone(d / 'sub' / 'myd_222222_v01f01_em.wav', seconds=2, stereo_mode='stereo', tone_amp=7.0)
    fx.audio(d / "it's quoted.WAV", seconds=1, rate=44100, codec='pcm_s16le')
    (d / 'notes.txt').write_text('ignored')


def _with_config(sb: Path):
    _batch(sb)
    fx.write_json(sb / 'qc.json', {'max_lufs': -30.0, 'silence_threshold_db': -40.0,
                                   'silence_duration_threshold': 0.3, 'phase_correlation_min': 0.95})


def _single(sb: Path):
    fx.audio(sb / 'one' / 'myd_333333_v01f01_pm.wav', seconds=1, rate=48000)


SCENARIOS = [
    {'name': 'qc_audio-directory', 'module': M, 'setup': _batch,
     'args': lambda sb: [str(sb / 'batch'), '-o', str(sb / 'reports')]},
    {'name': 'qc_audio-compare-pairs-config', 'module': M, 'setup': _with_config,
     'args': lambda sb: [str(sb / 'batch'), '-o', str(sb / 'reports'), '--compare-pairs',
                         '-c', str(sb / 'qc.json')]},
    {'name': 'qc_audio-file-visualize', 'size_insensitive': ['*.png'], 'module': M, 'setup': _single,
     'args': lambda sb: [str(sb / 'one' / 'myd_333333_v01f01_pm.wav'), '-o', str(sb / 'reports'), '-v']},
    {'name': 'qc_audio-no-files-exit1', 'module': M, 'setup': lambda sb: (sb / 'empty').mkdir(),
     'args': lambda sb: [str(sb / 'empty'), '-o', str(sb / 'reports')]},
]

# qc_audio links each file under a plain name in a random temp folder (qc_audio_XXXXXXXX) so paths
# with apostrophes etc. survive ffmpeg's filter graph; mask the random part.
for _s in SCENARIOS:
    _s.setdefault('extra_patterns', []).append((r'qc_audio_[a-z0-9_]{8}', 'qc_audio_<RAND>'))

