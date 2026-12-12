"""clean_spec_csv_to_excel.py: SPEC CSV -> AMIDB import .xlsx; --trello POSTs cards (Trello REST)."""
import json

from _common import TRELLO_ENV, http_routes, write_csv

HEADER = ['ref_ami_id', 'id_barcode', 'id_label_text', 'id.classmark', 'division', 'ref_collection_id', 'title',
          'format_1', 'format_2', 'format_3', 'name_d_calc', 'id_barcode', 'notes', 'ux_loc_active_d', 'migration_status']
ROWS = [
    ['100003', '33433000100003', 'Concert; part 1', '*LT 1', 'MUS', 'C1', 'Gamma Collection', 'Sound Recording',
     'audio reel analog', 'quarter-inch', 'Box 1', '33433999000001', 'line1\nline2', 'ReCAP', 'x'],
    ['100001', '33433000100001', 'Interview "A"', '*LT 2', 'DAN', 'C2', 'Alpha Papers', 'video', 'Betacam SP',
     'Betacam SP', 'Box 1', '33433999000001', '', 'ReCAP', 'x'],
    ['100002', '33433000100002', 'Reel', '*LT 3', 'THE', 'C2', 'Alpha Papers', 'film', '16mm film, optical track',
     '', 'Box 2', '33433999000002', 'n', 'ReCAP', 'x'],
    ['100004', '33433000100004', 'Film', '*LT 4', 'XYZ', 'C3', 'Beta Records', 'film', '16mm film, optical sound',
     '', 'Box 2', '33433999000002', 'n', 'ReCAP', 'x'],
    ['100005', '33433000100005', 'Ephemera', '*LT 5', 'MSS', 'C3', 'Beta Records', 'manuscript', '', '', 'Box 3',
     '33433999000003', '', 'ReCAP', 'x'],
]
CONFIG = {'replacements': [{'find': ';', 'replace': '-'}, {'find': '\\n', 'replace': '-'}, {'find': '"', 'replace': "''"}],
          'format_fixes': {'video cassette digital': ['Betacam SP']}, 'digitizers': {}}


def _setup(sb):
    write_csv(sb / 'spec_export.csv', HEADER, ROWS)
    (sb / 'config.json').write_text(json.dumps(CONFIG))
    (sb / 'out').mkdir()


TRELLO = http_routes(('POST', r'^https://api\.trello\.com/1/cards\?', {'status': 200, 'json': {'id': 'new'}}))
M = 'clean_spec_csv_to_excel'


def _args(*extra):
    return lambda sb: ['-i', str(sb / 'spec_export.csv'), '-p', 'PRJ-9', '-o', str(sb / 'out'), *extra]


SCENARIOS = [
    {'name': f'{M}-programmatic-workorder', 'module': M, 'setup': _setup, 'args': _args('-pt', 'programmatic', '-w', 'WO-77')},
    {'name': f'{M}-vendor', 'module': M, 'setup': _setup, 'args': _args('-v')},
    {'name': f'{M}-trello-per-box', 'module': M, 'setup': _setup, 'env': TRELLO_ENV, 'services': {'http': TRELLO},
     'args': _args('-pt', 'researcher', '-w', 'WO-77', '-t')},
    {'name': f'{M}-trello-single-card', 'module': M, 'setup': _setup, 'env': TRELLO_ENV,
     'services': {'http': http_routes(('POST', r'/1/cards', {'status': 400, 'text': 'invalid idList'}))},
     'args': _args('-pt', 'priority', '-w', 'WO-77', '-t', '--single-card')},
    {'name': f'{M}-missing-project-type', 'module': M, 'setup': _setup, 'args': _args()},
    {'name': f'{M}-no-destination', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'spec_export.csv'), '-p', 'PRJ-9', '-pt', 'public']},
]
