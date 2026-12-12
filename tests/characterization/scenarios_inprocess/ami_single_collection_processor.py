"""ami_single_collection_processor.py: paginated fmrest find by ref_collection_id (with OBJ_ISSUES portal)
-> multi-sheet .xlsx (+ optional PDF); --check-aws builds an S3 inventory via boto3."""
from botocore.exceptions import ClientError
from fmrest.exceptions import FileMakerError

from _common import FM_ENV, fail, without

STATUSES = ['Migrated', 'Not migrated', 'Migration failed (will not retry)', 'In progress', '']
FORMATS = [('video', 'video cassette analog', 'VHS'), ('sound recording', 'audio reel analog', 'quarter-inch'),
           ('film', '16mm film, optical sound', ''), ('digital carrier', 'data optical disc', 'CD-R'),
           ('box - record carton', '', ''), ('Painting', '', '')]


def _records():
    out = []
    for i in range(107):  # > one page of 100
        f1, f2, f3 = FORMATS[i % len(FORMATS)]
        rec = {'ref_ami_id': str(600000 + (i * 7919) % 1000) if i != 5 else 'not-an-id',
               'OBJ_AMI_ITEMS_from_OBJECTS::id.classmark': f' *LT-{i} ', 'id_barcode': f'334330006{i:05d}',
               'id_label_text': f'Item {i}', 'OBJECTS_MIGRATION_STATUS_active::migration_status': STATUSES[i % len(STATUSES)],
               'format_1': f1, 'format_2': f2, 'format_3': f3,
               'OBJECTS_parent_from_OBJECTS::name_d_calc': f'Box {i // 20}',
               'OBJECTS_parent_from_OBJECTS::id_barcode': f'3343399900{i // 20:04d}', 'ux_loc_active_d': 'ReCAP',
               'active': '0' if i % 17 == 3 else '1', 'portal_OBJ_ISSUES': []}
        if i % 9 == 0:
            rec['portal_OBJ_ISSUES'] = [{'OBJ_ISSUES::type': 'Physical', 'OBJ_ISSUES::issue': 'Mold', 'OBJ_ISSUES::notes': 'n'},
                                        {'OBJ_ISSUES::type': 'Content', 'OBJ_ISSUES::issue': 'Dropouts', 'OBJ_ISSUES::notes': None}]
        out.append(rec)
    return out


RECS = _records()


def _find(query, offset, limit, portals):
    if query[0].get('ref_collection_id') != 'C12345':
        return []
    return RECS[offset - 1: offset - 1 + limit]


def _pages(service, op, kwargs):
    return [{'Contents': [{'Key': 'myd_600000_v01_sc.mp4'}, {'Key': 'myd_600000_v01_sc.json'}, {'Key': 'readme.txt'}]},
            {'Contents': [{'Key': f'mym_{600000 + (i * 7919) % 1000}_v01f01_em.flac'} for i in range(0, 107, 10)]},
            {}]


def _sts_denied(service, op, kwargs):
    if op == 'get_caller_identity':
        raise ClientError({'Error': {'Code': 'ExpiredToken', 'Message': 'fake token expired'}}, 'GetCallerIdentity')
    return {}


M = 'ami_single_collection_processor'
SCENARIOS = [
    {'name': f'{M}-env-creds-pdf', 'module': M, 'env': FM_ENV, 'services': {'fm_find': _find},
     'args': ['-c', 'C12345', '--pdf']},
    # -o with --pdf: the PDF goes next to the Excel file, not to the Desktop
    {'name': f'{M}-output-pdf', 'module': M, 'env': FM_ENV, 'services': {'fm_find': _find},
     'args': lambda sb: ['-c', 'C12345', '--pdf', '-o', str(sb / 'reports' / 'out.xlsx')]},
    {'name': f'{M}-cli-creds-output-verbose', 'module': M, 'env': without(FM_ENV, 'FM_DATABASE_USERNAME', 'FM_DATABASE_PASSWORD'),
     'services': {'fm_find': _find}, 'args': lambda sb: ['-u', 'cli_user', '-p', 'cli_pw', '-c', 'C12345', '-v',
                                                         '-o', str(sb / 'reports' / 'out.xlsx')]},
    {'name': f'{M}-check-aws', 'module': M, 'env': FM_ENV, 'services': {'fm_find': _find, 'aws_pages': _pages},
     'args': ['-c', 'C12345', '--check-aws', '--aws-profile', 'fake-profile']},
    {'name': f'{M}-check-aws-auth-fails', 'module': M, 'env': FM_ENV, 'services': {'fm_find': _find, 'aws': _sts_denied},
     'args': ['-c', 'C12345', '--check-aws']},
    # No records: fmrest raises 401, so the "No data found" branch is never reached.
    {'name': f'{M}-no-records', 'module': M, 'env': FM_ENV, 'services': {'fm_find': _find}, 'args': ['-c', 'C99999']},
    {'name': f'{M}-login-fails', 'module': M, 'env': FM_ENV,
     'services': {'fm_login': fail(FileMakerError('212', 'Invalid user account and/or password; please try again'))},
     'args': ['-c', 'C12345']},
    {'name': f'{M}-missing-creds', 'module': M, 'env': without(FM_ENV, 'FM_DATABASE_PASSWORD'), 'args': ['-c', 'C12345']},
    {'name': f'{M}-missing-layout', 'module': M, 'env': without(FM_ENV, 'FM_LAYOUT'), 'args': ['-c', 'C12345']},
]
