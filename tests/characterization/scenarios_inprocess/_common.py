"""Shared FAKE credentials and response helpers for in-process scenarios.

Every value here is fake. Hosts use the reserved `.invalid` TLD so they can never resolve.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

# FileMaker over JDBC (jaydebeapi) uses AMI_DATABASE*; the Data API (fmrest) scripts and
# fetch_and_export_fm_data use FM_DATABASE*. Both sets are provided so each script reads
# whichever names it actually uses.
FM_ENV = {
    'FM_SERVER': 'fm-prod.fake.invalid',
    'FM_DEV_SERVER': 'fm-dev.fake.invalid',
    'AMI_DATABASE': 'FAKE_AMIDB',
    'AMI_DATABASE_USERNAME': 'fake_jdbc_user',
    'AMI_DATABASE_PASSWORD': 'fake_jdbc_password',
    'FM_DATABASE': 'FAKE_FMDB',
    'FM_DATABASE_USERNAME': 'fake_fm_user',
    'FM_DATABASE_PASSWORD': 'fake_fm_password',
    'FM_LAYOUT': 'fake_layout',
}

# The same settings under the SPEC_* names (Dec 2026); values differ so snapshots show which name won.
SPEC_ENV = {
    'FM_SERVER': 'fm-prod.fake.invalid',
    'FM_DEV_SERVER': 'fm-dev.fake.invalid',
    'SPEC_DATABASE': 'FAKE_SPECDB',
    'SPEC_DATABASE_USERNAME': 'fake_spec_user',
    'SPEC_DATABASE_PASSWORD': 'fake_spec_password',
    'SPEC_LAYOUT': 'fake_spec_layout',
}

TRELLO_ENV = {
    'TRELLO_API_KEY': 'fake-trello-key',
    'TRELLO_TOKEN': 'fake-trello-token',
    'NYPL_MPL_BOARD_ID': 'board-prod-fake',
    'MPS_QUALITY_CONTROL_BOARD_ID': 'board-qc-fake',
    'TRELLO_BENJAMIN_LIST_ID': 'list-benjamin-fake',
    'TRELLO_AUDIO_LIST_ID': 'list-audio-fake',
    'TRELLO_VIDEO_LIST_ID': 'list-video-fake',
    'TRELLO_FILM_LIST_ID': 'list-film-fake',
    'TRELLO_QCQUEUE_LIST_ID': 'list-qcqueue-fake',
    'IN_HOUSE_QC_INBOX_LIST_ID': 'list-qcinbox-fake',
    'TRELLO_SMITH_USERNAME': 'smith_fake',
    'TRELLO_SMITH_LIST_ID': 'list-smith-fake',
    'TRELLO_SMITH_MEMBER_ID': 'member-smith-fake',
}

SCSB_ENV = {'SCSB_API_KEY': 'fake-scsb-key', 'SCSB_API_URL': 'https://scsb.fake.invalid/sharedCollection/itemAvailabilityStatus'}
PLATFORM_ENV = {'OAUTH_CLIENT_ID': 'fake-client-id', 'OAUTH_CLIENT_SECRET': 'fake-client-secret',
                'OAUTH_SERVER': 'https://oauth.fake.invalid'}
PRESERVICA_ENV = {'PRESERVICA_USERNAME': 'fake_prsv_user', 'PRESERVICA_PASSWORD': 'fake_prsv_password',
                  'PRESERVICA_TENANT': 'FAKETENANT'}
ORANGE_ENV = {
    'ORANGE_ACCESS_KEY_TEST': 'FAKEACCESSKEYTEST', 'ORANGE_SECRET_KEY_TEST': 'fake-secret-test',
    'ORANGE_BUCKET_TEST': 'fake-orange-test-bucket',
    'ORANGE_ACCESS_KEY_PROD': 'FAKEACCESSKEYPROD', 'ORANGE_SECRET_KEY_PROD': 'fake-secret-prod',
    'ORANGE_REGION_PROD': 'us-west-2', 'ORANGE_BUCKET_PROD': 'fake-orange-prod-bucket',
}


def env(*parts: dict, **extra) -> dict:
    out = {}
    for p in parts:
        out.update(p)
    out.update(extra)
    return out


def without(base: dict, *names: str) -> dict:
    return {k: v for k, v in base.items() if k not in names}


# --- response helpers --------------------------------------------------------------------

def jdbc_rules(*rules):
    """Handler from (regex, result) pairs matched against whitespace-normalized SQL.
    `result` may be a dict, None, an exception, or a callable(sql, params)."""
    compiled = [(re.compile(pattern, re.S), result) for pattern, result in rules]

    def handler(sql, params):
        for pattern, result in compiled:
            if pattern.search(sql):
                if callable(result) and not isinstance(result, type):
                    result = result(sql, params)
                if isinstance(result, BaseException):
                    raise result
                return result
        raise RuntimeError(f'unscripted SQL: {sql[:120]}')
    return handler


def table(columns, rows):
    return {'columns': list(columns), 'rows': [list(r) for r in rows]}


def http_routes(*routes):
    """Handler from (METHOD, url_regex, response) triples; response may be callable(method, url, body)."""
    compiled = [(m, re.compile(u), r) for m, u, r in routes]

    def handler(method, url, body):
        for m, pattern, resp in compiled:
            if m == method and pattern.search(url):
                return resp(method, url, body) if callable(resp) else resp
        return None  # -> 501 UNSCRIPTED, visible in the snapshot
    return handler


def write_csv(path: Path, header, rows, delimiter=','):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter=delimiter)
        if header:
            w.writerow(header)
        w.writerows(rows)


def touch(path: Path, data: bytes = b'x'):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def fail(exc: BaseException):
    """Handler that raises `exc` whenever it is called."""
    def handler(*args, **kwargs):
        raise exc
    return handler
