"""Scenarios for ami_file_sync.py (check which AMI IDs appear in a path list; rsync matching files)."""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'ami_file_sync'


def _setup(sb: Path):
    fb.write_text(sb / 'spec.csv', 'ref_ami_id,migration_status\n123456,Migrated\n234567,Migrated\n'
                                   '345678,Not migrated\n456789,Migrated\n')
    fb.write_text(sb / 'ids.csv', 'id\n123456\n234567\n')
    repo = sb / 'repo'
    paths = []
    for rel in ['123456/data/PreservationMasters/myd_123456_v01_pm.flac',
                '123456/data/PreservationMasters/myd_123456_v01_pm.json',
                '234567/data/ServiceCopies/myd_234567_v01_sc.mp4',
                '1234567/data/PreservationMasters/myd_1234567_v01_pm.flac']:
        fb.write_text(repo / rel, f'contents of {Path(rel).name}\n')
        paths.append(str(repo / rel))
    fb.write_text(sb / 'paths.csv', '\n'.join(paths) + '\n')
    (sb / 'dest').mkdir()
    fb.fix_mtimes(repo)


def _args(*extra):
    return lambda sb: ['-p', str(sb / 'paths.csv'), '-o', str(sb / 'dest'), *[
        str(sb / x) if x.endswith('.csv') else x for x in extra]]


SCENARIOS = [
    {'name': f'{M}-check-spec', 'module': M, 'setup': _setup, 'args': _args('-s', 'spec.csv', '-m', 'check')},
    {'name': f'{M}-rsync-input', 'module': M, 'setup': _setup,
     'args': _args('--ids', 'ids.csv', '-m', 'rsync', '-f', 'flac', 'mp4')},
]
