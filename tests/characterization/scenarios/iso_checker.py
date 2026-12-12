"""Scenarios for iso_checker.py (isolyzer size/filesystem check of every .iso under a directory)."""
from pathlib import Path
import fixtures_disc_extra as fd


def _isos(sb: Path):
    d = sb / 'isos'
    good = fd.dvd_iso(d / 'myd_111111_v01_pm.iso', titlesets=((1.0,),))
    fd.data_iso(d / 'myd_222222_v01_pm.iso')
    fd.udf_iso(d / 'nested' / 'myd_333333_v01_pm.iso')
    fd.udf_iso(d / 'myd_444444_v01_pm.ISO', hybrid=True)
    fd.damaged_copy(good, d / 'myd_555555_v01_pm.iso', truncate=64 * 2048)
    fd.damaged_copy(good, d / 'myd_666666_v01_pm.iso', append=b'\0' * 4096)
    (d / 'myd_777777_v01_pm.iso').write_bytes(b'not an iso image\n' * 100)
    (d / 'notes.txt').write_text('ignored')


SCENARIOS = [
    {'name': 'iso_checker-mixed', 'module': 'iso_checker', 'setup': _isos,
     'args': lambda sb: ['-i', str(sb / 'isos')]},
    {'name': 'iso_checker-no-isos', 'module': 'iso_checker', 'setup': lambda sb: (sb / 'empty').mkdir(),
     'args': lambda sb: ['-i', str(sb / 'empty')]},
]
