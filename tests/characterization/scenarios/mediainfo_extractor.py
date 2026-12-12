"""Scenarios for mediainfo_extractor.py (pymediainfo/ffprobe technical metadata -> CSV).

Paths are passed relative to the sandbox (the script's cwd) so the driveID column
(path.parts[2]) is meaningful and machine-independent. The FileMaker/JDBC output path
(no -o) needs a database server and is not run.
"""
from pathlib import Path
import fixtures as fx
import fixtures_disc_extra as fd

BAG_FILES = ('bag-info.txt', 'bagit.txt', 'manifest-md5.txt', 'tagmanifest-md5.txt')


def _sidecar(path: Path, coll='MSS12345', otype='video cassette analog', fmt='VHS'):
    fx.write_json(path, {'bibliographic': {'cmsCollectionID': coll, 'primaryID': '123456'},
                         'source': {'object': {'type': otype, 'format': fmt}}})


def _loose(sb: Path):
    d = sb / 'drive' / 'MDR000123'
    fx.video(d / 'PreservationMasters' / 'myd_123456_v01_pm.mkv', standard=fx.NTSC, seconds=1)
    fx.video(d / 'ServiceCopies' / 'myd_123456_v01_sc.mp4', standard=fx.NTSC_480, seconds=1,
             container='mp4', vcodec='libx264')
    fx.video(d / 'Mezzanines' / 'myf_234567_v01_mz.mov', standard=fx.HD, seconds=1, container='mov',
             vcodec='prores')
    fx.audio(d / 'PreservationMasters' / 'mya_345678_a01_pm.flac', seconds=1, codec='flac')
    fx.audio(d / 'EditMasters' / 'mya_345678_a01_em.wav', seconds=1, rate=48000)
    fd.dvd_iso(d / 'PreservationMasters' / 'myd_456789_v01_pm.iso', titlesets=((1.0,),))
    (d / 'PreservationMasters' / 'myd_567890_v01_pm.iso').write_bytes(b'garbage, not an image\n' * 50)
    (d / 'PreservationMasters' / 'mym_678901_a01_pm.aea').write_bytes(b'\0' * 3000)
    (d / 'PreservationMasters' / '._myd_123456_v01_pm.mkv').write_bytes(b'\0' * 10)
    _sidecar(d / 'PreservationMasters' / 'myd_123456_v01_pm.json')


def _bags(sb: Path):
    for bag, files in (('MDR000201', ['myd_111111_v01_pm.mkv', 'myd_111111_v01_sc.mp4']),
                       ('MDR000202', ['mya_222222_a01_pm.flac'])):
        b = sb / 'vendor' / bag
        for name in BAG_FILES:
            (b / name).parent.mkdir(parents=True, exist_ok=True)
            (b / name).write_text('x')
        for name in files:
            sub = 'ServiceCopies' if '_sc' in name else 'PreservationMasters'
            p = b / 'data' / sub / name
            if name.endswith('.flac'):
                fx.audio(p, seconds=1, codec='flac')
            elif name.endswith('.mp4'):
                fx.video(p, standard=fx.NTSC_480, seconds=1, container='mp4', vcodec='libx264')
            else:
                fx.video(p, standard=fx.NTSC, seconds=1)
        # first file of each bag gets a sidecar; second does not
        _sidecar((b / 'data' / ('ServiceCopies' if '_sc' in files[0] else 'PreservationMasters') / files[0]).with_suffix('.json'),
                 otype='audio cassette analog' if 'a01' in files[0] else 'video cassette analog')
    (sb / 'vendor' / 'MDR000201' / 'data' / 'PreservationMasters' / 'bad.json').write_text('{')
    # not a bag (missing tag manifest): ignored when bags exist
    fx.audio(sb / 'vendor' / 'notabag' / 'data' / 'mya_333333_a01_pm.flac', seconds=1, codec='flac')


def _loose_vendor_nobags(sb: Path):
    d = sb / 'vendor'
    fx.audio(d / 'mya_444444_a01_pm.wav', seconds=1, rate=48000)
    _sidecar(d / 'mya_444444_a01_pm.json', otype='audio cassette analog', fmt='Compact cassette')
    (d / 'mya_444444_a01_pm_broken.json').write_text('{')
    fx.audio(d / 'mya_444444_a01_pm_broken.wav', seconds=1, rate=48000)


SCENARIOS = [
    {'name': 'mediainfo_extractor-loose-csv', 'module': 'mediainfo_extractor', 'setup': _loose,
     'args': lambda sb: ['-i', 'drive', '-o', 'out.csv']},
    {'name': 'mediainfo_extractor-vendor-bags-csv', 'module': 'mediainfo_extractor', 'setup': _bags,
     'args': lambda sb: ['-i', 'vendor', '-v', '-o', 'vendor.csv']},
    {'name': 'mediainfo_extractor-vendor-no-bags-csv', 'module': 'mediainfo_extractor',
     'setup': _loose_vendor_nobags, 'args': lambda sb: ['-i', 'vendor', '-v', '-o', 'vendor.csv']},
    {'name': 'mediainfo_extractor-dry-run', 'module': 'mediainfo_extractor', 'setup': _loose,
     'args': lambda sb: ['-i', 'drive', '-o', 'out.csv', '--dry-run']},
    {'name': 'mediainfo_extractor-no-media', 'module': 'mediainfo_extractor',
     'setup': lambda sb: (sb / 'empty').mkdir(), 'args': lambda sb: ['-i', 'empty', '-o', 'out.csv']},
    {'name': 'mediainfo_extractor-invalid-dir', 'module': 'mediainfo_extractor', 'setup': lambda sb: None,
     'args': lambda sb: ['-i', 'nope', '-o', 'out.csv']},
    # -f/--file is accepted but unused: with no -d the script crashes on Path(None)
    {'name': 'mediainfo_extractor-file-path-input', 'module': 'mediainfo_extractor', 'setup': _loose,
     'args': lambda sb: ['-i', 'drive/MDR000123/PreservationMasters/myd_123456_v01_pm.mkv', '-o', 'out.csv']},
]
