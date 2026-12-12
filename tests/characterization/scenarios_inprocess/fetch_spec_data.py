"""fetch_spec_data.py: fmrest find per SPEC AMI ID -> formats .xlsx. Env checked at import time."""
from fmrest.exceptions import FileMakerError

from _common import FM_ENV, SPEC_ENV, fail, write_csv, without

RECORDS = {
    '100001': [{'ref_ami_id': '100001', 'format_1': 'video', 'format_2': 'video cassette analog', 'format_3': 'VHS'}],
    '100002': [{'ref_ami_id': '100002', 'format_1': 'sound recording', 'format_2': 'audio reel analog',
                'format_3': 'quarter-inch open-reel audio'},
               {'ref_ami_id': '100002', 'format_1': 'sound recording', 'format_2': 'audio reel analog', 'format_3': ''}],
}


def _find(query, offset, limit, portals):
    ami_id = query[0]['ref_ami_id']
    if ami_id == '100004':
        raise FileMakerError('952', 'Invalid FileMaker Data API token (*)')
    return RECORDS.get(ami_id, [])


def _setup(sb):
    write_csv(sb / 'ids.csv', ['Name', 'SPEC_AMI_ID'],
              [['a', '100002'], ['b', '100001'], ['c', '100003'], ['d', '100004'], ['e', 'abc'], ['f', '100001']])
    write_csv(sb / 'bare.csv', None, [['100001'], ['100003']])


M = 'fetch_spec_data'
SCENARIOS = [
    {'name': f'{M}-csv-header', 'module': M, 'setup': _setup, 'env': FM_ENV, 'services': {'fm_find': _find},
     'args': lambda sb: ['-u', 'fake_fm_user', '-p', 'fake_fm_password', '-i', str(sb / 'ids.csv'), '-o', str(sb / 'out.xlsx')]},
    {'name': f'{M}-csv-no-header', 'module': M, 'setup': _setup, 'env': FM_ENV, 'services': {'fm_find': _find},
     'args': lambda sb: ['-u', 'u', '-p', 'p', '-i', str(sb / 'bare.csv'), '-o', str(sb / 'out.xlsx')]},
    {'name': f'{M}-login-fails', 'module': M, 'setup': _setup, 'env': FM_ENV,
     'services': {'fm_login': fail(FileMakerError('212', 'Invalid user account and/or password; please try again'))},
     'args': lambda sb: ['-u', 'u', '-p', 'p', '-i', str(sb / 'ids.csv'), '-o', str(sb / 'out.xlsx')]},
    {'name': f'{M}-missing-env', 'module': M, 'setup': _setup, 'env': without(FM_ENV, 'FM_LAYOUT'),
     'args': lambda sb: ['-u', 'u', '-p', 'p', '-i', str(sb / 'ids.csv'), '-o', str(sb / 'out.xlsx')]},
    # SPEC_* names, credentials from the environment (no -u/-p)
    {'name': f'{M}-spec-env-creds', 'module': M, 'setup': _setup, 'env': SPEC_ENV, 'services': {'fm_find': _find},
     'args': lambda sb: ['-i', str(sb / 'bare.csv'), '-o', str(sb / 'out.xlsx')]},
    # both old and new names set: the SPEC_* values win
    {'name': f'{M}-spec-env-wins', 'module': M, 'setup': _setup, 'env': {**FM_ENV, **SPEC_ENV}, 'services': {'fm_find': _find},
     'args': lambda sb: ['-i', str(sb / 'bare.csv'), '-o', str(sb / 'out.xlsx')]},
    # no credentials anywhere: usage error
    {'name': f'{M}-no-creds', 'module': M, 'setup': _setup,
     'env': without(FM_ENV, 'FM_DATABASE_USERNAME', 'FM_DATABASE_PASSWORD'),
     'args': lambda sb: ['-i', str(sb / 'bare.csv'), '-o', str(sb / 'out.xlsx')]},
]
