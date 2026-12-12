"""duplicate_filemaker_records.py: for each derivative / extra PM on disk, copy the source PM's
tbl_metadata row (SELECT *) and INSERT a new row. Args and env are read at import time."""
from _common import FM_ENV, fail, jdbc_rules, table, touch, without

COLS = ['asset.referenceFilename', 'bibliographic.primaryID', 'bibliographic.barcode', 'bibliographic.title',
        'asset.schemaVersion', 'asset.fileRole', 'source.object.type', 'source.audioRecording.numberOfAudioTracks',
        'source.physicalDescription.dataCapacity.measure', 'source.subObject.faceNumber', 'digitizer.operator.lastName',
        'digitizationProcess.playbackDevice.model', 'technical.fileSize.measure', 'WorkOrderID', 'projectType',
        'cmsCollectionTitle', 'Archival box barcode', 'id']


def _row(name, pid, otype, tracks, face=None):
    return [name, pid, 33433000000000.0 + int(pid), f'Title {pid}', 2.0, 'pm', otype, tracks, 0.0, face, 'Smith',
            'Fake Deck 9000', 123456789.0, 'WO-1', 'Programmatic Digitization', 'Fake Collection', '33433999999999', 77]


IN_FM = {
    'myd_100001_v01_pm.mkv': _row('myd_100001_v01_pm.mkv', '100001', 'video cassette analog', 2.0),
    'mym_200002_v01f01_pm.flac': _row('mym_200002_v01f01_pm.flac', '200002', 'audio reel analog', 0.0, 1.0),
    'mym_200002_v01f01_em.wav': _row('mym_200002_v01f01_em.wav', '200002', 'audio reel analog', 0.0, 1.0),
    'scb_300003_v01f01s01_pm.wav': _row('scb_300003_v01f01s01_pm.wav', '300003', 'audio cassette analog', 1.5, 1.0),
    'myh_400004_v01_pm.iso': _row('myh_400004_v01_pm.iso', '400004', 'video optical disc', None),
}

FILES = [
    'PreservationMasters/myd_100001_v01_pm.mkv', 'ServiceCopies/myd_100001_v01_sc.mp4',
    'PreservationMasters/mym_200002_v01f01_pm.flac', 'PreservationMasters/mym_200002_v01f02_pm.flac',
    'PreservationMasters/mym_200002_v01f01t02_pm.flac', 'EditMasters/mym_200002_v01f01_em.wav',
    'EditMasters/mym_200002_v01f02_em.wav', 'ServiceCopies/mym_200002_v01f01_sc.mp4',
    'PreservationMasters/scb_300003_v01f01s01_pm.wav', 'PreservationMasters/scb_300003_v01f01s02_pm.wav',
    'EditMasters/scb_300003_v01f01s02_em.wav',
    'PreservationMasters/myh_400004_v01_pm.iso', 'ServiceCopies/myh_400004_v01f01r01_sc.mp4',
    'PreservationMasters/axv_500005_v01_pm.mkv', 'ServiceCopies/axv_500005_v01_sc.mp4',
    'ServiceCopies/axv_600006_v01_sc.mp4', 'PreservationMasters/notes.txt',
]


def _setup(sb):
    for rel in FILES:
        touch(sb / 'batch' / rel)


def _select(sql, params):
    row = IN_FM.get(params[0])
    return table(COLS, [row] if row else [])


def _count(sql, params):
    return table(['COUNT'], [[1 if params[0] in IN_FM else 0]])


def _insert_failing_for_em(sql, params):
    if 'em' in params:
        raise RuntimeError('fake: INSERT rejected by FileMaker')
    return None


def _jdbc(insert=None):
    return jdbc_rules(
        (r'^SELECT \* FROM tbl_metadata WHERE "asset.referenceFilename" = \?', _select),
        (r'^SELECT COUNT\(\*\) FROM tbl_metadata', _count),
        (r'^SELECT \* FROM tbl_metadata WHERE 1=0', table(COLS, [])),
        (r'^INSERT INTO tbl_metadata', insert),
    )


SCENARIOS = [
    {'name': 'duplicate_filemaker_records-prod', 'module': 'duplicate_filemaker_records', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch')], 'env': FM_ENV, 'services': {'jdbc': _jdbc()}},
    {'name': 'duplicate_filemaker_records-dev-insert-errors', 'module': 'duplicate_filemaker_records', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch'), '--dev-server'], 'env': FM_ENV,
     'services': {'jdbc': _jdbc(_insert_failing_for_em)}},
    {'name': 'duplicate_filemaker_records-connect-fails', 'module': 'duplicate_filemaker_records', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch')], 'env': without(FM_ENV, 'AMI_DATABASE_PASSWORD'),
     'services': {'jdbc_connect': fail(RuntimeError('fake: login failed'))}},
    {'name': 'duplicate_filemaker_records-no-args', 'module': 'duplicate_filemaker_records', 'args': [], 'env': FM_ENV},
]
