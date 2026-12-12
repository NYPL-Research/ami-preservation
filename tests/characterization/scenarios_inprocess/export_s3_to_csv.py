"""export_s3_to_csv.py: boto3.client('s3').list_objects_v2 pagination -> CSV."""
import datetime

from botocore.exceptions import ClientError

from _common import fail

T = datetime.datetime(2024, 5, 1, 12, 0, 0, tzinfo=datetime.timezone.utc)


def _list(service, op, kwargs):
    if 'ContinuationToken' not in kwargs:
        return {'Contents': [{'Key': 'a_100001_v01_sc.mp4', 'LastModified': T, 'Size': 10},
                             {'Key': 'a_100001_v01_sc.json', 'LastModified': T, 'Size': 2}],
                'IsTruncated': True, 'NextContinuationToken': 'tok-2'}
    return {'Contents': [{'Key': 'b,with,commas.mp4', 'LastModified': T, 'Size': 3}], 'IsTruncated': False}


M = 'export_s3_to_csv'
SCENARIOS = [
    {'name': f'{M}-paginated', 'module': M, 'services': {'aws': _list},
     'args': lambda sb: ['-b', 'fake-bucket', '-o', str(sb / 'objects.csv')]},
    {'name': f'{M}-empty-bucket', 'module': M, 'services': {'aws': lambda s, o, k: {'KeyCount': 0}},
     'args': lambda sb: ['-b', 'fake-bucket', '-o', str(sb / 'objects.csv')]},
    {'name': f'{M}-access-denied', 'module': M,
     'services': {'aws': fail(ClientError({'Error': {'Code': 'AccessDenied', 'Message': 'fake denied'}}, 'ListObjectsV2'))},
     'args': lambda sb: ['-b', 'fake-bucket', '-o', str(sb / 'objects.csv')]},
]
