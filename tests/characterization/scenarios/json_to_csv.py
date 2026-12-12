"""Scenarios for json_to_csv.py (flatten a tree of JSON sidecars into one CSV)."""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'json_to_csv'


def _jsons(sb: Path):
    d = sb / 'jsons'
    fb.video_object(d / 'bag1', '123456')
    fb.audio_object(d / 'bag2', '234567')
    for media in list(d.rglob('*.mkv')) + list(d.rglob('*.mp4')) + list(d.rglob('*.flac')):
        media.unlink()
    fb.write_text(d / 'broken' / 'myd_999999_v01_pm.json', '{"asset": ')


SCENARIOS = [
    # Pool workers print the decode error; unbuffered output keeps it from being lost when the
    # pool is terminated (with buffering it appears only some of the time).
    {'name': f'{M}-tree', 'module': M, 'setup': _jsons, 'env': {'PYTHONUNBUFFERED': '1'},
     'args': lambda sb: ['-i', str(sb / 'jsons'), '-o', str(sb / 'out.csv')]},
]
