"""copy_from_s3.py: builds `aws s3api ...`/`aws s3 cp` shell commands (subprocess faked; never executed)."""
import json

from _common import write_csv

LISTING = """2024-01-01 10:00:00   123 myd_100001_v01_sc.mp4
2024-01-01 10:00:00   123 myd_100001_v01_pm.mkv
2024-01-01 10:00:00   123 mym_100002_v01f01_em.flac
2024-01-01 10:00:00   123 mym_100002_v01f02_em.flac
2024-01-01 10:00:00   123 axv_200003_v01_pm.mkv
"""


def _setup(sb):
    write_csv(sb / 'numbers.csv', None, [['100001'], ['100002'], ['0200003'], ['999999'], []])
    (sb / 'bucket.txt').write_text(LISTING)


def _proc(cmd, kwargs):
    if 'head-object' in cmd:
        if 'axv_200003' in cmd:
            return {'returncode': 0, 'stdout': json.dumps({'Restore': 'ongoing-request="true"'})}
        if 'f02' in cmd:
            return {'returncode': 0, 'stdout': json.dumps({'StorageClass': 'STANDARD'})}
        if 'myd_100001' in cmd:
            return {'returncode': 254, 'stderr': 'An error occurred (404)'}
        return {'returncode': 0, 'stdout': json.dumps({'Restore': 'ongoing-request="false", expiry-date="x"'})}
    if 'myd_100001' in cmd and ('restore-object' in cmd or ' cp ' in cmd):
        return {'returncode': 1}
    return {'returncode': 0}


def _args(ext, mode):
    return lambda sb: ['-n', str(sb / 'numbers.csv'), '-i', str(sb / 'bucket.txt'), '-o', str(sb / 'dest'),
                       '-b', 'fake-bucket', '-p', 'fake-profile', '-e', ext, '-m', mode]


M = 'copy_from_s3'
SCENARIOS = [
    {'name': f'{M}-copy-mkv', 'module': M, 'setup': _setup, 'args': _args('mkv', 'copy'), 'services': {'proc': _proc}},
    {'name': f'{M}-restore-flac', 'module': M, 'setup': _setup, 'args': _args('flac', 'restore'), 'services': {'proc': _proc}},
    {'name': f'{M}-status-all', 'module': M, 'setup': lambda sb: (_setup(sb), (sb / 'bucket.txt').write_text(LISTING.replace('.mkv', '.mp4').replace('.flac', '.mp4'))),
     'args': _args('mp4', 'status'), 'services': {'proc': _proc}},
]


# An ID with a leading zero, given without it (as a spreadsheet would save it): must still match.
def _setup_leading_zero(sb):
    write_csv(sb / 'numbers.csv', None, [['12345']])
    (sb / 'bucket.txt').write_text("2024-01-01 10:00:00   123 myd_012345_v01_pm.mkv\n")


SCENARIOS.append({'name': f'{M}-leading-zero-id', 'module': M, 'setup': _setup_leading_zero,
                  'args': _args('mkv', 'copy'), 'services': {'proc': _proc}})

