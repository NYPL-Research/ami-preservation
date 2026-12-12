"""update_vendor_collection_titles.py: fill cmsCollectionTitle from a collections CSV (no services)."""
from _common import write_csv


def _setup(sb):
    write_csv(sb / 'collections.csv', ['c # ', 'c title'], [['C1', 'First Collection '], ['C2', 'Second, with comma']])
    write_csv(sb / 'collections.tsv', ['c #', 'c title'], [['C1', 'Tab Title']], delimiter='\t')
    write_csv(sb / 'vendor.csv', ['bibliographic.primaryID', ' bibliographic.cmsCollectionID', 'cmsCollectionTitle '],
              [['100001', 'C1', 'old'], ['100002', ' C2 ', ''], ['100003', 'C9', 'unchanged']])
    write_csv(sb / 'vendor.tsv', ['bibliographic.primaryID', 'bibliographic.cmsCollectionID', 'cmsCollectionTitle'],
              [['100001', 'C1', '']], delimiter='\t')
    write_csv(sb / 'bad_vendor.csv', ['bibliographic.primaryID', 'bibliographic.cmsCollectionID'], [['1', 'C1']])
    write_csv(sb / 'bad_collections.csv', ['number', 'title'], [['C1', 'x']])


M = 'update_vendor_collection_titles'
SCENARIOS = [
    {'name': f'{M}-csv', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-v', str(sb / 'vendor.csv'), '-c', str(sb / 'collections.csv'), '-o', str(sb / 'out.csv')]},
    {'name': f'{M}-tsv', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-v', str(sb / 'vendor.tsv'), '-c', str(sb / 'collections.tsv'), '-o', str(sb / 'out.tsv')]},
    {'name': f'{M}-missing-title-column', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-v', str(sb / 'bad_vendor.csv'), '-c', str(sb / 'bad_collections.csv'), '-o', str(sb / 'out.csv')]},
]
