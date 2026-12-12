"""Scenarios for mediaconch_policy_rule_updater.py (rename/re-operator/re-value one rule across policies)."""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'mediaconch_policy_rule_updater'
NAMES = ['2024_video_PM.xml', '2024_video_SC.xml', '2024_audio_analog.xml']


def _setup(sb: Path):
    fb.copy_policies(sb / 'policies', NAMES)


SCENARIOS = [
    {'name': f'{M}-update-all-fields', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'policies'), '-r', 'Video/Width is 720',
                         '-n', 'Video/Width is 720 or 1920', '--operator', '>=', '-v', '720']},
    {'name': f'{M}-rule-not-found', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'policies'), '-r', 'No such rule', '-v', 'x']},
]
