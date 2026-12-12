"""check_fm_media_records.py: crawl a directory, COUNT(*) each media filename in tbl_metadata."""
from _common import FM_ENV, fail, jdbc_rules, table, touch, without

IN_FM = {'myd_100001_v01_pm.mkv', 'myd_100001_v01_sc.mp4', 'mym_200002_v01f01_pm.flac'}


def _setup(sb):
    for rel in ['batch/PreservationMasters/myd_100001_v01_pm.mkv', 'batch/ServiceCopies/myd_100001_v01_sc.mp4',
                'batch/PreservationMasters/mym_200002_v01f01_pm.flac', 'batch/EditMasters/mym_200002_v01f01_em.wav',
                'batch/PreservationMasters/myh_300003_v01_pm.iso', 'batch/notes.txt', 'batch/PreservationMasters/x.json']:
        touch(sb / rel)


def _count(sql, params):
    return table(['COUNT'], [[1 if params[0] in IN_FM else 0]])


JDBC = jdbc_rules((r'SELECT COUNT\(\*\) FROM tbl_metadata', _count))

SCENARIOS = [
    {'name': 'check_fm_media_records-prod', 'module': 'check_fm_media_records', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch')], 'env': FM_ENV, 'services': {'jdbc': JDBC}},
    {'name': 'check_fm_media_records-dev', 'module': 'check_fm_media_records', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch'), '--dev-server'], 'env': FM_ENV, 'services': {'jdbc': JDBC}},
    {'name': 'check_fm_media_records-missing-env', 'module': 'check_fm_media_records', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch'), '--dev-server'], 'env': without(FM_ENV, 'FM_DEV_SERVER')},
    {'name': 'check_fm_media_records-not-a-dir', 'module': 'check_fm_media_records',
     'args': lambda sb: ['-i', str(sb / 'nope')], 'env': FM_ENV},
    {'name': 'check_fm_media_records-connect-fails', 'module': 'check_fm_media_records', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch')], 'env': FM_ENV,
     'services': {'jdbc_connect': fail(RuntimeError('fake: connection refused'))}},
]
