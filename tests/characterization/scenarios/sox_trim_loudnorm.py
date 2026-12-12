"""Scenarios for sox_trim_loudnorm.py (ffmpeg volumedetect -> SoX silence trim/pad -> two-pass loudnorm
-> optional arnndn denoise). EditMasters path = source path with 'PreservationMasters' replaced.

Not covered with a real model: --denoise needs ./arnndn-models/bd.rnnn (not in the repo/network);
covered instead: model missing, and a placeholder model file (ffmpeg rejects it).
"""
from pathlib import Path
import fixtures_audio_extra as fxa

M = 'sox_trim_loudnorm'
PM_DIR = 'myd_123456/PreservationMasters'


def _wav(sb: Path):
    fxa.noisy_tone(sb / PM_DIR / 'myd_123456_v01f01_pm.wav', seconds=1, silence_head=1, silence_tail=1)
    fxa.noisy_tone(sb / PM_DIR / 'myd_123456_v01f02_pm.wav', seconds=1, silence_head=1, silence_tail=1,
                   channels=1, rate=48000, noise_amp=0.0005, tone_amp=1.0)


def _quiet(sb: Path):
    """Quiet mono tone: the 'noise floor' (mean_volume of the whole head, program included) puts the SoX
    threshold above the tone, so everything is trimmed; loudnorm then measures -inf and pass 2 fails."""
    fxa.noisy_tone(sb / PM_DIR / 'myd_123456_v01f02_pm.wav', seconds=1, silence_head=0.5, silence_tail=0.5,
                   channels=1, rate=48000, noise_amp=0.0005)


def _flac(sb: Path):
    fxa.noisy_tone(sb / PM_DIR / 'myd_123456_v01f01_pm.flac', seconds=1, silence_head=1, silence_tail=1,
                   codec='flac', rate=48000, stereo_mode='stereo')


def _bogus_model(sb: Path):
    _wav(sb)
    (sb / 'arnndn-models').mkdir()
    (sb / 'arnndn-models' / 'bd.rnnn').write_text('not a real rnnoise model\n')


def _args(*extra):
    return lambda sb: ['-s', str(sb / PM_DIR), *extra]


SCENARIOS = [
    {'name': 'sox_trim_loudnorm-wav-defaults', 'module': M, 'setup': _wav, 'args': _args()},
    {'name': 'sox_trim_loudnorm-flac-custom', 'module': M, 'setup': _flac,
     'args': _args('--padding', '0.5', '--headroom', '6', '--silence-duration', '0.2',
                   '--noise-scan-duration', '1', '--target-I', '-23', '--target-LRA', '5',
                   '--target-TP', '-1', '--verbose')},
    {'name': 'sox_trim_loudnorm-dry-run', 'module': M, 'setup': _wav, 'args': _args('--dry-run', '--denoise')},
    {'name': 'sox_trim_loudnorm-denoise-no-model', 'module': M, 'setup': _wav, 'args': _args('--denoise')},
    {'name': 'sox_trim_loudnorm-denoise-bogus-model', 'module': M, 'setup': _bogus_model,
     'args': _args('--denoise', '--padding', '0.25')},
    {'name': 'sox_trim_loudnorm-quiet-trimmed-to-silence', 'module': M, 'setup': _quiet, 'args': _args()},
    {'name': 'sox_trim_loudnorm-no-files-exit1', 'module': M,
     'setup': lambda sb: (sb / PM_DIR).mkdir(parents=True), 'args': _args()},
    {'name': 'sox_trim_loudnorm-source-without-pm-folder', 'module': M,
     'setup': lambda sb: fxa.noisy_tone(sb / 'flat' / 'myd_654321_v01f01_pm.wav', seconds=1, silence_head=1,
                                        silence_tail=1, rate=48000),
     'args': lambda sb: ['-s', str(sb / 'flat'), '--padding', '0.5']},
]
