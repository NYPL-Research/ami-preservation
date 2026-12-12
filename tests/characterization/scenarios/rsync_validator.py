"""Scenarios for rsync_validator.py (rsync into dest/temp_rsync, diff/size/count/checksum checks, move)."""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'rsync_validator'


def _src(sb: Path):
    s = sb / 'src'
    fb.write_text(s / 'a.json', '{"a": 1}\n')
    fb.write_text(s / 'sub' / 'b.txt', 'bee\n')
    fb.write_text(s / 'sub' / 'c.txt', 'sea\n')
    (sb / 'dest').mkdir()
    fb.fix_mtimes(s)


SCENARIOS = [
    {'name': f'{M}-basic', 'module': M, 'setup': _src,
     'args': lambda sb: ['-i', str(sb / 'src'), '-o', str(sb / 'dest')]},
    {'name': f'{M}-checksum', 'module': M, 'setup': _src,
     'args': lambda sb: ['-i', str(sb / 'src'), '-o', str(sb / 'dest'), '-c']},
]
