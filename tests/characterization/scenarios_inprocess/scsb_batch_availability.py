"""scsb_batch_availability.py: POST barcodes in batches of 100 to SCSB_API_URL; sleeps 5s between batches."""
import requests

from _common import SCSB_ENV, write_csv, without


def _setup(sb):
    rows = [[f'S{i}', f'334330{i:08d}', 'Bldg', 'Rm', f'R{i}'] for i in range(1, 151)]
    rows[3][1] = ' 33433000000004 '
    write_csv(sb / 'in.csv', ['SPEC_ID', 'id_barcode ', 'building', 'room', 'row'], rows)


def _ok(method, url, body):
    out = []
    for bc in body['barcodes']:
        if bc.endswith('7'):
            continue  # SCSB omits unknown barcodes -> not_found_in_map
        out.append({'itemBarcode': bc, 'itemAvailabilityStatus': 'Available' if int(bc[-2:]) % 3 else 'Not Available'})
    return {'status': 200, 'json': out}


def _second_batch_fails(method, url, body):
    if len(body['barcodes']) < 100:
        return {'status': 503, 'text': 'unavailable'}
    return _ok(method, url, body)


M = 'scsb_batch_availability'
SCENARIOS = [
    {'name': f'{M}-two-batches', 'module': M, 'setup': _setup, 'env': SCSB_ENV, 'services': {'http': _ok},
     'args': lambda sb: [str(sb / 'in.csv'), str(sb / 'out.csv')]},
    {'name': f'{M}-http-error-and-bad-json', 'module': M, 'setup': _setup, 'env': SCSB_ENV,
     'services': {'http': _second_batch_fails}, 'args': lambda sb: [str(sb / 'in.csv'), str(sb / 'out.csv')]},
    {'name': f'{M}-connection-error', 'module': M, 'setup': _setup, 'env': SCSB_ENV,
     'services': {'http': lambda m, u, b: requests.ConnectionError('fake: connection reset')},
     'args': lambda sb: [str(sb / 'in.csv'), str(sb / 'out.csv')]},
    {'name': f'{M}-missing-env', 'module': M, 'setup': _setup, 'env': without(SCSB_ENV, 'SCSB_API_KEY'),
     'args': lambda sb: [str(sb / 'in.csv'), str(sb / 'out.csv')]},
]
