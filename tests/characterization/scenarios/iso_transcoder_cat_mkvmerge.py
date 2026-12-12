"""Scenarios for iso_transcoder_cat_mkvmerge.py (hdiutil attach -> cat VOBs -> ffmpeg H.264 MP4).

The script mounts each ISO under ~/iso_mounts/ISO_Volume_N with `hdiutil attach`, which the
harness records but never runs, and later `shutil.rmtree`s ~/iso_mounts. HOME is therefore
pointed into the sandbox (SandboxEnv), and a watcher (fake_mounts) copies the ISO's
VIDEO_TS tree into the mount point during the script's 3 s post-mount sleep, standing in for
the real mount. `cat` is not shimmed (not in the command list). Temp .vob/.mkv names are made
deterministic and TMPDIR points into the sandbox, so leftover temp files are visible.
"""
from pathlib import Path
import fixtures_disc_extra as fd

# Short titles keep each ffmpeg encode under its 0.5 s progress-report period (see report notes)
TWO_TS = dict(titlesets=((0.5,), (0.5,)), split_vobs=True)
ONE_TS = dict(titlesets=((0.5,),))
ENVS = {name: fd.SandboxEnv(home=True, tmpdir=True, deterministic_tmp=True)
        for name in ('default', 'force', 'split', 'nomount', 'force-nomount')}


def _setup(name, isos, mounts):
    def setup(sb: Path):
        ENVS[name].prepare(sb)
        for iso_name, kw in isos:
            fd.dvd_iso(sb / 'isos' / iso_name, **kw)
        if mounts:
            fd.fake_mounts(sb / 'home' / 'iso_mounts', 'ISO_Volume_*', [fd.dvd_tree_source(**kw) for kw in mounts])
    return setup


SCENARIOS = [
    # Two ISOs: one with two titlesets (VOBs split 1/2 -> f01r01, f01r02), one with one titleset (_sc)
    {'name': 'iso_transcoder_cat_mkvmerge-default', 'module': 'iso_transcoder_cat_mkvmerge',
     'setup': _setup('default', [('myd_111111_v01_pm.iso', TWO_TS), ('myd_222222_v01_pm.iso', ONE_TS)],
                     [TWO_TS, ONE_TS]),
     'env': ENVS['default'], 'stdin': '',
     'args': lambda sb: ['-i', str(sb / 'isos'), '-o', str(sb / 'out')]},
    {'name': 'iso_transcoder_cat_mkvmerge-force-concat', 'module': 'iso_transcoder_cat_mkvmerge',
     'setup': _setup('force', [('myd_111111_v01_pm.iso', TWO_TS)], [TWO_TS]),
     'env': ENVS['force'], 'stdin': '',
     'args': lambda sb: ['-i', str(sb / 'isos'), '-o', str(sb / 'out'), '-f']},
    # -s references an unassigned temp file (UnboundLocalError); the ISO is never detached
    {'name': 'iso_transcoder_cat_mkvmerge-split', 'module': 'iso_transcoder_cat_mkvmerge',
     'setup': _setup('split', [('myd_111111_v01_pm.iso', TWO_TS)], [TWO_TS]),
     'env': ENVS['split'], 'stdin': '',
     'args': lambda sb: ['-i', str(sb / 'isos'), '-o', str(sb / 'out'), '-s']},
    # What the harness alone gives: mount point stays empty, so nothing is transcoded (output = input dir)
    {'name': 'iso_transcoder_cat_mkvmerge-empty-mount', 'module': 'iso_transcoder_cat_mkvmerge',
     'setup': _setup('nomount', [('myd_111111_v01_pm.iso', ONE_TS)], []),
     'env': ENVS['nomount'], 'stdin': '',
     'args': lambda sb: ['-i', str(sb / 'isos')]},
    # -f with an empty mount: `cat` with no files reads stdin (empty), both concat methods fail
    {'name': 'iso_transcoder_cat_mkvmerge-force-empty-mount', 'module': 'iso_transcoder_cat_mkvmerge',
     'setup': _setup('force-nomount', [('myd_111111_v01_pm.iso', ONE_TS)], []),
     'env': ENVS['force-nomount'], 'stdin': '',
     'args': lambda sb: ['-i', str(sb / 'isos'), '-o', str(sb / 'out'), '-f']},
]
