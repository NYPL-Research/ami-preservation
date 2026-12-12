"""Scenarios for unbag_objects.py (flatten object bags back into role folders, delete BagIt residue)."""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'unbag_objects'


def _bags(sb: Path):
    d = sb / 'shipment'
    fb.video_bag(d / 'Video', '123456')
    b = fb.audio_bag(d / 'Audio', '234567')
    fb.write_text(b / 'data/PreservationMasters/myd_234567_v01_pm.cue', 'FILE "myd_234567_v01_pm.flac" WAVE\n')
    fb.write_text(b / 'data/Images/myd_234567_v01_assetfront.jpg', 'jpeg bytes')
    fb.write_text(b / 'tags/myd_234567_v01_pm.flac.md5', 'abc')          # not mapped: stays in place
    fb.write_text(b / 'data/.DS_Store', 'junk')
    fb.write_text(b / 'data/PreservationMasters/._myd_234567_v01_pm.flac', 'appledouble')
    fb.fix_mtimes(d)


SCENARIOS = [
    {'name': f'{M}-two-bags', 'module': M, 'setup': _bags,
     'args': lambda sb: ['-i', str(sb / 'shipment')]},
    {'name': f'{M}-missing-directory', 'module': M, 'setup': lambda sb: None,
     'args': lambda sb: ['-i', str(sb / 'nope')]},
]
