"""Scenarios for qc_scope_visualizer.py (builds an mpv --lavfi-complex scope command).

mpv is a GUI player and is not shimmed by the harness, so each setup installs a recording
stub (fixtures_video_extra.install_gui_stubs); its argv lands in mpv.calls.txt.
"""
from pathlib import Path
import fixtures as fx
import fixtures_video_extra as fxe


def _with(builder):
    def setup(sb: Path):
        fxe.install_gui_stubs()
        builder(sb)
    return setup


SCENARIOS = [
    {'name': 'qc_scope_visualizer-video-1audio', 'module': 'qc_scope_visualizer',
     'setup': _with(lambda sb: fx.video(sb / 'myh_123456_v01_pm.mkv', standard=fx.NTSC, seconds=1)),
     'args': lambda sb: ['-f', str(sb / 'myh_123456_v01_pm.mkv')]},
    {'name': 'qc_scope_visualizer-video-2audio', 'module': 'qc_scope_visualizer',
     'setup': _with(lambda sb: fx.video(sb / 'myh_123456_v01_pm.mkv', standard=fx.NTSC, seconds=1, audio_streams=2)),
     'args': lambda sb: ['-f', str(sb / 'myh_123456_v01_pm.mkv')]},
    {'name': 'qc_scope_visualizer-video-only', 'module': 'qc_scope_visualizer',
     'setup': _with(lambda sb: fx.video(sb / 'myh_123456_v01_pm.mkv', standard=fx.NTSC, seconds=1, audio_streams=0)),
     'args': lambda sb: ['-f', str(sb / 'myh_123456_v01_pm.mkv')]},
    {'name': 'qc_scope_visualizer-audio-only', 'module': 'qc_scope_visualizer',
     'setup': _with(lambda sb: fx.audio(sb / 'myh_123456_s01_pm.wav', seconds=1)),
     'args': lambda sb: ['-f', str(sb / 'myh_123456_s01_pm.wav'), '--showspectrum-stop', '8000']},
    # Video with two audio streams forced to the audio-only chain → amerge branch.
    {'name': 'qc_scope_visualizer-treat-video-as-audio-2audio', 'module': 'qc_scope_visualizer',
     'setup': _with(lambda sb: fx.video(sb / 'myh_123456_v01_pm.mkv', standard=fx.NTSC, seconds=1, audio_streams=2)),
     'args': lambda sb: ['-f', str(sb / 'myh_123456_v01_pm.mkv'), '--treat-video-as-audio']},
    # Not a media file: no streams → error exit 1.
    {'name': 'qc_scope_visualizer-no-streams', 'module': 'qc_scope_visualizer',
     'setup': _with(lambda sb: (sb / 'notes.txt').write_text('not media')),
     'args': lambda sb: ['-f', str(sb / 'notes.txt')]},
]
