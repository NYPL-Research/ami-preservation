"""Scenarios for remake_servicecopy_bags.py (re-make SC MP4s inside BagIt bags, fix sidecars/manifests).

Bags are hand-built with fixed metadata (fixtures_video_extra.make_bag). When a script-remade
MP4 has a JSON sidecar, the sidecar's dateCreated comes from the new MP4's mtime (today), and its
md5 lands in manifest-md5.txt, which would change daily. So sidecar updating is characterized
separately, on an SC whose mtime is pinned and which the script does not re-encode.

-p auto runs `ffmpeg ... pipe:1 | ltcdump -`. It used to hang because ffmpeg's stderr was a pipe
that was never read; it is now discarded. remake_servicecopy_bags-pm-pan-auto (with a timeout)
guards against that coming back.
"""
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe

ID = 'myh_123456_v01'


def _bag(sb: Path, *, pm_standard=fx.NTSC, pm_active='both', pm=True, sidecar=False, name='bag1'):
    bag = sb / 'bags' / name
    data = bag / 'data'
    if pm:
        fx.video(data / 'PreservationMasters' / f'{ID}_pm.mkv', standard=pm_standard, seconds=1, active_audio=pm_active)
    (data / 'PreservationMasters').mkdir(parents=True, exist_ok=True)
    sc = fx.video(data / 'ServiceCopies' / f'{ID}_sc.mp4', standard=fx.NTSC_480, seconds=1, container='mp4',
                  vcodec='libx264')
    if sidecar:
        fxe.fix_mtime(sc)
        fx.write_json(data / 'ServiceCopies' / f'{ID}_sc.json',
                      {'asset': {'referenceFilename': f'{ID}_sc.mp4'},
                       'technical': {'dateCreated': '1999-01-01', 'fileSize': {'measure': 1, 'unit': 'Byte'}}})
    fxe.make_bag(bag)
    return bag


def _pm_ntsc(sb):
    _bag(sb)
    (sb / 'bags' / 'not_a_bag').mkdir()


def _pm_pal_left(sb):
    _bag(sb, pm_standard=fx.PAL, pm_active='left')


def _pm_right(sb):
    _bag(sb, pm_active='right')


def _pm_hd(sb):
    _bag(sb, pm_standard=fx.HD)


def _sc_only(sb):
    _bag(sb, pm=False)


def _sidecar(sb):
    _bag(sb, pm=False, sidecar=True)


def _args(*extra):
    return lambda sb: ['-i', str(sb / 'bags'), *extra]


SCENARIOS = [
    # Default: --source pm, no panning; NTSC 486 crop/setdar recipe; manifests + Oxum + tagmanifest updated.
    {'name': 'remake_servicecopy_bags-pm-ntsc', 'module': 'remake_servicecopy_bags', 'setup': _pm_ntsc,
     'args': _args()},
    # PAL recipe; -p left → volumedetect analysis, left-only stream panned to centre; verbose.
    {'name': 'remake_servicecopy_bags-pm-pal-pan-left', 'module': 'remake_servicecopy_bags', 'setup': _pm_pal_left,
     'args': _args('-p', 'left', '-v')},
    # -p right on right-only audio → "Right-only audio. Panning to center."
    {'name': 'remake_servicecopy_bags-pm-pan-right', 'module': 'remake_servicecopy_bags', 'setup': _pm_right,
     'args': _args('-p', 'right')},
    # Unknown resolution warning branch (HD PM).
    {'name': 'remake_servicecopy_bags-pm-hd-unknown-res', 'module': 'remake_servicecopy_bags', 'setup': _pm_hd,
     'args': _args()},
    # --source sc: re-transcode existing SC with setdar=16/9.
    {'name': 'remake_servicecopy_bags-sc', 'module': 'remake_servicecopy_bags', 'setup': _sc_only,
     'args': _args('--source', 'sc')},
    # --source sc with -p center (balanced audio → pan c0=c0|c1=c1 via filter_complex).
    {'name': 'remake_servicecopy_bags-sc-pan-center', 'module': 'remake_servicecopy_bags', 'setup': _sc_only,
     'args': _args('--source', 'sc', '-p', 'center')},
    # PM missing → SC skipped; JSON sidecar still updated (pinned mtime), manifests rewritten.
    {'name': 'remake_servicecopy_bags-sidecar-only', 'module': 'remake_servicecopy_bags', 'setup': _sidecar,
     'args': _args()},
    {'name': 'remake_servicecopy_bags-missing-dir', 'module': 'remake_servicecopy_bags', 'setup': lambda sb: None,
     'args': _args()},
]

# -p auto: LTC probe of each channel (ffmpeg | ltcdump), then volume analysis; must finish quickly.
SCENARIOS.append({'name': 'remake_servicecopy_bags-pm-pan-auto', 'module': 'remake_servicecopy_bags',
                  'setup': _pm_right, 'args': _args('-p', 'auto'), 'timeout': 180,
                  'unordered_commands': True})  # ffmpeg | ltcdump start together: log order varies

# -p auto on a PM with real LTC on the right channel.
import fixtures_audio_extra as _fxa


def _pm_ltc(sb):
    bag = sb / 'bags' / 'bag1'
    _fxa.ltc_stereo(bag / 'data' / 'PreservationMasters' / f'{ID}_pm.mkv', video=True)
    fx.video(bag / 'data' / 'ServiceCopies' / f'{ID}_sc.mp4', standard=fx.NTSC_480, seconds=1, container='mp4',
             vcodec='libx264')
    fxe.make_bag(bag)


SCENARIOS.append({'name': 'remake_servicecopy_bags-pm-pan-auto-ltc', 'module': 'remake_servicecopy_bags',
                  'setup': _pm_ltc, 'args': _args('-p', 'auto'), 'timeout': 300,
                  'unordered_commands': True})  # ffmpeg | ltcdump start together: log order varies
