"""Scenarios for hflip_film_packages.py (hflip MZ/SC in film bags, annotate JSON, unbag + rebag).

The full-bag scenario is DISABLED (kept below in DISABLED_SCENARIOS) because its snapshot is not
reproducible with the current harness:
  * bagit.py logs "Moving Mezzanines to <bag>/tmpXXXXXXXX/Mezzanines" with a random
    tempfile.mkdtemp name; the harness does not normalize Python temp names.
  * see also the Bagging-Date caveat below.
Once the harness normalizes temp names (e.g. r'\btmp[a-z0-9_]{8}\b'), move it into SCENARIOS.

Caveat: rebagging runs the real bagit.py, which writes today's Bagging-Date into bag-info.txt;
that file's md5 appears in tagmanifest-md5.txt, so that one line changes from day to day.
Mezzanine/Service Copy JSON sidecars are omitted for the same reason (their dateCreated comes
from the freshly re-encoded file's mtime and would change manifest-md5.txt daily); the PM
sidecar is included with a pinned PM mtime.
"""
import shutil
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe

ID = 'mym_123456_v01f01'
FILM = (640, 480, '24', '1/1', 'progressive')


def _setup(sb: Path):
    bag = sb / 'bags' / '123456'
    data = bag / 'data'
    pm = fx.video(data / 'PreservationMasters' / f'{ID}_pm.mkv', standard=FILM, seconds=1)
    fxe.fix_mtime(pm)
    fx.write_json(data / 'PreservationMasters' / f'{ID}_pm.json',
                  {'technical': {'dateCreated': '1999-01-01', 'fileSize': {'measure': 1, 'unit': 'Byte'}},
                   'source': {'notes': {'physicalConditionDigitizationNotes': 'Light scratches'}}})
    fx.video(data / 'Mezzanines' / f'{ID}_mz.mov', standard=FILM, seconds=1, container='mov', vcodec='prores')
    fx.video(data / 'ServiceCopies' / f'{ID}_sc.mp4', standard=FILM, seconds=1, container='mp4', vcodec='libx264')
    fxe.make_bag(bag)
    (sb / 'bags' / 'not_a_bag').mkdir()
    (sb / 'bags' / 'loose.txt').write_text('ignored')


def _bag_without_data(sb: Path):
    """Bag tag files present but no data/ directory: no ffmpeg, no JSON edits, unbag aborts early."""
    bag = sb / 'bags' / '234567'
    bag.mkdir(parents=True)
    for name in ('bag-info.txt', 'bagit.txt', 'manifest-md5.txt', 'tagmanifest-md5.txt'):
        (bag / name).write_text(f'{name}\n')
    (sb / 'bags' / 'not_a_bag').mkdir()


SCENARIOS = [
    {'name': 'hflip_film_packages-bag-without-data', 'module': 'hflip_film_packages', 'setup': _bag_without_data,
     'args': lambda sb: ['-i', str(sb / 'bags')]},
]

DISABLED_SCENARIOS = [
    {'name': 'hflip_film_packages-bag', 'module': 'hflip_film_packages', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'bags')]},
]

# Re-enabled after the harness normalization upgrade (progress lines, fps=, temp names, dates).
SCENARIOS = SCENARIOS + DISABLED_SCENARIOS
DISABLED_SCENARIOS = []

# ffmpeg fails on the Service Copy (after the Mezzanine flip succeeded): the bag must be left
# exactly as it was, with no temp files, no JSON edits and no rebagging.
_REAL_FFMPEG = shutil.which('ffmpeg')
SCENARIOS.append(
    {'name': 'hflip_film_packages-ffmpeg-fails-bag-untouched', 'module': 'hflip_film_packages', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'bags')],
     'fake_tools': {'ffmpeg': f'case "${{@: -1}}" in *.temp.mp4) echo "simulated failure" >&2; exit 1;; esac\nexec "{_REAL_FFMPEG}" "$@"'}})

