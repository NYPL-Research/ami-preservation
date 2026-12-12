"""compare_aws_eavie.py: compare an S3 key listing (TSV) with a streaming-platform CSV (no services)."""
from _common import write_csv


def _setup(sb):
    write_csv(sb / 'bucket.tsv', None, [['axv_211010_v01_sc.json', '2024-01-01', '12'], ['axv_211010_v01_sc.mp4', 'x', '1'],
                                        ['myd_300001_v01_sc.mp4'], ['noid.mp4'], ['scb_12345_v01_sc.mp4'], [],
                                        ['mym_300002_v01f01_em.mp4']], delimiter='\t')
    write_csv(sb / 'streaming.csv', ['item_idf', 'media_available'],
              [['211010', 'FALSE'], ['300001', 'true'], ['300002', 'false'], ['999999', 'FALSE']])
    write_csv(sb / 'streaming_ok.csv', ['item_idf', 'media_available'], [['211010', 'TRUE']])


M = 'compare_aws_eavie'
SCENARIOS = [
    {'name': f'{M}-issues', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-b', str(sb / 'bucket.tsv'), '-s', str(sb / 'streaming.csv'), '-o', str(sb / 'issues_out.txt')]},
    {'name': f'{M}-no-issues-default-output', 'module': M, 'setup': _setup,
     'args': lambda sb: ['-b', str(sb / 'bucket.tsv'), '-s', str(sb / 'streaming_ok.csv')]},
]
