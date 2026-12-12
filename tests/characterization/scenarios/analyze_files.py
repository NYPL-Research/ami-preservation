"""Scenarios for analyze_files.py (file-list inventory: IDs, FLAC/MP4/JSON counts, orphans)."""
from pathlib import Path

LISTING = '\n'.join([
    'filePath',
    # old style: date, time, size, name
    '2023-04-01 12:00:01 1048576 myh_123456_v01_sc.mp4',
    '2023-04-01 12:00:02 2048 myh_123456_v01_sc.json',
    '2023-04-01 12:00:03 4096 ._myh_123456_v01_sc.mp4',
    '2023-04-01 12:00:04 9999 mya_234567_a01_em.flac',
    # new style: plain paths
    '/Volumes/drive/MDR001/data/ServiceCopies/myd_345678_v01_sc.mp4',
    '/Volumes/drive/MDR001/data/ServiceCopies/myd_345678_v01_sc.json',
    '/Volumes/drive/MDR001/data/PreservationMasters/myd_345678_v01_pm.mkv',
    '/Volumes/drive/MDR001/data/ServiceCopies/myd_456789_v01_sc.mp4',
    '/Volumes/drive/MDR001/data/ServiceCopies/myd_567890_v01_talk_sc.mp4',
    '/Volumes/drive/MDR001/data/ServiceCopies/myd_567890_v01_talk_sc.json',
    '/Volumes/drive/MDR001/data/EditMasters/mya_678901_a01_em.flac',
    '/Volumes/drive/MDR001/data/EditMasters/mya_678901_a01_em.json',
    '/Volumes/drive/MDR001/data/ServiceCopies/mya_678901_a01_sc.mp4',
    '/Volumes/drive/MDR001/data/PreservationMasters/mya_678901_a01_pm.wav',
    '/Volumes/drive/MDR001/data/misc/orphan_metadata.json',
    '/Volumes/drive/MDR001/data/misc/NoIdHere.mov',
    '/Volumes/drive/MDR001/data/misc/readme.txt',
    '',
    'myh_789012_v01_sc.MP4',
    'myh_890123_v01_mz.json',
]) + '\n'


def _setup(sb: Path):
    (sb / 'listing.csv').write_text(LISTING)


SCENARIOS = [
    {'name': 'analyze_files-mixed-listing', 'module': 'analyze_files', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'listing.csv')]},
    {'name': 'analyze_files-missing-input', 'module': 'analyze_files', 'setup': lambda sb: None,
     'args': lambda sb: ['-i', str(sb / 'nope.csv')]},
]
