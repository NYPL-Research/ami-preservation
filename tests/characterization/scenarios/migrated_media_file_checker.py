"""Scenarios for migrated_media_file_checker.py (SPEC 'Migrated' IDs vs. a list of media filenames)."""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'migrated_media_file_checker'

SPEC = ('ref_ami_id,migration_status,title\n'
        '111111,Migrated,Tape one\n222222,Migrated,Tape two\n333333,Not migrated,Tape three\n'
        '444444,Migrated,Caf\xe9 tape\n555555,Migrated,Tape five\n')


def _setup(all_found: bool):
    def setup(sb: Path):
        (sb / 'spec.csv').write_bytes(SPEC.encode('latin-1'))
        names = ['mao_111111_v01_pm.flac', 'mao_111111_v01_em.wav', 'mao_222222_v01_pm.mkv',
                 'myd_444444_v01_pm.flac', 'mao_333333_v01_pm.flac']
        if all_found:
            names += ['mao_444444_v01_pm.flac', 'mao_555555_v01_sc.mp4']
        fb.write_text(sb / 'files.csv', '\n'.join(names) + '\n')
    return setup


SCENARIOS = [
    {'name': f'{M}-missing', 'module': M, 'setup': _setup(False),
     'args': lambda sb: ['-f', str(sb / 'files.csv'), '-s', str(sb / 'spec.csv'), '-o', str(sb / 'missing.csv')]},
    {'name': f'{M}-all-found', 'module': M, 'setup': _setup(True),
     'args': lambda sb: ['-f', str(sb / 'files.csv'), '-s', str(sb / 'spec.csv'), '-o', str(sb / 'missing.csv')]},
]
