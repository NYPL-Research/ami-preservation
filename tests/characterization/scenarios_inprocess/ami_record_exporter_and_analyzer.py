"""ami_record_exporter_and_analyzer.py: fmrest finds (per AMI ID and paginated per box barcode),
NYPL Platform (bookops: OAuth token + /items) and SCSB availability over HTTP -> 3-sheet .xlsx."""
import json

import openpyxl
from fmrest.exceptions import FileMakerError

from _common import FM_ENV, PLATFORM_ENV, SCSB_ENV, env, fail, http_routes, write_csv, without

ENV = env(FM_ENV, PLATFORM_ENV, SCSB_ENV)
BOX = '33433111111111'


def _item(ami, barcode=None, box=None, status='Migrated', fmt3='VHS'):
    rec = {'ref_ami_id': ami, 'id_barcode': barcode, 'format_2': 'video cassette analog', 'format_3': fmt3,
           'OBJECTS_MIGRATION_STATUS_active::migration_status': status, 'ux_loc_active_d': 'Shelf 9'}
    if box:
        rec.update({'OBJECTS_parent_from_OBJECTS::id_barcode': box, 'OBJECTS_parent_from_OBJECTS::name_d_calc': 'Box 7',
                    'OBJECTS_parent_from_OBJECTS::ux_loc_active_d': 'ReCAP'})
    else:
        rec.update({'OBJECTS_parent_from_OBJECTS::id_barcode': '', 'OBJECTS_parent_from_OBJECTS::name_d_calc': 'No Box'})
    return rec


BY_ID = {
    '200001': [_item('200001', '33433000200001')],
    '200002': [_item('200002', None, status='Not migrated', fmt3='')],
    '200003': [_item('200003', '33433000200003', BOX)],
    '200004': [_item('200004', '33433000200004', BOX, status='In progress', fmt3='U-matic')],
}
# 103 items in the box -> two pages of 100 (offset 1, 101)
BOX_ITEMS = [_item(str(200003 + i), f'334330003{i:05d}', BOX, status=['Migrated', 'Not migrated', None][i % 3])
             for i in range(103)]


def _find(query, offset, limit, portals):
    q = query[0]
    if 'ref_ami_id' in q:
        return BY_ID.get(q['ref_ami_id'], [])
    return BOX_ITEMS[offset - 1: offset - 1 + limit]


def _scsb(method, url, body):
    bc = body['barcodes'][0]
    if bc == '33433000200001':
        return {'status': 200, 'json': [{'itemBarcode': bc, 'itemAvailabilityStatus': 'Available'}]}
    if bc == BOX:
        return {'status': 200, 'json': [{'itemBarcode': bc, 'itemAvailabilityStatus': 'Not Available'}]}
    return {'status': 500, 'text': 'boom'}


HTTP = http_routes(
    ('POST', r'^https://oauth\.fake\.invalid/oauth/token$', {'status': 200, 'json': {'access_token': 'fake-platform-token', 'expires_in': 3600}}),
    ('GET', r'^https://platform\.nypl\.org/api/v0\.1/items\?.*barcode=' + BOX,
     {'status': 200, 'json': {'data': [{'fixedFields': {'79': {'value': 'rc2ma', 'display': 'Offsite'}}}]}}),
    ('POST', r'^https://scsb\.fake\.invalid/', _scsb),
)


def _setup(sb):
    write_csv(sb / 'ids.csv', ['SPEC AMI IDs'], [['200004'], ['200001'], ['200003'], ['200002'], ['bad'], ['']])
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['Other', 'spec_ami_id'])
    ws.append(['x', 200001])
    ws.append(['y', None])
    wb.save(sb / 'ids.xlsx')
    write_csv(sb / 'missing.csv', ['SPEC_AMI_ID'], [['200001'], ['299999']])


def _args(inp):
    return lambda sb: ['-u', 'fake_fm_user', '-p', 'fake_fm_password', '-i', str(sb / inp), '-o', str(sb / 'out.xlsx')]


M = 'ami_record_exporter_and_analyzer'
SCENARIOS = [
    {'name': f'{M}-csv-full', 'module': M, 'setup': _setup, 'env': ENV, 'args': _args('ids.csv'),
     'services': {'fm_find': _find, 'http': HTTP}},
    {'name': f'{M}-xlsx-input', 'module': M, 'setup': _setup, 'env': ENV, 'args': _args('ids.xlsx'),
     'services': {'fm_find': _find, 'http': HTTP}},
    # An ID with no FileMaker match: fmrest raises FileMakerError(401), which the script does not catch.
    {'name': f'{M}-id-not-found', 'module': M, 'setup': _setup, 'env': ENV, 'args': _args('missing.csv'),
     'services': {'fm_find': _find, 'http': HTTP}},
    {'name': f'{M}-fm-login-fails', 'module': M, 'setup': _setup, 'env': ENV, 'args': _args('ids.csv'),
     'services': {'fm_login': fail(FileMakerError('212', 'Invalid user account and/or password; please try again'))}},
    {'name': f'{M}-platform-token-fails', 'module': M, 'setup': _setup, 'env': ENV, 'args': _args('ids.csv'),
     'services': {'fm_find': _find, 'http': http_routes(('POST', r'oauth/token', {'status': 401, 'json': {'error': 'invalid_client'}}))}},
    {'name': f'{M}-missing-env', 'module': M, 'setup': _setup, 'env': without(ENV, 'SCSB_API_URL', 'OAUTH_SERVER'),
     'args': _args('ids.csv')},
]
