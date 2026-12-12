"""digitization_performance_tracker.py: tbl_metadata (in-house) and/or tbl_vendor_mediainfo -> PDF on ~/Desktop."""
from _common import FM_ENV, fail, jdbc_rules, table, write_csv
from _reporting_data import INHOUSE_COLS, VENDOR_COLS, tracker_rows

JDBC = jdbc_rules(
    (r'FROM tbl_vendor_mediainfo', table(VENDOR_COLS, tracker_rows(vendor=True))),
    (r'FROM tbl_metadata', table(INHOUSE_COLS, tracker_rows())),
)
M = 'digitization_performance_tracker'


def _s(suffix, args, **kw):
    return {'name': f'{M}-{suffix}', 'module': M, 'env': FM_ENV, 'services': {'jdbc': JDBC}, 'args': args, **kw}


def _csv(sb):
    write_csv(sb / 'input.csv', INHOUSE_COLS, tracker_rows(seed=3))


SCENARIOS = [
    _s('calendar-year-output-csv', lambda sb: ['--output_csv', str(sb / 'fetched.csv')]),
    _s('fiscal', ['-f']),
    _s('previous-fiscal-auto', ['-p']),
    _s('previous-fiscal-FY24-engineer', ['-p', 'FY24', '-e', 'Smith', 'Jones']),
    _s('previous-calendar-2024', ['-p', '2024']),
    _s('historical', ['-H']),
    _s('vendor', ['--vendor', '-f']),
    _s('combined', ['-c', '-f']),
    {'name': f'{M}-input-csv', 'module': M, 'env': {}, 'setup': _csv,
     'args': lambda sb: ['--input_csv', str(sb / 'input.csv'), '-p', 'FY24']},
    {'name': f'{M}-connect-fails', 'module': M, 'env': FM_ENV, 'args': [],
     'services': {'jdbc_connect': fail(RuntimeError('fake: connection refused'))}},
]
