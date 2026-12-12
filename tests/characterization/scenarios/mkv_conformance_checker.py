"""Scenarios for mkv_conformance_checker.py (MediaConch pass/fail report over directories)."""
from pathlib import Path
import fixtures as fx


def _setup(sb: Path):
    a, b = sb / 'a', sb / 'b'
    fx.video(a / 'myh_123456_v01_pm.mkv', standard=fx.NTSC, seconds=1)
    good = fx.video(b / 'sub' / 'myh_234567_v01_pm.mkv', standard=fx.PAL, seconds=1)
    # Truncated copies → MediaConch implementation failures (largest-first ordering in the report).
    data = good.read_bytes()
    (b / 'myh_345678_v01_pm.mkv').write_bytes(data[: len(data) // 2])
    (b / 'noid_file.mkv').write_bytes(data[: len(data) // 4])
    (b / '._myh_999999_v01_pm.mkv').write_bytes(b'appledouble')  # hidden → skipped
    (b / 'notes.txt').write_text('ignored')


SCENARIOS = [
    {'name': 'mkv_conformance_checker-pass-and-fail', 'module': 'mkv_conformance_checker', 'setup': _setup,
     'args': lambda sb: ['-i', str(sb / 'a'), str(sb / 'b')]},
    {'name': 'mkv_conformance_checker-empty', 'module': 'mkv_conformance_checker',
     'setup': lambda sb: (sb / 'a').mkdir(), 'args': lambda sb: ['-i', str(sb / 'a')]},
]
