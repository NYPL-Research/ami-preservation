"""prsv_download.py: Preservica REST over requests.Session: token login, content search, representation
and bitstream XML, resumable (Range) streaming download with fixity check. All HTTP faked."""
import hashlib
import json
import re
from urllib.parse import parse_qs

from _common import PRESERVICA_ENV, write_csv

BASE = 'https://nypl.preservica.com'
PAYLOAD = {'co-1111': b'preservation master bytes', 'co-2222': b'second file', 'co-3333': b'corrupted!!'}
NAMES = {'co-1111': 'myd_100001_v01_pm.mkv', 'co-2222': 'myd_100001_v01_pm.json', 'co-3333': 'mym_100002_v01f01_pm.flac'}
UUID = {'co-1111': '11111111-aaaa-bbbb-cccc-000000000001', 'co-2222': '22222222-aaaa-bbbb-cccc-000000000002',
        'co-3333': '33333333-aaaa-bbbb-cccc-000000000003'}
BY_UUID = {v: k for k, v in UUID.items()}


def _bitstream_xml(co):
    data = PAYLOAD[co]
    digest = hashlib.md5(data).hexdigest() if co != 'co-3333' else '0' * 32
    return (f'<BitstreamResponse xmlns="http://preservica.com/EntityAPI/v7.0" xmlns:xip="http://preservica.com/XIP/v7.0">'
            f'<xip:Bitstream><xip:Filename>{NAMES[co]}</xip:Filename><xip:FileSize>{len(data)}</xip:FileSize>'
            f'<xip:Fixities><xip:Fixity><xip:FixityAlgorithm>MD5</xip:FixityAlgorithm><xip:FixityValue>{digest}'
            f'</xip:FixityValue></xip:Fixity></xip:Fixities></xip:Bitstream></BitstreamResponse>')


def _rep_xml(cos):
    items = ''.join(f'<ContentObject>{BASE}/api/entity/content-objects/{UUID[c]}</ContentObject>' for c in cos)
    return f'<RepresentationResponse xmlns="http://preservica.com/EntityAPI/v7.0"><ContentObjects>{items}</ContentObjects></RepresentationResponse>'


def make_http(expire_once=False, login_ok=True):
    state = {'expired': not expire_once}

    def http(method, url, body):
        path = url[len(BASE):] if url.startswith(BASE) else url
        if path == '/api/accesstoken/login':
            return {'status': 200, 'json': {'token': 'fake-access-token'}} if login_ok else {'status': 403, 'text': 'denied'}
        if path.startswith('/api/content/search'):
            q = json.loads(parse_qs(body)['q'][0])
            ami = q['fields'][0]['values'][0]
            md = {'100001': [[{'name': 'xip.title', 'value': 'myd_100001'}, {'name': 'id', 'value': 'io-1'}]],
                  '100002': [[{'name': 'xip.title', 'value': 'mym_100002'}, {'name': 'id', 'value': 'io-2'}]]}.get(ami, [])
            return {'status': 200, 'json': {'success': True, 'value': {'metadata': md}}}
        m = re.match(r'/api/entity/information-objects/(io-\d)/representations/(\w+)$', path)
        if m:
            if not state['expired']:
                state['expired'] = True
                return {'status': 401, 'text': 'token expired'}
            io, rep = m.groups()
            if io == 'io-2' and rep == 'preservation_2':
                return {'status': 404, 'text': 'not found'}
            cos = ['co-1111', 'co-2222', 'co-1111'] if io == 'io-1' else ['co-3333']
            return {'status': 200, 'content': _rep_xml(cos)}
        m = re.match(r'/api/entity/content-objects/([0-9a-f-]+)/generations/latest-active/bitstreams/1(/content)?$', path)
        if m:
            co = BY_UUID[m.group(1)]
            if not m.group(2):
                return {'status': 200, 'content': _bitstream_xml(co)}
            return {'status': 200, 'content': PAYLOAD[co]}
        return None
    return http


def _resume_http():
    base = make_http()

    def http(method, url, body):
        # A pre-existing .part triggers a Range request; answer 206 with the remaining bytes.
        if url.endswith('/content') and BY_UUID[url.split('/content-objects/')[1].split('/')[0]] == 'co-1111':
            return {'status': 206, 'content': PAYLOAD['co-1111'][len(b'preservation '):]}
        return base(method, url, body)
    return http


def _setup(sb):
    write_csv(sb / 'ids.csv', None, [['100001'], ['abc'], [' 100002 '], ['100009']])
    (sb / 'creds.ini').write_text('[default]\nusername = ini_fake_user\npassword = ini_fake_pw\ntenant = INITENANT\n')


def _setup_resume(sb):
    _setup(sb)
    (sb / 'dl').mkdir()
    (sb / 'dl' / 'myd_100001_v01_pm.mkv.part').write_bytes(b'preservation ')


M = 'prsv_download'
SCENARIOS = [
    {'name': f'{M}-ids-production', 'module': M, 'setup': _setup, 'env': PRESERVICA_ENV,
     'services': {'http': make_http(expire_once=True)}, 'args': lambda sb: ['--ids', '100001', '100002', '12345x', '100009', '-o', str(sb / 'dl')]},
    {'name': f'{M}-csv-access-config-file', 'module': M, 'setup': _setup,
     'services': {'http': make_http()}, 'args': lambda sb: ['-c', str(sb / 'ids.csv'), '-r', 'access', '-o', str(sb / 'dl'),
                                                             '--config-file', str(sb / 'creds.ini'), '-v']},
    {'name': f'{M}-resume-partial', 'module': M, 'setup': _setup_resume, 'env': PRESERVICA_ENV,
     'services': {'http': _resume_http()}, 'args': lambda sb: ['--ids', '100001', '-r', 'preservation', '-o', str(sb / 'dl')]},
    {'name': f'{M}-login-fails', 'module': M, 'setup': _setup, 'env': PRESERVICA_ENV,
     'services': {'http': make_http(login_ok=False)}, 'args': ['--ids', '100001']},
    # No env credentials and no readable ~/.preservica_credentials.ini (HOME is the sandbox).
    {'name': f'{M}-no-credentials', 'module': M, 'setup': _setup, 'args': ['--ids', '100001']},
]
