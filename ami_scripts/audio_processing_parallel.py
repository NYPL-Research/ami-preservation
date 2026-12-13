#!/usr/bin/env python3
"""Former parallel copy of audio_processing.py, kept so existing commands keep working.

Parallel Service Copy encoding is now part of audio_processing.py (--sc-workers). This runs
audio_processing with 2 Service Copy workers unless --sc-workers is given.
"""
import sys

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.audio_processing import main as _audio_processing_main


def main() -> None:
    if not any(a == '--sc-workers' or a.startswith('--sc-workers=') for a in sys.argv[1:]):
        sys.argv[1:1] = ['--sc-workers', '2']
    _audio_processing_main()


if __name__ == '__main__':
    main()
