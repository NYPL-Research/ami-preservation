"""Scenarios for media_metrics_aggregator.py (per-format average duration/size from a metadata CSV)."""
import csv
from pathlib import Path

HEADER = ['asset.referenceFilename', 'source.object.format', 'technical.durationMilli.measure',
          'technical.fileSize.measure', 'other.column']
ROWS = [
    # VHS: object 111111 has pm + sc (sizes summed per physical object), object 222222 one file
    ['myd_111111_v01_pm.mkv', 'VHS', '3600000', '50000000000', 'x'],
    ['myd_111111_v01_sc.mp4', 'VHS', '3600000', '2000000000', 'x'],
    ['myd_222222_v01_pm.mkv', 'VHS', '1800500', '25000000000', 'x'],
    # Audio cassette with a non-numeric duration and a blank size
    ['mya_333333_a01_pm.flac', 'audio cassette analog', '2700123', '900000000', 'y'],
    ['mya_333333_a01_em.flac', 'audio cassette analog', 'n/a', '', 'y'],
    ['mya_444444_a01_pm.flac', 'audio cassette analog', '61001', '1234', 'y'],
    # Filename without _v: no physical object -> dropped from grouping
    ['oddname.mkv', 'Betacam SP', '1000', '1000', 'z'],
    ['myd_555555_v01_pm.mkv', 'Betacam SP', '5400999', '1500000000000', 'z'],
]


def _write(sb: Path, header, rows):
    with open(sb / 'metadata.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


SCENARIOS = [
    {'name': 'media_metrics_aggregator-formats', 'module': 'media_metrics_aggregator',
     'setup': lambda sb: _write(sb, HEADER, ROWS),
     'args': lambda sb: ['-i', str(sb / 'metadata.csv'), '-o', str(sb / 'averages.csv')]},
    {'name': 'media_metrics_aggregator-missing-columns', 'module': 'media_metrics_aggregator',
     'setup': lambda sb: _write(sb, HEADER[:2], [r[:2] for r in ROWS]),
     'args': lambda sb: ['-i', str(sb / 'metadata.csv'), '-o', str(sb / 'averages.csv')]},
]
