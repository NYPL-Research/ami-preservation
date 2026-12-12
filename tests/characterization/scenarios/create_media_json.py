"""Scenarios for create_media_json.py (FileMaker-backed JSON creation).

Only the offline paths are covered: missing FileMaker environment variables, and a FileMaker
login that fails (connection refused on 127.0.0.1). Building JSON needs a live FileMaker server.
"""
from pathlib import Path

import fixtures as fx

M = 'create_media_json'
CONFIG = str(Path(__file__).resolve().parents[3] / 'ami_scripts' / 'config.json')


def _media(sb: Path):
    fx.audio(sb / 'media' / 'myd_123456_v01_pm.flac', seconds=1, codec='flac')
    (sb / 'out').mkdir()


def _args(sb):
    return ['-u', 'user', '-p', 'secret', '-m', str(sb / 'media'), '-o', str(sb / 'out'), '-c', CONFIG, '-d', 'NYPL']


SCENARIOS = [
    {'name': f'{M}-no-fm-env', 'module': M, 'setup': _media, 'args': _args,
     'env': {'FM_SERVER': '', 'FM_DATABASE': '', 'FM_LAYOUT': ''}},
    {'name': f'{M}-fm-login-fails', 'module': M, 'setup': _media, 'args': _args, 'timeout': 120,
     'env': {'FM_SERVER': '127.0.0.1:1', 'FM_DATABASE': 'AMI', 'FM_LAYOUT': 'Items',
             'HTTPS_PROXY': '', 'https_proxy': '', 'NO_PROXY': '*', 'no_proxy': '*'}},
]
