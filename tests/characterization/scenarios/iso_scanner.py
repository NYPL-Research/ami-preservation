"""Scenarios for iso_scanner.py (ISO QC: size vs 7z header, PVD/UDF metadata, DVD-Video checks, CSV).

7z is not shimmed by the harness, so it runs but is not in the command list.
"""
from pathlib import Path
import fixtures_disc_extra as fd


def _isos(sb: Path):
    d = sb / 'isos'
    good = fd.dvd_iso(d / 'myd_111111_v01_pm.iso', titlesets=((1.0,), (1.0,)), label='MY_DVD_TITLE')
    fd.dvd_iso(d / 'sub' / 'myd_121212_v01_pm.iso', titlesets=((1.0,),), split_vobs=True, label='SPLIT')
    fd.data_iso(d / 'myd_222222_v01_pm.iso')
    fd.udf_iso(d / 'myd_333333_v01_pm.iso')
    fd.udf_iso(d / 'myd_444444_v01_pm.iso', hybrid=True)
    fd.damaged_copy(good, d / 'myd_555555_v01_pm.iso', truncate=64 * 2048)
    fd.damaged_copy(good, d / 'myd_666666_v01_pm.iso', append=b'\0' * 4096)
    fd.damaged_copy(good, d / 'myd_676767_v01_pm.iso', append=b'\xff' * 100)
    (d / 'myd_777777_v01_pm.iso').write_bytes(b'not an iso image\n' * 100)


def _single(sb: Path):
    fd.dvd_iso(sb / 'myd_111111_v01_pm.iso', titlesets=((1.0,), (1.0,)), label='MY_DVD_TITLE')


SCENARIOS = [
    {'name': 'iso_scanner-mixed-csv', 'module': 'iso_scanner', 'setup': _isos,
     'args': lambda sb: ['-i', str(sb / 'isos'), '--csv', str(sb / 'report.csv')]},
    {'name': 'iso_scanner-single-file', 'module': 'iso_scanner', 'setup': _single,
     'args': lambda sb: ['-i', str(sb / 'myd_111111_v01_pm.iso')]},
    {'name': 'iso_scanner-empty-dir', 'module': 'iso_scanner', 'setup': lambda sb: (sb / 'empty').mkdir(),
     'args': lambda sb: ['-i', str(sb / 'empty')]},
    {'name': 'iso_scanner-missing-input', 'module': 'iso_scanner', 'setup': lambda sb: None,
     'args': lambda sb: ['-i', str(sb / 'nope')]},
]
