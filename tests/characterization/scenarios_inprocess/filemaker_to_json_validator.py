"""filemaker_to_json_validator.py: SELECT * per media file -> nested JSON; optional UPDATE of
technical.timedTextFiles; AJV validation via subprocess (faked)."""
from _common import FM_ENV, fail, jdbc_rules, table, touch, without

COLS = ['asset.referenceFilename', 'asset.fileExt', 'asset.fileRole', 'asset.schemaVersion', 'bibliographic.primaryID',
        'bibliographic.barcode', 'bibliographic.title', 'bibliographic.divisionCode', 'source.object.type',
        'source.object.format', 'source.audioRecording.numberOfAudioTracks',
        'source.physicalDescription.dataCapacity.measure', 'source.contentSpecifications.regionCode',
        'technical.fileSize.measure', 'technical.durationMilli.measure', 'technical.timedTextFiles',
        'digitizationProcess.playbackDevice.id', 'digitizationProcess.playbackDevice.model',
        'digitizationProcess.phonoPreamp.eqTurnover.measure', 'digitizationProcess.phonoPreamp.eqTurnover.unit',
        'digitizationProcess.playbackDevice.phonoCartridge.stylusSize.measure',
        'cmsCollectionTitle', 'WorkOrderID', 'id', 'MARK', 'bibliographic_primaryID']


def _rec(name, otype, fmt, tracks, capacity=None, region=None, eq=None, eq_unit=None, stylus=None):
    return [name, name.rsplit('.', 1)[1], name.rsplit('_', 1)[1].split('.')[0], 2.0, 100001.0, 33433000000001.0,
            f'Title for {name}', 'myd', otype, fmt, tracks, capacity, region, '1234567', 3600000.0, 'old.srt',
            'DEV-1', 'Fake Deck', eq, eq_unit, stylus, 'Fake Coll', 'WO-1', 99, 'x', '100001']


RECORDS = {
    'myd_100001_v01_pm.mkv': _rec('myd_100001_v01_pm.mkv', 'video cassette analog', 'VHS', 2.0),
    'myd_100001_v01_sc.mp4': _rec('myd_100001_v01_sc.mp4', 'video cassette analog', 'VHS', 2.0),
    'mym_200002_v01f01_pm.wav': _rec('mym_200002_v01f01_pm.wav', 'audio grooved disc', 'Lacquer disc', 0.0,
                                     eq=None, eq_unit='Hz', stylus=2.5),
    'mym_200002_v01f01_em.wav': _rec('mym_200002_v01f01_em.wav', 'audio optical disc', 'CD-R', 0.0),
    'myh_300003_v01_pm.iso': _rec('myh_300003_v01_pm.iso', 'video optical disc', 'DVD', 2.0, capacity=None, region='1'),
    'scb_500005_v01_pm.mkv': _rec('scb_500005_v01_pm.mkv', 'mystery object', 'unknown format', 1.0),
}


def _setup(sb, mystery=True):
    d = sb / 'batch'
    for rel in ['PreservationMasters/myd_100001_v01_pm.mkv', 'PreservationMasters/myd_100001_v01_pm.srt',
                'PreservationMasters/myd_100001_v01_pm_es.vtt', 'ServiceCopies/myd_100001_v01_sc.mp4',
                'PreservationMasters/mym_200002_v01f01_pm.flac', 'EditMasters/mym_200002_v01f01_em.wav',
                'PreservationMasters/myh_300003_v01_pm.iso', 'PreservationMasters/axv_400004_v01_pm.mkv',
                'PreservationMasters/scb_500005_v01_pm.mkv', 'PreservationMasters/random.mkv',
                'PreservationMasters/notes.txt']:
        if mystery or 'scb_500005' not in rel:
            touch(d / rel)
    (sb / 'ami-metadata' / 'versions' / '2.0' / 'schema').mkdir(parents=True)


def _select(sql, params):
    row = RECORDS.get(params[0])
    return table(COLS, [row] if row else [])


JDBC = jdbc_rules(
    (r'^SELECT \* FROM tbl_metadata WHERE "asset.referenceFilename" = \?', _select),
    (r'^UPDATE tbl_metadata SET "technical.timedTextFiles"', None),
)


def _ajv_ok(cmd, kwargs):
    return {'returncode': 0, 'stdout': f'{cmd[-3]} valid\n'}


def _ajv_one_invalid(cmd, kwargs):
    if 'sc.json' in cmd[-3]:
        return {'returncode': 1, 'stderr': '[{"instancePath":"/bibliographic","message":"fake schema error"}]'}
    return {'returncode': 0, 'stdout': 'valid'}


def _args(*extra):
    return lambda sb: ['-i', str(sb / 'batch'), '-o', str(sb / 'json'), *extra]


SCENARIOS = [
    {'name': 'filemaker_to_json_validator-validate-ok', 'module': 'filemaker_to_json_validator',
     'setup': lambda sb: _setup(sb, mystery=False),
     'args': lambda sb: ['-i', str(sb / 'batch'), '-o', str(sb / 'json'), '-m', str(sb / 'ami-metadata')], 'env': FM_ENV, 'services': {'jdbc': JDBC, 'proc': _ajv_ok}},
    {'name': 'filemaker_to_json_validator-unknown-type-moves', 'module': 'filemaker_to_json_validator', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'batch'), '-o', str(sb / 'json'), '-m', str(sb / 'ami-metadata')],
     'env': FM_ENV, 'services': {'jdbc': JDBC, 'proc': _ajv_ok}},
    {'name': 'filemaker_to_json_validator-validate-invalid-moves', 'module': 'filemaker_to_json_validator',
     'setup': _setup, 'args': lambda sb: ['-i', str(sb / 'batch'), '-o', str(sb / 'json'), '-m', str(sb / 'ami-metadata'),
                                          '--dev-server'],
     'env': FM_ENV, 'services': {'jdbc': JDBC, 'proc': _ajv_one_invalid}},
    {'name': 'filemaker_to_json_validator-skip-validation', 'module': 'filemaker_to_json_validator', 'setup': _setup,
     'args': _args('--skip-json-validation', '-v'), 'env': FM_ENV, 'services': {'jdbc': JDBC}},
    {'name': 'filemaker_to_json_validator-no-metadata-dir', 'module': 'filemaker_to_json_validator', 'setup': _setup,
     'args': _args(), 'env': FM_ENV, 'services': {'jdbc': JDBC}},
    {'name': 'filemaker_to_json_validator-missing-env', 'module': 'filemaker_to_json_validator', 'setup': _setup,
     'args': _args('--skip-json-validation'), 'env': without(FM_ENV, 'AMI_DATABASE_USERNAME')},
    {'name': 'filemaker_to_json_validator-connect-fails', 'module': 'filemaker_to_json_validator', 'setup': _setup,
     'args': _args('--skip-json-validation'), 'env': FM_ENV,
     'services': {'jdbc_connect': fail(RuntimeError('fake: connection refused'))}},
]
