"""Scenarios for mediaconch_policy_comparison.py (rules x policies table to CSV/XLSX + plotly heatmap).

fig.show() serves the heatmap from a one-shot local HTTP server and opens $BROWSER; the scenario
points $BROWSER at a stub that fetches the page in the background (127.0.0.1 only, no window).
"""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'mediaconch_policy_comparison'
NAMES = ['2024_video_PM.xml', '2024_video_SC.xml', '2024_audio_analog.xml']
ENV = {'BROWSER': fb.FAKE_BROWSER}


def _setup(sb: Path):
    fb.copy_policies(sb / 'policies', NAMES)
    fb.write_text(sb / 'policies' / 'README.txt', 'not a policy')


SCENARIOS = [
    {'name': f'{M}-csv', 'module': M, 'setup': _setup, 'env': ENV,
     'args': lambda sb: ['-i', str(sb / 'policies'), '-o', str(sb / 'comparison.csv')]},
    {'name': f'{M}-unsupported-ext', 'module': M, 'setup': _setup, 'env': ENV,
     'args': lambda sb: ['-i', str(sb / 'policies'), '-o', str(sb / 'comparison.txt')]},
]
