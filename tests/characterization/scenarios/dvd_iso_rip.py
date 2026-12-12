"""Scenario for dvd_iso_rip.py (interactive DVD -> ISO with ddrescue; no argparse).

Only the offline-safe path is run: the tray is opened (drutil is record-only), then an invalid
destination directory is entered and the script returns. Any valid directory leads to
`drutil tray close`, a 15 s sleep, a real `pkill -x "DVD Player"` (not shimmed), diskutil
detection and an input() loop, so it is not exercised.
"""
SCENARIOS = [
    {'name': 'dvd_iso_rip-invalid-destination', 'module': 'dvd_iso_rip', 'setup': lambda sb: None,
     'args': lambda sb: [], 'stdin': 'no_such_directory\n', 'timeout': 60},
]
