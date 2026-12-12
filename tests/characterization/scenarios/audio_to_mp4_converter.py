"""Scenarios for audio_to_mp4_converter.py (in-place AAC .mp4 or LAME .mp3 next to each source file)."""
from pathlib import Path
import fixtures as fx

M = 'audio_to_mp4_converter'


def _mixed(sb: Path):
    d = sb / 'audio'
    fx.audio(d / 'myd_123456_v01f01_em.wav', seconds=1)
    fx.audio(d / 'sub' / 'myd_123456_v01f02_em.flac', seconds=1, rate=48000, codec='flac')
    fx.audio(d / 'UPPER.WAV', seconds=1, rate=44100, codec='pcm_s16le', channels=1)
    (d / 'notes.txt').write_text('ignored')
    fx.audio(d / 'ignored.aiff', seconds=1, codec='pcm_s16be')


def _collision(sb: Path):
    """Same stem as .wav and .flac: the second ffmpeg run (no -y) finds the .mp4 present and asks
    'Overwrite? [y/N]' on stdin; answering N, ffmpeg declines and the script carries on (the WAV's
    service copy is silently never made)."""
    d = sb / 'audio'
    fx.audio(d / 'myd_222222_v01f01_em.flac', seconds=1, rate=48000, codec='flac')
    fx.audio(d / 'myd_222222_v01f01_em.wav', seconds=1)


SCENARIOS = [
    {'name': 'audio_to_mp4_converter-mp4-default', 'module': M, 'setup': _mixed,
     'args': lambda sb: ['-d', str(sb / 'audio')]},
    {'name': 'audio_to_mp4_converter-mp3', 'module': M, 'setup': _mixed,
     'args': lambda sb: ['-d', str(sb / 'audio'), '-f', 'mp3']},
    {'name': 'audio_to_mp4_converter-same-stem-collision', 'module': M, 'setup': _collision,
     'args': lambda sb: ['-d', str(sb / 'audio')], 'stdin': 'n\n'},
]
