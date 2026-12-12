"""Scenarios for video_to_dvd_iso.py (ffprobe -> ffmpeg -target *-dvd -> dvdauthor -> mkisofs).

dvdauthor and mkisofs are not shimmed by the harness, so they run but are not in the command
list; their effect shows as the .iso (size) and the console output.
"""
from pathlib import Path
import fixtures as fx

PAL_486 = (720, 486, '30000/1001', '10/11', 'bt')


def _video(standard, name='myd_123456_v01_sc.mkv'):
    def setup(sb: Path):
        fx.video(sb / 'in' / name, standard=standard, seconds=1)
    return setup


SCENARIOS = [
    {'name': 'video_to_dvd_iso-ntsc-480', 'module': 'video_to_dvd_iso', 'setup': _video(fx.NTSC_480),
     'args': lambda sb: ['-i', str(sb / 'in' / 'myd_123456_v01_sc.mkv')]},
    {'name': 'video_to_dvd_iso-pal-title', 'module': 'video_to_dvd_iso', 'setup': _video(fx.PAL),
     'args': lambda sb: ['-i', str(sb / 'in' / 'myd_123456_v01_sc.mkv'), '-t', 'PAL_TITLE']},
    # 486 lines: format decided from the frame rate instead of the height
    {'name': 'video_to_dvd_iso-ntsc-486-by-rate', 'module': 'video_to_dvd_iso', 'setup': _video(fx.NTSC),
     'args': lambda sb: ['-i', str(sb / 'in' / 'myd_123456_v01_sc.mkv')]},
    {'name': 'video_to_dvd_iso-missing-input', 'module': 'video_to_dvd_iso', 'setup': lambda sb: None,
     'args': lambda sb: ['-i', str(sb / 'in' / 'nope.mkv')]},
]

# Relative input path (the harness runs scripts from the sandbox folder).
SCENARIOS.append({'name': 'video_to_dvd_iso-relative-input', 'module': 'video_to_dvd_iso', 'setup': _video(fx.NTSC_480),
                  'args': lambda sb: ['-i', 'in/myd_123456_v01_sc.mkv']})
