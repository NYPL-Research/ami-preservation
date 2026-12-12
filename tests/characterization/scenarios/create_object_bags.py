"""Scenarios for create_object_bags.py (sort loose files into Video/Audio/... object dirs and bag them).

Note: the script bags with bagit.make_bag, so bag-info.txt carries today's Bagging-Date. The text
is normalized (<DATE>), but tagmanifest-md5.txt holds the md5 of bag-info.txt, which therefore
changes from day to day (see the report: needs a harness normalization or a frozen clock).
"""
import shutil
from pathlib import Path

import fixtures as fx
import fixtures_bags_extra as fb

M = 'create_object_bags'


def _loose(sb: Path):
    d = sb / 'batch'
    stage = sb / 'stage'
    # video object 123456: PM + SC + sidecars, a framemd5 tag file, a role-less image, timed text
    fb.video_object(stage / 'v', '123456')
    (d / 'more').mkdir(parents=True)
    for p in sorted((stage / 'v').rglob('*.*')):
        p.rename(d / p.name)
    fb.write_text(d / 'myd_123456_v01_pm.framemd5', '#format: frame checksums\n0, 0, 0, 1, 1049760, 0123456789abcdef\n')
    fb.write_text(d / 'myd_123456_v01_assetfront.jpg', 'not really a jpeg')
    fb.write_text(d / 'myd_123456_v01_sc.srt', '1\n00:00:00,000 --> 00:00:01,000\nhello\n')
    # audio object 234567 in a subfolder: PM + EM + sidecars
    fb.audio_object(stage / 'a', '234567')
    for p in sorted((stage / 'a').rglob('*.*')):
        p.rename(d / 'more' / p.name)
    # media type from extension only (no JSON): film MZ .mov -> Film
    fx.video(d / 'myd_345678_v01_mz.mov', seconds=1, container='mov', vcodec='prores')
    # data file without a role, a file with no AMI ID, hidden files
    fx.video(d / 'myd_456789_v01.mkv', seconds=1)
    fb.write_text(d / 'notes.txt', 'shipment notes')
    fb.write_text(d / '.DS_Store', 'junk')
    fb.write_text(d / 'more' / '._myd_234567_v01_pm.flac', 'appledouble')
    shutil.rmtree(stage)
    fb.fix_mtimes(d)


def _collision(sb: Path):
    """A file already sorted into place plus a duplicate name elsewhere (collision)."""
    d = sb / 'batch'
    fb.video_object(d / 'Video' / '123456', '123456', sc=False)
    dup = d / 'incoming' / 'myd_123456_v01_pm.json'
    fb.write_text(dup, (d / 'Video/123456/PreservationMasters/myd_123456_v01_pm.json').read_text())
    fb.fix_mtimes(d)


SCENARIOS = [
    {'name': f'{M}-loose-files', 'module': M, 'setup': _loose,
     'args': lambda sb: ['-d', str(sb.resolve() / 'batch')]},
    {'name': f'{M}-collision', 'module': M, 'setup': _collision,
     'args': lambda sb: ['-d', str(sb.resolve() / 'batch')]},
    {'name': f'{M}-missing-directory', 'module': M, 'setup': lambda sb: None,
     'args': lambda sb: ['-d', str(sb.resolve() / 'does_not_exist')]},
    {'name': f'{M}-empty-directory', 'module': M, 'setup': lambda sb: (sb / 'batch').mkdir(),
     'args': lambda sb: ['-d', str(sb.resolve() / 'batch')]},
]
