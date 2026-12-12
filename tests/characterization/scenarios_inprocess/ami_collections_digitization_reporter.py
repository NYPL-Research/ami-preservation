"""ami_collections_digitization_reporter.py: UNION of tbl_vendor_mediainfo + tbl_metadata -> PDF on ~/Desktop."""
from _common import FM_ENV, fail, jdbc_rules, table, write_csv
from _reporting_data import COLLECTION_COLS, collection_rows

JDBC = jdbc_rules((r'FROM tbl_vendor_mediainfo UNION ALL SELECT .* FROM tbl_metadata', table(COLLECTION_COLS, collection_rows())))
M = 'ami_collections_digitization_reporter'


def _csv(sb):
    write_csv(sb / 'input.csv', COLLECTION_COLS, collection_rows()[:120])


SCENARIOS = [
    {'name': f'{M}-jdbc-all-data-output-csv', 'module': M, 'env': FM_ENV, 'services': {'jdbc': JDBC},
     'args': lambda sb: ['--output_csv', str(sb / 'fetched.csv')]},
    {'name': f'{M}-division-audio-6-months', 'module': M, 'env': FM_ENV, 'services': {'jdbc': JDBC},
     'args': ['-d', 'MUS + RHA', '--media_type', 'audio', '--overall_months', '6', '--recent_months', '2']},
    {'name': f'{M}-all-divisions', 'module': M, 'env': FM_ENV, 'services': {'jdbc': JDBC}, 'args': ['--all']},
    {'name': f'{M}-input-csv', 'module': M, 'env': {}, 'setup': _csv,
     'args': lambda sb: ['--input_csv', str(sb / 'input.csv'), '-d', 'SCH']},
    {'name': f'{M}-connect-fails', 'module': M, 'env': FM_ENV, 'args': [],
     'services': {'jdbc_connect': fail(RuntimeError('fake: connection refused'))}},
]
