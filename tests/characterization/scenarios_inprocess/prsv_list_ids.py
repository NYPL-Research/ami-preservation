"""prsv_list_ids.py: page through Preservica search, write prsv_all_ami_ids_<date>.csv.
It does `from prsv_download import ...` (not a package-relative import), so it only works when run
as a file from ami_scripts/ (mode 'script'); `python -m ami_scripts.prsv_list_ids` fails to import."""
import json
from urllib.parse import parse_qs

from _common import PRESERVICA_ENV

BASE = 'https://nypl.preservica.com'
PAGES = {0: ['300003', '100001'], 2: ['200002'], 3: []}


def _http(method, url, body):
    if url == f'{BASE}/api/accesstoken/login':
        return {'status': 200, 'json': {'token': 'fake-access-token'}}
    if url.startswith(f'{BASE}/api/content/search'):
        form = parse_qs(body)
        ids = PAGES.get(int(form['start'][0]), [])
        md = [[{'name': 'specObject.amiId', 'value': i}] for i in ids]
        return {'status': 200, 'json': {'value': {'metadata': md}}}
    return None


M = 'prsv_list_ids'
SCENARIOS = [
    {'name': f'{M}-as-module-import-error', 'module': M, 'env': PRESERVICA_ENV, 'services': {'http': _http}, 'args': []},
    {'name': f'{M}-as-script', 'module': M, 'mode': 'script', 'env': PRESERVICA_ENV, 'services': {'http': _http},
     'args': lambda sb: ['-o', str(sb / 'out')]},
    {'name': f'{M}-as-script-search-500', 'module': M, 'mode': 'script', 'env': PRESERVICA_ENV,
     'services': {'http': lambda m, u, b: {'status': 200, 'json': {'token': 't'}} if 'login' in u else {'status': 500, 'text': 'boom'}},
     'args': []},
]
