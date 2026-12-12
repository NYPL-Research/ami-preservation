"""fetch_and_export_fm_data.py: SELECT object_id, format_1 FROM OBJECTS -> ~/Desktop/fetched_data.csv.
Note: uses FM_DATABASE / FM_DATABASE_USERNAME / FM_DATABASE_PASSWORD (not AMI_DATABASE*) over JDBC."""
from _common import FM_ENV, fail, jdbc_rules, table

JDBC = jdbc_rules((r'FROM OBJECTS', table(['object_id', 'format_1'],
                                          [[100001, 'video'], [100002, 'sound recording'], [100003, 'film'], [100004, None]])))

SCENARIOS = [
    {'name': 'fetch_and_export_fm_data-prod', 'module': 'fetch_and_export_fm_data', 'args': [], 'env': FM_ENV,
     'services': {'jdbc': JDBC}},
    {'name': 'fetch_and_export_fm_data-dev', 'module': 'fetch_and_export_fm_data', 'args': ['--use-dev'], 'env': FM_ENV,
     'services': {'jdbc': JDBC}},
    {'name': 'fetch_and_export_fm_data-dev-server', 'module': 'fetch_and_export_fm_data', 'args': ['--dev-server'], 'env': FM_ENV,
     'services': {'jdbc': JDBC}},
    {'name': 'fetch_and_export_fm_data-empty', 'module': 'fetch_and_export_fm_data', 'args': [], 'env': FM_ENV,
     'services': {'jdbc': jdbc_rules((r'FROM OBJECTS', table(['object_id', 'format_1'], [])))}},
    {'name': 'fetch_and_export_fm_data-query-fails', 'module': 'fetch_and_export_fm_data', 'args': [], 'env': FM_ENV,
     'services': {'jdbc': jdbc_rules((r'FROM OBJECTS', RuntimeError('fake: table not found')))}},
    {'name': 'fetch_and_export_fm_data-connect-fails', 'module': 'fetch_and_export_fm_data', 'args': [], 'env': FM_ENV,
     'services': {'jdbc_connect': fail(RuntimeError('fake: connection refused'))}},
]
