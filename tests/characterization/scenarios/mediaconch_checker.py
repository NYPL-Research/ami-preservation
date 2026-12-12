"""Scenarios for mediaconch_checker.py (assign NYPL MediaConch policies from JSON, run, report)."""
import json
from pathlib import Path

import fixtures as fx
import fixtures_bags_extra as fb

M = 'mediaconch_checker'


def _bags(sb: Path):
    d = sb / 'bags'
    fb.video_bag(d, '123456')                                  # video PM (FFV1) + SC (H.264)
    fb.audio_bag(d, '234567')                                  # audio PM + EM
    # data optical disc: no policy -> ineligible
    b = d / '345678'
    iso = fx.video(b / 'data/PreservationMasters/myd_345678_v01_pm.mkv', seconds=1)
    fb.fix_mtimes(b)
    side = fb.sidecar(iso, 'data optical disc', 'CD-ROM')
    fx.write_json(iso.with_suffix('.json'), side)
    # media with JSON missing, and JSON missing a key
    b = d / '456789'
    fx.audio(b / 'data/PreservationMasters/myd_456789_v01_pm.flac', seconds=1, codec='flac')
    fx.audio(b / 'data/EditMasters/myd_456789_v01_em.flac', seconds=1, codec='flac', rate=48000)
    fx.write_json(b / 'data/EditMasters/myd_456789_v01_em.json', {'asset': {'fileRole': 'em'}})
    fb.fix_mtimes(d)


def _args(*extra):
    return lambda sb: ['-a', str(sb / 'bags'), '-p', str(fb.POLICIES), *extra]


SCENARIOS = [
    {'name': f'{M}-default', 'module': M, 'setup': _bags, 'env': fb.TQDM_ENV, 'args': _args()},
    {'name': f'{M}-simple-nogroup', 'module': M, 'setup': _bags, 'env': fb.TQDM_ENV, 'args': _args('-fs', '-gn')},
    {'name': f'{M}-outcome-v5', 'module': M, 'setup': _bags, 'env': fb.TQDM_ENV, 'args': _args('-go', '-v', '5')},
    {'name': f'{M}-policy-v1-pcm-flex', 'module': M, 'setup': _bags, 'env': fb.TQDM_ENV,
     'args': _args('-gp', '-v', '1', '--pcm', '--flex')},
    {'name': f'{M}-missing-dir', 'module': M, 'setup': lambda sb: None, 'env': fb.TQDM_ENV,
     'args': lambda sb: ['-a', str(sb / 'nope'), '-p', str(fb.POLICIES)]},
]
