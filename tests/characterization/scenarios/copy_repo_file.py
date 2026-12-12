"""Scenarios for copy_repo_file.py (look up repo UUID paths in an assets CSV; rsync or aws s3 cp)."""
import wave
from pathlib import Path

import fixtures_bags_extra as fb

M = 'copy_repo_file'

U_PM = 'a1b2c3d4-e5f6-4789-8abc-def012345678'
U_SC = 'b2c3d4e5-f6a7-4890-9bcd-ef0123456789'
U_MAO = 'c3d4e5f6-a7b8-4901-8cde-f01234567890'
CAP = 'd4e5f6a7-b8c9-4012-9def-012345678901'


def _uuid_path(uuid: str) -> Path:
    return Path(uuid[0:2], uuid[0:4], uuid[4:8], uuid[9:13], uuid[14:18], uuid[19:23], uuid[24:28],
                uuid[28:32], uuid[32:34], uuid)


def _setup(sb: Path):
    fb.write_text(sb / 'assets.csv',
                  'name,uuid,capture_uuid,type\n'
                  f'myd_123456_v01_pm.wav,{U_PM},,\n'
                  f'myd_123456_v01_sc.mp4,{U_SC},{CAP},sd\n'
                  f'mao_1126_7993_v01_pm.mkv,{U_MAO},{CAP},hd\n'
                  f'noid.flac,,,weird\n')
    repo = sb / 'repo'
    # Tiny files keep rsync's reported transfer rates stable (they are not normalized).
    pm = repo / _uuid_path(U_PM)
    pm.parent.mkdir(parents=True)
    with wave.open(str(pm), 'wb') as w:                     # MediaInfo: Wave -> .wav
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(8000)
        w.writeframes(bytes(range(64)))
    fb.write_text(repo / _uuid_path(U_MAO), 'not media')   # MediaInfo: no format -> .unknown
    # U_SC is listed in the CSV but missing from the repo
    (sb / 'dest').mkdir()
    fb.fix_mtimes(repo)


def _args(*extra):
    return lambda sb: ['-a', str(sb / 'assets.csv'), '-r', str(sb / 'repo'), '-o', str(sb / 'dest'), *extra]


SCENARIOS = [
    {'name': f'{M}-object-rsync', 'module': M, 'setup': _setup, 'args': _args('--object', '123456', '--object', '1126_7993', '--object', '999999')},
    {'name': f'{M}-uuid', 'module': M, 'setup': _setup, 'args': _args('--uuid', U_MAO, '--uuid', 'not-a-known-uuid')},
    {'name': f'{M}-servicecopies-s3', 'module': M, 'setup': _setup, 'args': _args('--object', '123456', '-s')},
    {'name': f'{M}-no-ids', 'module': M, 'setup': _setup, 'args': _args()},
    {'name': f'{M}-bad-object-id', 'module': M, 'setup': _setup, 'args': _args('--object', 'ncow 421')},
]

# No -a: the default ~/assets.csv is used (HOME points at the sandbox's home folder).
def _setup_home_assets(sb: Path):
    _setup(sb)
    (sb / 'home').mkdir(exist_ok=True)
    (sb / 'home' / 'assets.csv').write_bytes((sb / 'assets.csv').read_bytes())


SCENARIOS.append({'name': f'{M}-default-assets-in-home', 'module': M, 'setup': _setup_home_assets,
                  'env': lambda sb: {'HOME': str(sb / 'home')},
                  'args': lambda sb: ['-r', str(sb / 'repo'), '-o', str(sb / 'dest'), '--object', '123456']})

