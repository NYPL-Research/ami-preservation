"""Scenarios for film_processing.py (RAWcooked DPX → MKV, audio FLAC/EM/SC, MZ → SC, MediaInfo CSV)."""
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe

FILM = (640, 480, '24', '1/1', 'progressive')


def _dpx(sb: Path):
    fxe.install_rawcooked_progress_filter()
    film = sb / 'root' / 'mym_111111_v01f01'
    fxe.dpx_sequence(film / 'PreservationMasters', 'mym_111111_v01f01_pm', frames=3)
    fx.video(film / 'Mezzanines' / 'mym_111111_v01f01_mz.mov', standard=FILM, seconds=1, container='mov', vcodec='prores')
    (film / 'PreservationMasters' / '.DS_Store').write_text('junk')
    (film / 'PreservationMasters' / 'scanner_log.txt').write_text('leftover')


def _mixed(sb: Path):
    root = sb / 'root'
    # WAV → FLAC (flac), EditMasters copy, audio SC.
    fx.audio(root / 'mym_222222_s01' / 'PreservationMasters' / 'mym_222222_s01_pm.wav', seconds=1)
    # Direct-scanned FLAC.
    fx.audio(root / 'mym_333333_s01' / 'PreservationMasters' / 'mym_333333_s01_pm.flac', seconds=1, codec='flac')
    # Direct-scanned MKV + Mezzanine → SC.
    film = root / 'mym_444444_v01f01'
    fx.video(film / 'PreservationMasters' / 'mym_444444_v01f01_pm.mkv', standard=FILM, seconds=1)
    fx.video(film / 'Mezzanines' / 'mym_444444_v01f01_mz.mov', standard=FILM, seconds=1, container='mov', vcodec='prores')
    # Direct-scanned MKV without a Mezzanine.
    fx.video(root / 'mym_555555_v01f01' / 'PreservationMasters' / 'mym_555555_v01f01_pm.mkv', standard=FILM, seconds=1)
    # Missing PreservationMasters; empty PreservationMasters; stray file at root.
    (root / 'mym_666666_v01f01' / 'Mezzanines').mkdir(parents=True)
    (root / 'mym_777777_v01f01' / 'PreservationMasters').mkdir(parents=True)
    (root / 'mym_777777_v01f01' / 'PreservationMasters' / '._hidden').write_text('junk')
    (root / 'stray.txt').write_text('ignored')


SCENARIOS = [
    # DPX sequence → rawcooked MKV, DPX moved to TO_DELETE, leftovers deleted, MZ → SC; CSV report.
    {'name': 'film_processing-dpx-csv', 'extra_patterns': [(r',\d{2}:\d{2}:\d{2},', ',<CREATED-TIME>,')], 'module': 'film_processing', 'setup': _dpx,
     'args': lambda sb: ['-d', str(sb / 'root'), '-o', str(sb / 'report.csv')], 'env': fxe.RAWCOOKED_ENV},
    # WAV, FLAC, MKV (with/without MZ), missing/empty PM folders; CSV report.
    {'name': 'film_processing-mixed-csv', 'extra_patterns': [(r',\d{2}:\d{2}:\d{2},', ',<CREATED-TIME>,')], 'module': 'film_processing', 'setup': _mixed,
     'args': lambda sb: ['-d', str(sb / 'root'), '-o', str(sb / 'report.csv')]},
    # Same tree without -o: processing only.
    {'name': 'film_processing-mixed-no-csv', 'module': 'film_processing', 'setup': _mixed,
     'args': lambda sb: ['-d', str(sb / 'root')]},
    {'name': 'film_processing-missing-dir', 'module': 'film_processing', 'setup': lambda sb: None,
     'args': lambda sb: ['-d', str(sb / 'nope')]},
]
