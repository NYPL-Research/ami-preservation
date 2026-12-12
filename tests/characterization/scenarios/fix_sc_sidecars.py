"""Scenarios for fix_sc_sidecars.py (append _sc to technical.filename in SC sidecars, refresh manifests)."""
import json
from pathlib import Path

import fixtures_bags_extra as fb

M = 'fix_sc_sidecars'


def _broken_sc_bag(parent: Path, ami_id: str) -> Path:
    bag = parent / ami_id
    fb.video_object(bag / 'data', ami_id)
    sc = bag / 'data/ServiceCopies' / f'myd_{ami_id}_v01_sc.json'
    data = json.loads(sc.read_text())
    data['technical']['filename'] = f'myd_{ami_id}_v01'           # the vendor bug being fixed
    sc.write_text(json.dumps(data, indent=4) + '\n')
    return fb.make_bag(bag)


def _single(sb: Path):
    _broken_sc_bag(sb, '123456')


def _parent(sb: Path):
    d = sb / 'bags'
    _broken_sc_bag(d, '123456')
    fb.video_bag(d, '345678')                                      # already correct
    fb.audio_bag(d, '234567')                                      # no SC at all
    (d / 'not_a_bag').mkdir()
    fb.fix_mtimes(d)


SCENARIOS = [
    {'name': f'{M}-single-bag', 'module': M, 'setup': _single,
     'args': lambda sb: ['-i', str(sb / '123456')]},
    {'name': f'{M}-parent-dir', 'module': M, 'setup': _parent,
     'args': lambda sb: ['-i', str(sb / 'bags')]},
    {'name': f'{M}-no-bags', 'module': M, 'setup': lambda sb: (sb / 'empty').mkdir(),
     'args': lambda sb: ['-i', str(sb / 'empty')]},
    {'name': f'{M}-missing-path', 'module': M, 'setup': lambda sb: None,
     'args': lambda sb: ['-i', str(sb / 'nope')]},
]
