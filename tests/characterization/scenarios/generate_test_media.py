"""Scenarios for generate_test_media.py (writes a fixed set of test files under <dest>/test_media).

The script's durations and sizes are hard-coded (10 s SD clips, 2K/4K DPX via RAWcooked), so each
scenario takes ~30 s and writes ~1 GB inside the sandbox.

Both scenarios are DISABLED (DISABLED_SCENARIOS), because they are not reproducible:
  * 13 multi-second encodes print ~40 periodic ffmpeg progress lines; the harness keeps each as a
    <PROGRESS> line, so their count varies with machine load (harness fix: collapse consecutive
    <PROGRESS> lines).
  * During recording, `rawcooked --no-check-padding <4K gbrp16le DPX dir>` once hung indefinitely
    (0% CPU, blocked in ThreadPool::shutdown → thread join); the run had to be killed.
The command list itself is fully deterministic (fixed recipes), so once the harness collapses
progress lines these can be moved into SCENARIOS (allow timeout ~900 s, ~2 GB temp space).
"""
from pathlib import Path
import fixtures_video_extra as fxe


def _setup(sb: Path):
    fxe.install_rawcooked_progress_filter()
    (sb / 'dest').mkdir()


SCENARIOS = []

DISABLED_SCENARIOS = [
    {'name': 'generate_test_media-ntsc', 'module': 'generate_test_media', 'setup': _setup,
     'args': lambda sb: ['-d', str(sb / 'dest')], 'env': fxe.RAWCOOKED_ENV, 'timeout': 900},
    {'name': 'generate_test_media-pal', 'module': 'generate_test_media', 'setup': _setup,
     'args': lambda sb: ['-d', str(sb / 'dest'), '-r', 'pal'], 'env': fxe.RAWCOOKED_ENV, 'timeout': 900},
]
