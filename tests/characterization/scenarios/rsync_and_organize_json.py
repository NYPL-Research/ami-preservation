"""Scenarios for rsync_and_organize_json.py (rsync JSON into <dest>/<first 3 digits of ID>/).

The script rsyncs files from a multiprocessing Pool, so with several files the order of the
recorded rsync calls (and their stdout) varies run to run. Each scenario therefore has a
single file that reaches a code path.
"""
from pathlib import Path

import fixtures as fx
import fixtures_bags_extra as fb

M = 'rsync_and_organize_json'


def _one(sb: Path):
    fx.write_json(sb / 'src' / 'bag' / 'data' / 'myd_123456_v01_pm.json', {'technical': {'filename': 'myd_123456_v01_pm'}})
    fb.fix_mtimes(sb / 'src')   # rsync -a sends mtimes; their encoded size varies otherwise


def _skip(sb: Path):
    fx.write_json(sb / 'src' / 'notes.json', {'note': 'no underscore in name'})


ENV = {'PYTHONUNBUFFERED': '1'}   # Pool workers' prints can be lost at pool teardown otherwise

SCENARIOS = [
    {'name': f'{M}-one-file', 'module': M, 'setup': _one, 'env': ENV,
     'args': lambda sb: ['-i', str(sb / 'src'), '-o', str(sb / 'dest')]},
    {'name': f'{M}-skip-bad-name', 'module': M, 'setup': _skip, 'env': ENV,
     'args': lambda sb: ['-i', str(sb / 'src'), '-o', str(sb / 'dest')]},
]
