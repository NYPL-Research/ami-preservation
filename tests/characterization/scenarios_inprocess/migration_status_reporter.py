"""migration_status_reporter.py: tbl_metadata issues -> ~/Desktop/migration_status_<date>.csv."""
from _common import FM_ENV, fail, jdbc_rules, table

COLS = ['bibliographic.primaryID', '__migrationExceptions', '__captureIssueNote', '__captureIssueCategory', 'issue',
        'issue.Type', 'digitizer.operator.lastName', 'source.object.format', 'source.object.type']
ROWS = [
    ['470016', 'Migration failed', 'tape shed;\rstuck', 'Physical damage\rSticky shed', None, None, 'Smith', 'VHS', 'video cassette analog'],
    ['470016', 'Migration failed', None, 'Physical damage', None, None, 'Smith', 'VHS', 'video cassette analog'],
    ['470017', None, None, None, None, None, 'Jones', 'DAT', 'audio cassette digital'],
    ['470018', None, 'None', None, 'Dropouts', 'Content', 'Jones', 'Betacam SP', 'video cassette analog'],
    ['470019', 'Will not retry', ' ', None, None, 'Format', 'Lee', 'Lacquer disc', 'audio grooved disc'],
    ['470020', None, None, 'Audio\nissue; ', None, None, 'Lee', 'Audio cassette', 'audio cassette analog'],
]
JDBC = jdbc_rules((r'FROM tbl_metadata', table(COLS, ROWS)))

SCENARIOS = [
    {'name': 'migration_status_reporter-default', 'module': 'migration_status_reporter', 'args': [], 'env': FM_ENV,
     'services': {'jdbc': JDBC}},
    # -e is parsed but never used by the script; this pins that it does not filter.
    {'name': 'migration_status_reporter-engineer-flag', 'module': 'migration_status_reporter', 'args': ['-e', 'Smith'],
     'env': FM_ENV, 'services': {'jdbc': JDBC}},
    {'name': 'migration_status_reporter-connect-fails', 'module': 'migration_status_reporter', 'args': [], 'env': FM_ENV,
     'services': {'jdbc_connect': fail(RuntimeError('fake: connection refused'))}},
]
