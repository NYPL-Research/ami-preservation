"""Scenarios for audio_concat_and_bag.py (concatenate pNN part FLACs per PM/EM folder, rewrite JSON, re-bag).

Uses pymediainfo and the bagit *library* (not the bagit.py CLI), so neither appears in `commands`.
Known date dependence: JSON `dateCreated` and bag-info `Bagging-Date` are normalized in file contents,
but the md5 values in manifest-md5.txt / tagmanifest-md5.txt cover those files and change with the
calendar day (re-record or compare on the same day).
"""
from pathlib import Path
import fixtures as fx

M = 'audio_concat_and_bag'


def _sidecar(fn: str, notes: str) -> dict:
    return {
        'asset': {'referenceFilename': f'{fn}.flac', 'fileRole': 'pm' if fn.endswith('_pm') else 'em'},
        'bibliographic': {'primaryID': '123456', 'title': 'Test recording'},
        'technical': {
            'filename': fn, 'extension': 'flac', 'fileFormat': 'FLAC',
            'fileSize': {'measure': 1, 'unit': 'B'},
            'dateCreated': '2001-01-01', 'durationHuman': '00:00:01.000',
            'durationMilli': {'measure': 1000, 'unit': 'ms'},
            'audioCodec': 'FLAC', 'signalNotes': notes,
        },
    }


def _bag(root: Path, cmsid: str, parts: int = 2, images: bool = True):
    data = root / f'myd_{cmsid}_v01f01' / 'data'
    for role, folder in (('pm', 'PreservationMasters'), ('em', 'EditMasters')):
        for p in range(1, parts + 1):
            fn = f'myd_{cmsid}_v01f01p0{p}_{role}'
            fx.audio(data / folder / f'{fn}.flac', seconds=1, rate=48000, codec='flac', tone_hz=440 * p)
            fx.write_json(data / folder / f'{fn}.json',
                          _sidecar(fn, 'Program Split Due to File Size Limitation; tape hiss'))
    if images:
        (data / 'Images').mkdir(parents=True)
        (data / 'Images' / f'myd_{cmsid}_v01f01_assetfront.JPG').write_bytes(b'\xff\xd8\xff\xe0JFIF' * 20)
        (data / 'Images' / 'ignored_lowercase.jpg').write_bytes(b'\xff\xd8\xff\xe0JFIF')
    (root / f'myd_{cmsid}_v01f01' / 'bagit.txt').write_text('BagIt-Version: 0.97\nTag-File-Character-Encoding: UTF-8\n')


def _single(sb: Path):
    _bag(sb / 'in', '123456')


def _multi(sb: Path):
    _bag(sb / 'in', '111111', parts=2, images=False)
    _bag(sb / 'in', '222222', parts=3)
    (sb / 'in' / 'loose_file.txt').write_text('not a bag')


SCENARIOS = [
    {'name': 'audio_concat_and_bag-single-bag', 'module': M, 'setup': _single,
     'args': lambda sb: ['-b', str(sb / 'in' / 'myd_123456_v01f01'), '-o', str(sb / 'out')]},
    {'name': 'audio_concat_and_bag-directory', 'module': M, 'setup': _multi,
     'args': lambda sb: ['-i', str(sb / 'in'), '-o', str(sb / 'out')]},
]
