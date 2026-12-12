"""Scenarios for validate_ami_bags.py (bag loading, structure/filename checks, JSON metadata checks)."""
import json
from pathlib import Path

import fixtures as fx
import fixtures_bags_extra as fb

M = 'validate_ami_bags'


def _edit_json(path: Path, **tech):
    data = json.loads(path.read_text())
    data['technical'].update(tech)
    path.write_text(json.dumps(data, indent=4) + '\n')


def _mixed(sb: Path, part_bag: bool = True):
    """One directory with good, questionable, and broken bags."""
    d = sb / 'bags'
    fb.video_bag(d, '123456')                      # valid video
    fb.audio_bag(d, '234567')                      # valid audio
    # JSON file size wrong (metadata warning)
    b = d / '345678'
    fb.video_object(b / 'data', '345678')
    _edit_json(b / 'data/PreservationMasters/myd_345678_v01_pm.json', fileSize={'measure': 999, 'unit': 'B'})
    fb.make_bag(b)
    # SC duration wrong (metadata error)
    b = d / '456789'
    fb.video_object(b / 'data', '456789', sc=True)
    _edit_json(b / 'data/ServiceCopies/myd_456789_v01_sc.json',
               durationMilli={'measure': 5000, 'unit': 'ms'}, durationHuman='00:00:05.000')
    fb.make_bag(b)
    # payload file removed after bagging (incomplete bag)
    b = fb.video_bag(d, '567890')
    (b / 'data/ServiceCopies/myd_567890_v01_sc.mp4').unlink()
    # extra file in bag root + post-bag .DS_Store in payload (deleted by the script)
    b = fb.video_bag(d, '678901', sc=False)
    fb.write_text(b / 'notes.txt', 'operator notes')
    fb.write_text(b / 'data/PreservationMasters/.DS_Store', 'junk')
    # PM/EM mismatch, unknown subtype (stray .txt in payload), wrong-dir file
    b = d / '789012'
    fb.audio_object(b / 'data', '789012')
    (b / 'data/EditMasters/myd_789012_v01_em.flac').rename(b / 'data/EditMasters/myd_789012_v02_em.flac')
    (b / 'data/EditMasters/myd_789012_v01_em.json').rename(b / 'data/EditMasters/myd_789012_v02_em.json')
    fb.write_text(b / 'data/PreservationMasters/myd_789012_v01_sc.txt', 'misplaced')
    fb.make_bag(b)
    # not a bag at all
    fx.write_json(d / '890123' / 'myd_890123_v01_pm.json', {'technical': {}})
    # JSON whose media file is missing (renamed to a part-file name); --metadata reports it as out of spec
    if not part_bag:
        fb.fix_mtimes(d)
        return
    b = d / '901234'
    fb.video_object(b / 'data', '901234', sc=False)
    (b / 'data/PreservationMasters/myd_901234_v01_pm.mkv').rename(b / 'data/PreservationMasters/myd_901234_v01p01_pm.mkv')
    fb.make_bag(b)
    fb.fix_mtimes(d)


def _single(sb: Path):
    fb.video_bag(sb / 'bags', '123456')
    b = fb.video_bag(sb / 'bags', '678901', sc=False)
    fb.write_text(b / 'notes.txt', 'operator notes')
    fb.fix_mtimes(sb / 'bags')


def _corrupt(sb: Path):
    b = fb.audio_bag(sb / 'bags', '234567')
    pm = b / 'data/PreservationMasters/myd_234567_v01_pm.flac'
    data = bytearray(pm.read_bytes())
    data[-10] ^= 0xFF                              # same size, different checksum
    pm.write_bytes(bytes(data))
    fb.fix_mtimes(b)


def _empty(sb: Path):
    (sb / 'nothing_here' / 'not_a_bag').mkdir(parents=True)


SCENARIOS = [
    {'name': f'{M}-directory-metadata', 'module': M, 'setup': _mixed, 'env': fb.TQDM_ENV,
     'args': lambda sb: ['-i', str(sb / 'bags'), '--metadata']},
    {'name': f'{M}-directory-structure-only', 'module': M, 'setup': _mixed, 'env': fb.TQDM_ENV,
     'args': lambda sb: ['-i', str(sb / 'bags')]},
    {'name': f'{M}-bagpaths', 'module': M, 'setup': _single, 'env': fb.TQDM_ENV,
     'args': lambda sb: ['-b', str(sb / 'bags/123456'), str(sb / 'bags/678901'), '--metadata']},
    {'name': f'{M}-slow-corrupt', 'module': M, 'setup': _corrupt, 'env': fb.TQDM_ENV,
     'args': lambda sb: ['-b', str(sb / 'bags/234567'), '--slow']},
    {'name': f'{M}-logfile-quiet', 'module': M, 'setup': lambda sb: _mixed(sb, part_bag=False), 'env': fb.TQDM_ENV,
     'args': lambda sb: ['-i', str(sb / 'bags'), '--metadata', '-q', '--log', str(sb / 'validation.log')]},
    {'name': f'{M}-no-bags', 'module': M, 'setup': _empty, 'env': fb.TQDM_ENV,
     'args': lambda sb: ['-i', str(sb / 'nothing_here')]},
]
