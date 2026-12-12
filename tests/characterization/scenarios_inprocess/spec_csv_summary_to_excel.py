"""spec_csv_summary_to_excel.py: SPEC CSV -> 2-sheet summary .xlsx. All work happens at module level
(there is no main(), although pyproject declares a `main` entry point)."""
from _common import write_csv

HEADER = ['ref_ami_id', 'id_barcode', 'format_3', 'name_d_calc', 'id_barcode.1', 'ux_loc_active_d']
ROWS = [['100001', '33433000100001', 'VHS', ' Box 1 ', '33433999000001', ' ReCAP '],
        ['100002', '33433000100002', 'VHS', 'Box 1', '33433999000001', 'ReCAP'],
        ['100003', '33433000100003', 'U-matic', 'Box 2', ' 33433999000002', 'Offsite'],
        ['100003', '33433000100003', 'U-matic', 'Box 2', '33433999000002', 'Offsite'],
        ['100004', '33433000100004', 'DAT', 'Box 3', '', 'Shelf']]


def _setup(sb):
    write_csv(sb / 'spec.csv', HEADER, ROWS)
    (sb / 'latin1.csv').write_bytes(('\n'.join([','.join(HEADER)] + [','.join(r) for r in ROWS]) + '\nx,y,Café,Box é,1,Loc\n').encode('latin-1'))


M = 'spec_csv_summary_to_excel'
SCENARIOS = [
    {'name': f'{M}-basic', 'module': M, 'setup': _setup, 'args': lambda sb: ['-s', str(sb / 'spec.csv'), '-d', str(sb / 'out.xlsx')]},
    {'name': f'{M}-latin1', 'module': M, 'setup': _setup, 'args': lambda sb: ['-s', str(sb / 'latin1.csv'), '-d', str(sb / 'out.xlsx')]},
]
