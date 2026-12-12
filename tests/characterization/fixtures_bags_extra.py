"""Deterministic AMI bags, JSON sidecars, and helpers for the bag/JSON/rsync/MediaConch scenarios.

Builds small but realistic NYPL AMI material:

  * media from fixtures.py, with a fixed modification time (several scripts read mtimes
    through MediaInfo to fill or check technical.dateCreated);
  * JSON sidecars whose technical block matches the media exactly (computed with
    pymediainfo the same way validate_ami_bags.py reads it), modeled on the ami-metadata
    2.0 samples;
  * BagIt bags written by hand (fixed Bagging-Date, sorted manifests) so every byte is
    identical from run to run.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
import stat
from pathlib import Path

import fixtures as fx

HERE = Path(__file__).resolve().parent
DATA = HERE / 'fixture_data'
REPO = HERE.parents[1]
POLICIES = REPO / 'ami_scripts' / 'MediaconchPolicies'

# 2024-03-15 12:00 America/New_York (16:00 UTC): same calendar date in local time and UTC.
FIXED_MTIME = 1710518400
BAGGING_DATE = '2024-03-15'
BAG_AGENT = 'bagit.py v1.8.1 <https://github.com/LibraryOfCongress/bagit-python>'

# ---------------------------------------------------------------- generic helpers


def fix_mtimes(root: Path, ts: int = FIXED_MTIME) -> None:
    """Give every file and directory under `root` (and root itself) the same mtime."""
    root = Path(root)
    paths = [root] + sorted(root.rglob('*')) if root.is_dir() else [root]
    for p in paths:
        os.utime(p, (ts, ts))


def md5(path: Path) -> str:
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def write_text(path: Path, text: str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


# ---------------------------------------------------------------- JSON sidecars

def _human(ms: int) -> str:
    return f'{ms // 3600000:0>2}:{(ms % 3600000) // 60000:0>2}:{(ms % 60000) // 1000:0>2}.{ms % 1000:0>3}'


def technical(media: Path) -> dict:
    """technical block matching what validate_ami_bags.py derives from the file."""
    from pymediainfo import MediaInfo
    general = next(t for t in MediaInfo.parse(str(media)).tracks if t.track_type == 'General')
    duration = int(float(general.duration)) if general.duration else 0
    tech = {
        'filename': media.stem,
        'extension': media.suffix[1:],
        'dateCreated': datetime.datetime.fromtimestamp(media.stat().st_mtime, datetime.timezone.utc).strftime('%Y-%m-%d'),
        'fileFormat': general.format,
        'fileSize': {'measure': int(general.file_size), 'unit': 'B'},
        'durationMilli': {'measure': duration, 'unit': 'ms'},
        'durationHuman': _human(duration),
    }
    if general.audio_codecs:
        codecs = general.audio_codecs
        tech['audioCodec'] = '|'.join({x.strip() for x in codecs.split('/')}) if '/' in codecs else codecs
    if general.codecs_video:
        tech['videoCodec'] = general.codecs_video
    return tech


def sidecar(media: Path, obj_type: str, obj_format: str, *, division: str = 'myd', title: str = 'Test Object',
            tech_overrides: dict | None = None, drop_tech: tuple = (), extra: dict | None = None) -> dict:
    """A 2.0-style NYPL JSON sidecar for `media` (realistic but compact)."""
    stem = media.stem
    parts = stem.split('_')
    tech = technical(media)
    tech.update(tech_overrides or {})
    for key in drop_tech:
        tech.pop(key, None)
    data = {
        'asset': {'referenceFilename': media.name, 'fileRole': parts[-1], 'schemaVersion': '2.0.0'},
        'bibliographic': {
            'primaryID': parts[1], 'cmsItemID': parts[1], 'cmsCollectionID': '12345',
            'barcode': '33433123456789', 'divisionCode': division, 'vernacularDivisionCode': 'DAN',
            'classmark': '*MGZIDVD 5-1234', 'title': title,
        },
        'technical': tech,
        'source': {
            'object': {'type': obj_type, 'format': obj_format, 'volumeNumber': 1},
            'physicalDescription': {'stockManufacturer': 'Sony', 'baseMaterial': 'polyester'},
            'audioRecording': {'audioSoundField': 'stereo', 'numberOfAudioTracks': 2},
        },
        'digitizationProcess': {
            'playbackDevice': {'manufacturer': 'Sony', 'model': 'SVO-5800', 'serialNumber': '12345'},
            'captureSoftware': {'manufacturer': 'Vrecord', 'productName': 'vrecord', 'version': '2023-08-07', 'platform': 'macOS'},
        },
        'digitizer': {
            'operator': {'firstName': 'Jane', 'lastName': 'Doe'},
            'organization': {'name': 'NYPL', 'address': {'street1': '40 Lincoln Center Plaza', 'city': 'New York',
                                                          'state': 'NY', 'postalCode': '10023'}},
        },
    }
    if obj_type.startswith('video'):
        data['source']['contentSpecifications'] = {'broadcastStandard': 'NTSC', 'colorBW': 'color'}
        data['source']['physicalDescription'].update({'tapeWidth': {'measure': 0.5, 'unit': 'in'},
                                                      'oxideMaterial': 'ferric oxide'})
        data['digitizationProcess']['timeBaseCorrector'] = {'manufacturer': 'DPS', 'model': 'DPS-575', 'serialNumber': '575'}
        data['digitizationProcess']['analogDigitalConverter'] = {'manufacturer': 'AJA', 'model': 'Kona LHi', 'serialNumber': 'K1'}
    for key, value in (extra or {}).items():
        data[key] = value
    return data


def write_sidecar(media: Path, obj_type: str, obj_format: str, **kw) -> Path:
    path = media.with_suffix('.json')
    path.write_text(json.dumps(sidecar(media, obj_type, obj_format, **kw), indent=4) + '\n')
    return path


# ---------------------------------------------------------------- media + objects

VIDEO_TYPE, VIDEO_FORMAT = 'video cassette analog', 'VHS'
AUDIO_TYPE, AUDIO_FORMAT = 'audio reel analog', 'quarter-inch open-reel audio'


def video_object(dest: Path, ami_id: str, *, division: str = 'myd', sc: bool = True, **sidecar_kw) -> list[Path]:
    """PreservationMasters/ (FFV1 MKV) and optionally ServiceCopies/ (H.264 MP4) with sidecars."""
    out = []
    pm = fx.video(dest / 'PreservationMasters' / f'{division}_{ami_id}_v01_pm.mkv', seconds=1)
    out.append(pm)
    if sc:
        out.append(fx.video(dest / 'ServiceCopies' / f'{division}_{ami_id}_v01_sc.mp4', seconds=1,
                            container='mp4', vcodec='libx264'))
    fix_mtimes(dest)
    for media in list(out):
        out.append(write_sidecar(media, VIDEO_TYPE, VIDEO_FORMAT, division=division, **sidecar_kw))
    return out


def audio_object(dest: Path, ami_id: str, *, division: str = 'myd', em: bool = True, **sidecar_kw) -> list[Path]:
    """PreservationMasters/ (96k FLAC) and optionally EditMasters/ (48k FLAC) with sidecars."""
    out = [fx.audio(dest / 'PreservationMasters' / f'{division}_{ami_id}_v01_pm.flac', seconds=1, codec='flac')]
    if em:
        out.append(fx.audio(dest / 'EditMasters' / f'{division}_{ami_id}_v01_em.flac', seconds=1, codec='flac', rate=48000))
    fix_mtimes(dest)
    for media in list(out):
        out.append(write_sidecar(media, AUDIO_TYPE, AUDIO_FORMAT, division=division, **sidecar_kw))
    return out


# ---------------------------------------------------------------- BagIt

def make_bag(bag: Path, *, tags: bool = True) -> Path:
    """Turn the files already under `bag/data/` into a valid, byte-stable BagIt bag."""
    bag = Path(bag)
    data = bag / 'data'
    payload = sorted(p for p in data.rglob('*') if p.is_file())
    write_text(bag / 'bagit.txt', 'BagIt-Version: 0.97\nTag-File-Character-Encoding: UTF-8\n')
    oxum = f'{sum(p.stat().st_size for p in payload)}.{len(payload)}'
    write_text(bag / 'bag-info.txt', f'Bag-Software-Agent: {BAG_AGENT}\nBagging-Date: {BAGGING_DATE}\nPayload-Oxum: {oxum}\n')
    write_text(bag / 'manifest-md5.txt', ''.join(f'{md5(p)}  {p.relative_to(bag).as_posix()}\n' for p in payload))
    if tags:
        write_text(bag / 'tagmanifest-md5.txt', ''.join(
            f'{md5(bag / name)}  {name}\n' for name in ('bag-info.txt', 'bagit.txt', 'manifest-md5.txt')))
    fix_mtimes(bag)
    return bag


def video_bag(parent: Path, ami_id: str, **kw) -> Path:
    bag = Path(parent) / ami_id
    video_object(bag / 'data', ami_id, **kw)
    return make_bag(bag)


def audio_bag(parent: Path, ami_id: str, **kw) -> Path:
    bag = Path(parent) / ami_id
    audio_object(bag / 'data', ami_id, **kw)
    return make_bag(bag)


# ---------------------------------------------------------------- misc

def copy_policies(dest: Path, names: list[str]) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copyfile(POLICIES / name, dest / name)
    return dest


def copy_schemas(dest_metadata_root: Path) -> Path:
    """Vendored subset of NYPL ami-metadata (versions/2.0/schema) for json_validator."""
    shutil.copytree(DATA / 'ami-metadata', dest_metadata_root)
    return dest_metadata_root


def _fake_browser() -> str:
    """An executable for $BROWSER that fetches the URL in the background and returns at once.

    plotly's default renderer serves the figure from a one-shot local HTTP server and waits for
    a single request; this stands in for the browser so the script finishes without opening a
    window (127.0.0.1 only).
    """
    path = fx.CACHE / 'fake_browser.sh'
    if not path.exists():
        fx.CACHE.mkdir(exist_ok=True)
        tmp = path.with_name(f'fake_browser.{os.getpid()}.tmp')
        tmp.write_text('#!/bin/sh\n( /usr/bin/curl -s -o /dev/null "$1" >/dev/null 2>&1 & )\nexit 0\n')
        tmp.chmod(tmp.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        os.replace(tmp, path)
    return str(path)


FAKE_BROWSER = _fake_browser()
# tqdm progress bars include rates and elapsed times, and redraw on a timer. Keep the bar but
# drop the timing, draw only the first and final states, and end the bar with a space so a log
# line printed right after it still has its timestamp normalized.
TQDM_ENV = {'TQDM_BAR_FORMAT': '{l_bar}{bar}| {n_fmt}/{total_fmt} ', 'TQDM_MININTERVAL': '100000',
            'TQDM_MAXINTERVAL': '0'}
