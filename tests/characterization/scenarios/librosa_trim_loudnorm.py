"""Scenarios for librosa_trim_loudnorm.py (librosa/numpy silence detection + dual-mono topology ->
ffmpeg trim -> two-pass loudnorm). EditMasters path = source path with 'PreservationMasters' replaced.

Test media are a few seconds long, so --min-content-duration is lowered where a real trim is wanted;
the default (10 s) path is covered by the safety-skip scenario.
"""
from pathlib import Path
import fixtures_audio_extra as fxa

M = 'librosa_trim_loudnorm'
PM_DIR = 'myd_123456/PreservationMasters'
SHORT = ['--min-content-duration', '0.5', '--padding', '0.5']


def _dual_mono_wav(sb: Path):
    fxa.noisy_tone(sb / PM_DIR / 'myd_123456_v01f01_pm.wav', seconds=2, silence_head=1, silence_tail=1)


def _mixed(sb: Path):
    _dual_mono_wav(sb)
    fxa.noisy_tone(sb / PM_DIR / 'myd_123456_v01f02_pm.flac', seconds=2, silence_head=1, silence_tail=1,
                   codec='flac', rate=48000, stereo_mode='stereo')
    fxa.noisy_tone(sb / PM_DIR / 'myd_123456_v01f03_pm.wav', seconds=2, silence_head=0.5, silence_tail=1.5,
                   channels=1, rate=48000, codec='pcm_s16le')


def _args(*extra):
    return lambda sb: ['-i', str(sb / PM_DIR), *extra]


SCENARIOS = [
    {'name': 'librosa_trim_loudnorm-full-pipeline', 'module': M, 'setup': _mixed, 'args': _args(*SHORT)},
    {'name': 'librosa_trim_loudnorm-trim-only-sum-mono', 'module': M, 'setup': _mixed,
     'args': _args(*SHORT, '--trim-only', '--sum-mono')},
    {'name': 'librosa_trim_loudnorm-preview-stats-multiband', 'module': M, 'setup': _mixed,
     'args': _args(*SHORT, '--preview', '--show-stats', '--use-multiband', '--adaptive-threshold',
                   '--adaptive-padding', '--min-padding', '0.2')},
    {'name': 'librosa_trim_loudnorm-dry-run', 'module': M, 'setup': _dual_mono_wav,
     'args': _args(*SHORT, '--dry-run', '--noise-scan-duration', '2', '--headroom', '6')},
    {'name': 'librosa_trim_loudnorm-safety-skip-defaults', 'module': M, 'setup': _dual_mono_wav, 'args': _args()},
    {'name': 'librosa_trim_loudnorm-force-custom-targets', 'module': M, 'setup': _dual_mono_wav,
     'args': _args('--force', '--max-trim-percent', '5', '--target-I', '-23', '--target-LRA', '5',
                   '--target-TP', '-1', '--content-score-min', '1', '--flux-sensitivity', '1.0',
                   '--centroid-threshold', '100', '--min-silence-duration', '0.2', '--min-snr', '50',
                   '--min-flux-avg', '0.5')},
    {'name': 'librosa_trim_loudnorm-no-files-exit1', 'module': M,
     'setup': lambda sb: (sb / PM_DIR).mkdir(parents=True), 'args': _args()},
]
