"""Scenarios for ocr_subs.py (mkvmerge -J -> mkvextract VobSub -> vobsub-to-srt OCR -> .srt).

The subtitle MKVs carry real DVD subpicture streams (spumux + ffmpeg dvdsub). vobsub-to-srt
(Apple Vision OCR) is not shimmed, so it runs but is not in the command list; its output
shows up as the .srt contents. mkvextract writes into a TemporaryDirectory whose path is in
its argv, so TMPDIR is pointed into the sandbox and temp names are made deterministic
(fixtures_disc_extra.SandboxEnv).
"""
from pathlib import Path
import fixtures_disc_extra as fd

ENV_DIR = fd.SandboxEnv(tmpdir=True, deterministic_tmp=True)
ENV_FILE = fd.SandboxEnv(tmpdir=True, deterministic_tmp=True)
ENV_EMPTY = fd.SandboxEnv(tmpdir=True, deterministic_tmp=True)


def _dir(sb: Path):
    ENV_DIR.prepare(sb)
    d = sb / 'mkvs'
    fd.vobsub_mkv(d / 'myd_111111_v01f01r01_pm.mkv')
    fd.vobsub_mkv(d / 'myd_222222_v01_pm.mkv', sub_langs=('eng', 'fre'))
    fd.vobsub_mkv(d / 'myd_333333_v01_pm.mkv', sub_langs=())
    # an existing SRT forces the _1 counter name
    (d / 'myd_111111_v01f01r01_eng.srt').write_text('1\n00:00:00,000 --> 00:00:01,000\nold\n')
    (d / '._myd_111111_v01f01r01_pm.mkv').write_bytes(b'\0' * 64)
    (d / 'notes.txt').write_text('ignored')


def _file(sb: Path):
    ENV_FILE.prepare(sb)
    fd.vobsub_mkv(sb / 'myd_444444_v01_pm.mkv', sub_langs=('spa',))


def _empty(sb: Path):
    ENV_EMPTY.prepare(sb)
    (sb / 'empty').mkdir()
    (sb / 'empty' / 'clip.mp4').write_bytes(b'\0')


SCENARIOS = [
    {'name': 'ocr_subs-directory', 'module': 'ocr_subs', 'setup': _dir, 'env': ENV_DIR,
     'args': lambda sb: ['-i', str(sb / 'mkvs')]},
    {'name': 'ocr_subs-single-file', 'module': 'ocr_subs', 'setup': _file, 'env': ENV_FILE,
     'args': lambda sb: ['-i', str(sb / 'myd_444444_v01_pm.mkv')]},
    {'name': 'ocr_subs-no-mkvs', 'module': 'ocr_subs', 'setup': _empty, 'env': ENV_EMPTY,
     'args': lambda sb: ['-i', str(sb / 'empty')]},
    {'name': 'ocr_subs-not-mkv', 'module': 'ocr_subs', 'setup': _empty, 'env': ENV_EMPTY,
     'args': lambda sb: ['-i', str(sb / 'empty' / 'clip.mp4')]},
]
