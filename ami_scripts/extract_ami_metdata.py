#!/usr/bin/env python3
"""Old, misspelled name of extract_ami_metadata.py, kept so existing commands keep working.

Use extract_ami_metadata.py (or the extract_ami_metadata command) instead.
"""
if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.extract_ami_metadata import main

if __name__ == "__main__":
    main()
