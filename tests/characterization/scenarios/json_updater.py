"""Scenarios for json_updater.py (-m MediaInfo refresh, -k interactive key update, -c bag checksums)."""
import json
from pathlib import Path

import fixtures_bags_extra as fb

M = 'json_updater'


def _stale(path: Path):
    """Simulate a sidecar written before the media was re-transcoded."""
    data = json.loads(path.read_text())
    data['technical'].update({'fileSize': {'measure': 1, 'unit': 'B'}, 'dateCreated': '2020-01-01',
                              'durationMilli': {'measure': 1, 'unit': 'ms'}, 'durationHuman': '00:00:00.001',
                              'fileFormat': 'old', 'filename': 'wrong', 'extension': 'mov'})
    data['asset']['referenceFilename'] = 'wrong.mov'
    path.write_text(json.dumps(data, indent=4) + '\n')


def _loose(sb: Path):
    d = sb / 'jsons'
    fb.video_object(d, '123456')
    fb.audio_object(d, '234567', em=False)
    for p in sorted(d.rglob('*.json')):
        _stale(p)
    fb.write_text(d / 'Orphans' / 'myd_999999_v01_pm.json', json.dumps({'technical': {}}))
    fb.write_text(d / '.DS_Store', 'junk')
    fb.write_text(d / 'PreservationMasters' / '._myd_123456_v01_pm.mkv', 'appledouble')
    fb.fix_mtimes(d)


def _bag(sb: Path):
    bag = sb / '123456'
    fb.video_object(bag / 'data', '123456')
    fb.make_bag(bag)
    for p in sorted(bag.rglob('*.json')):
        _stale(p)
    fb.fix_mtimes(bag)


def _keys(sb: Path):
    d = sb / 'jsons'
    fb.video_object(d, '123456')
    pm = d / 'PreservationMasters/myd_123456_v01_pm.json'
    data = json.loads(pm.read_text())
    del data['bibliographic']['barcode']
    pm.write_text(json.dumps(data, indent=4) + '\n')
    fb.fix_mtimes(d)


SCENARIOS = [
    {'name': f'{M}-mediainfo', 'module': M, 'setup': _loose,
     'args': lambda sb: ['-i', str(sb / 'jsons'), '-m']},
    {'name': f'{M}-mediainfo-checksum-bag', 'module': M, 'setup': _bag,
     'args': lambda sb: ['-i', str(sb / '123456'), '-m', '-c']},
    {'name': f'{M}-checksum-only-no-bag', 'module': M, 'setup': _keys,
     'args': lambda sb: ['-i', str(sb / 'jsons'), '-c']},
    {'name': f'{M}-key-update', 'module': M, 'setup': _keys, 'stdin': '33433999999999\n',
     'args': lambda sb: ['-i', str(sb / 'jsons'), '-k', 'bibliographic.barcode']},
    {'name': f'{M}-key-no-json', 'module': M, 'setup': lambda sb: (sb / 'empty').mkdir(),
     'args': lambda sb: ['-i', str(sb / 'empty'), '-k', 'bibliographic.barcode']},
]
