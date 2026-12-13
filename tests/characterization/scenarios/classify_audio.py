"""Scenarios for classify_audio.py (ffprobe streams, ffmpeg f32le decode + numpy, ltcdump LTC probe).

FileMaker (JDBC) is never contacted: every scenario blanks FM_SERVER / FM_DEV_SERVER so
connect_to_database() returns None ("offline mode"); --update then only counts 'Skipped'.
ltcdump runs for real but is not in the harness shim list, so its calls are not recorded.
Positive LTC detection: classify_audio-ltc-right (real LTC from ltcgen). Not covered: real DB updates.
"""
from pathlib import Path
import fixtures as fx
import fixtures_audio_extra as fxa

M = 'classify_audio'
OFFLINE = {'FM_SERVER': '', 'FM_DEV_SERVER': '', 'AMI_DATABASE': '', 'AMI_DATABASE_USERNAME': '',
           'AMI_DATABASE_PASSWORD': ''}
SMALL = ['-d', '2', '--analysis-seconds', '2', '--pair-seconds', '2', '--window-step-seconds', '1',
         '--max-windows', '2']


def _audio_batch(sb: Path):
    d = sb / 'batch'
    fxa.noisy_tone(d / 'myd_111111_v01f01_pm.wav', seconds=2)                          # dual mono
    fxa.noisy_tone(d / 'myd_222222_v01f01_pm.flac', seconds=2, codec='flac', rate=48000,
                   stereo_mode='stereo')                                                # true stereo
    fx.audio(d / 'sub' / 'myd_333333_v01f01_pm.wav', seconds=2, channels=1, rate=48000)  # mono
    fx.audio(d / 'sub' / 'myd_444444_v01f01_pm.wav', seconds=2, active='left')          # Ch2 silent
    fx.audio(d / '._myd_444444_v01f01_pm.wav', seconds=1)                               # hidden: skipped
    (d / 'notes.txt').write_text('ignored')


def _video_batch(sb: Path):
    d = sb / 'batch'
    fx.video(d / 'myh_555555_v01_pm.mkv', seconds=2, active_audio='both')
    fx.video(d / 'myh_666666_v01_pm.mkv', seconds=2, active_audio='right', audio_streams=2)
    fx.video(d / 'myh_777777_v01_sc.mp4', seconds=2, container='mp4', vcodec='libx264')


SCENARIOS = [
    {'name': 'classify_audio-audio-dir', 'module': M, 'setup': _audio_batch,
     'args': lambda sb: ['-i', str(sb / 'batch'), *SMALL], 'env': OFFLINE},
    {'name': 'classify_audio-video-no-ltc-update-offline', 'module': M, 'setup': _video_batch,
     'args': lambda sb: ['-i', str(sb / 'batch'), *SMALL, '--no-ltc', '--update'], 'env': OFFLINE},
    {'name': 'classify_audio-single-file-debug', 'module': M,
     'setup': lambda sb: fxa.noisy_tone(sb / 'myd_888888_v01f01_pm.wav', seconds=2, silence_head=1.5,
                                        stereo_mode='stereo'),
     'args': lambda sb: ['-i', str(sb / 'myd_888888_v01f01_pm.wav'), *SMALL, '--debug'], 'env': OFFLINE},
    {'name': 'classify_audio-show-stats', 'module': M,
     'setup': lambda sb: fx.audio(sb / 'myd_999999_v01f01_pm.wav', seconds=1, rate=48000),
     'args': lambda sb: ['-i', str(sb / 'myd_999999_v01f01_pm.wav'), *SMALL, '--show-stats', '--no-ltc'],
     'env': OFFLINE},
    {'name': 'classify_audio-empty-dir', 'module': M, 'setup': lambda sb: (sb / 'empty').mkdir(),
     'args': lambda sb: ['-i', str(sb / 'empty')], 'env': OFFLINE},
]

# Real LTC (ltcgen) on Ch2, program tone on Ch1: Ch2 must be classified as Timecode.
SCENARIOS.append({'name': 'classify_audio-ltc-right', 'module': M,
                  'setup': lambda sb: fxa.ltc_stereo(sb / 'myd_121212_v01f01_pm.wav'),
                  'args': lambda sb: ['-i', str(sb / 'myd_121212_v01f01_pm.wav'), *SMALL], 'env': OFFLINE})
