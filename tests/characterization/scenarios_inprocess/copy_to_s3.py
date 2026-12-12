"""copy_to_s3.py: validate bags, then boto3 S3 uploads (SSO profile or Orange Logic keys from env);
--check_only/--check_and_upload list the bucket; --transcode runs ffmpeg (subprocess faked)."""
import json

from botocore.exceptions import ClientError, ProfileNotFound

from _common import ORANGE_ENV, fail, touch, without


def _bag(root, name, files, barcode='33433000000001'):
    bag = root / name
    touch(bag / 'manifest-md5.txt', b'')
    touch(bag / 'bagit.txt', b'')
    for rel in files:
        p = bag / 'data' / rel
        if rel.endswith('.json'):
            media = rel.rsplit('/', 1)[-1].replace('.json', '.flac' if '_em' in rel else '.mp4')
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({'asset': {'referenceFilename': media}, 'bibliographic': {'barcode': barcode}}))
        else:
            touch(p)


def _setup(sb):
    root = sb / 'bags'
    _bag(root, 'myd_100001', ['ServiceCopies/myd_100001_v01_sc.mp4', 'ServiceCopies/myd_100001_v01_sc.json',
                              'PreservationMasters/myd_100001_v01_pm.mkv', 'ServiceCopies/._myd_100001_v01_sc.mp4'])
    _bag(root, 'mym_200002', ['EditMasters/mym_200002_v01f01_em.flac', 'EditMasters/mym_200002_v01f01_em.json',
                              'EditMasters/mym_200002_v01f02_em.flac', 'EditMasters/mym_200002_v01f02_em.json'])
    _bag(root, 'axv_300003', ['ServiceCopies/axv_300003_v01_sc.mp4', 'ServiceCopies/axv_300003_v01_sc.json'], barcode='12345')
    _bag(root, 'scb_400004', ['PreservationMasters/scb_400004_v01_pm.mkv'])


def _pages(service, op, kwargs):
    prefix = kwargs.get('Prefix', '')
    keys = ['myd_100001_v01_sc.mp4', 'myd_100001_v01_sc.json', 'mym_200002_v01f01_em.mp4', 'mym_200002_v01f01_em.json']
    return [{'Contents': [{'Key': k} for k in keys if k.startswith(prefix)]}, {}]


def _upload_fails_for_json(service, op, kwargs):
    if op == 'upload_file' and kwargs['Key'].endswith('em.json'):
        raise ClientError({'Error': {'Code': 'AccessDenied', 'Message': 'fake denied'}}, 'PutObject')
    return {}


def _args(*extra):
    return lambda sb: ['-d', str(sb / 'bags'), *extra]


M = 'copy_to_s3'
SCENARIOS = [
    {'name': f'{M}-sso-upload', 'module': M, 'setup': _setup, 'args': _args('-p', 'fake-profile'),
     'services': {'aws': _upload_fails_for_json}},
    {'name': f'{M}-check-only', 'module': M, 'setup': _setup, 'args': _args('-c'), 'services': {'aws_pages': _pages}},
    {'name': f'{M}-check-and-upload-transcode-dry-run', 'module': M, 'setup': _setup,
     'args': _args('--check_and_upload', '--transcode', '--dry_run'), 'services': {'aws_pages': _pages}},
    # Non-dry transcode: ffmpeg is faked so no .mp4 appears; uploads of the would-be mp4s fail as missing.
    {'name': f'{M}-check-and-upload-transcode', 'module': M, 'setup': _setup,
     'args': _args('--check_and_upload', '--transcode'), 'services': {'aws_pages': _pages}},
    {'name': f'{M}-orange-test', 'module': M, 'setup': _setup, 'env': ORANGE_ENV, 'args': _args('--orange-test', '-p', 'ignored')},
    {'name': f'{M}-orange-prod-check-only', 'module': M, 'setup': _setup, 'env': ORANGE_ENV,
     'args': _args('--orange-prod', '-c'), 'services': {'aws_pages': _pages}},
    {'name': f'{M}-orange-prod-missing-env', 'module': M, 'setup': _setup, 'env': without(ORANGE_ENV, 'ORANGE_BUCKET_PROD'),
     'args': _args('--orange-prod')},
    {'name': f'{M}-orange-both-flags', 'module': M, 'setup': _setup, 'env': ORANGE_ENV,
     'args': _args('--orange-prod', '--orange-test')},
    {'name': f'{M}-sso-expired', 'module': M, 'setup': _setup, 'args': _args('-p', 'fake-profile'),
     'services': {'aws': fail(ClientError({'Error': {'Code': 'ExpiredToken', 'Message': 'fake expired'}}, 'GetCallerIdentity'))}},
    {'name': f'{M}-profile-not-found', 'module': M, 'setup': _setup, 'args': _args(),
     'services': {'aws_session': fail(ProfileNotFound(profile='default'))}},
    {'name': f'{M}-invalid-directory', 'module': M, 'args': lambda sb: ['-d', str(sb / 'nope')]},
]
