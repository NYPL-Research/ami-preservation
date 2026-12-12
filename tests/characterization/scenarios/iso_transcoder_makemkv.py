"""Scenarios for iso_transcoder_makemkv.py (makemkvcon -> VobSub OCR -> H.264 MP4 -> classify/organize).

makemkvcon is record-only in the harness, so it never writes MKVs. TMPDIR points into the
sandbox with deterministic temp names (SandboxEnv) and a watcher (fake_mounts, link=True)
hard-links prepared "MakeMKV output" MKVs into the mkdtemp() directory the script hands to
makemkvcon, in the window before the script globs it. vobsub-to-srt / subtile-ocr (OCR) and
pymediainfo are not shimmed, so they run but are not in the command list.
"""
from pathlib import Path
import fixtures_disc_extra as fd

NAMES = ('default', 'extract', 'srt', 'force', 'nomkv', 'both')
ENVS = {n: fd.SandboxEnv(tmpdir=True, deterministic_tmp=True) for n in NAMES}
ISO_KW = dict(titlesets=((1.0,),))


def _setup(name, isos, makemkv_outputs):
    """isos: ISO names; makemkv_outputs: per ISO, {mkv name: vobsub_mkv kwargs}."""
    def setup(sb: Path):
        ENVS[name].prepare(sb)
        for iso in isos:
            fd.dvd_iso(sb / 'isos' / iso, **ISO_KW)
        sources = []
        for n, outputs in enumerate(makemkv_outputs):
            src = sb / 'makemkv_src' / f'disc{n}'
            for mkv, kw in outputs.items():
                fd.vobsub_mkv(src / mkv, **kw)
            sources.append(src)
        if sources:
            fd.fake_mounts(sb / 'tmp', 'tmp*', sources, link=True)
    return setup


def _args(*extra):
    return lambda sb: ['-i', str(sb / 'isos'), '-o', str(sb / 'out'), *extra]


SCENARIOS = [
    # Two titles: one with an English VobSub track (OCR -> SRT), one without subtitles
    {'name': 'iso_transcoder_makemkv-default', 'module': 'iso_transcoder_makemkv',
     'setup': _setup('default', ['myd_111111_v01_pm.iso'],
                     [{'title_t00.mkv': {}, 'title_t01.mkv': dict(sub_langs=(), seconds=1.0, pattern='testsrc')}]),
     'env': ENVS['default'], 'args': _args()},
    {'name': 'iso_transcoder_makemkv-extract-subs-only', 'module': 'iso_transcoder_makemkv',
     'setup': _setup('extract', ['myd_111111_v01_pm.iso'], [{'title_t00.mkv': dict(sub_langs=('eng', 'fre'))}]),
     'env': ENVS['extract'], 'args': _args('--extract-subs-only')},
    # Duplicate English tracks plus a Chinese-tagged track (Latin text -> fails the Han check)
    {'name': 'iso_transcoder_makemkv-srt-only', 'module': 'iso_transcoder_makemkv',
     'setup': _setup('srt', ['myd_111111_v01_pm.iso'], [{'title_t00.mkv': dict(sub_langs=('eng', 'eng', 'chi'))}]),
     'env': ENVS['srt'], 'args': _args('--srt-only')},
    {'name': 'iso_transcoder_makemkv-force-concat', 'module': 'iso_transcoder_makemkv',
     'setup': _setup('force', ['myd_111111_v01_pm.iso'],
                     [{'title_t00.mkv': {}, 'title_t01.mkv': dict(pattern='testsrc')}]),
     'env': ENVS['force'], 'args': _args('-f')},
    # What the harness alone gives: makemkvcon writes nothing
    {'name': 'iso_transcoder_makemkv-no-mkv-output', 'module': 'iso_transcoder_makemkv',
     'setup': _setup('nomkv', ['myd_111111_v01_pm.iso', 'myd_222222_v01_pm.iso'], []),
     'env': ENVS['nomkv'], 'args': _args()},
    {'name': 'iso_transcoder_makemkv-conflicting-flags', 'module': 'iso_transcoder_makemkv',
     'setup': _setup('both', ['myd_111111_v01_pm.iso'], []),
     'env': ENVS['both'], 'args': _args('--extract-subs-only', '--srt-only')},
]
