"""Extra deterministic fixtures for disc/ISO and media-metadata scenarios.

* DVD-Video trees (VIDEO_TS) authored offline with ffmpeg (-target *-dvd) + dvdauthor,
  optionally with a real DVD subpicture (VobSub) stream made with spumux.
* ISO images: DVD-Video (mkisofs -dvd-video), plain data (mkisofs), and pure UDF
  (hdiutil makehybrid). mkisofs/hdiutil embed creation dates, so every image is built once
  and cached; scenarios always copy the cached bytes.
* MKVs with VobSub subtitle tracks (what MakeMKV produces from DVDs).
* `sandbox_env`: per-scenario environment (HOME / TMPDIR inside the sandbox, deterministic
  Python temp-file names) for scripts that write under ~ or use tempfile.
* `fake_mounts`: stands in for `hdiutil attach` / `makemkvcon` (both record-only in the
  harness) by dropping prepared content into the directory the script waits on.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import site
import subprocess
import sys
import threading
import time
from pathlib import Path

import fixtures as fx

CACHE = fx.CACHE
_BITEXACT = fx.BITEXACT


def _run(cmd, **kw):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


def _cached_dir(name: str, params: dict, build) -> Path:
    key = hashlib.md5(json.dumps([name, params], sort_keys=True).encode()).hexdigest()[:12]
    target = CACHE / f'{name}-{key}'
    if not target.exists():
        CACHE.mkdir(exist_ok=True)
        tmp = CACHE / f'{name}-{key}.part{os.getpid()}'
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir()
        build(tmp)
        try:
            os.rename(tmp, target)
        except OSError:  # another process won the race with identical content
            shutil.rmtree(tmp)
    return target


# --- DVD media ---------------------------------------------------------------------

_DVD = {'ntsc': ('720x480', '30000/1001', 'ntsc-dvd'), 'pal': ('720x576', '25', 'pal-dvd')}


def _subtitle_png(path: Path, text: str, width: int = 720) -> None:
    """Two-colour (transparent + white) text image, as spumux requires (<= 4 colours)."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=36)
    mask = Image.new('L', (width, 60), 0)
    ImageDraw.Draw(mask).text((20, 8), text, fill=255, font=font)
    mask = mask.point(lambda v: 255 if v > 110 else 0)
    img = Image.new('RGBA', mask.size, (0, 0, 0, 0))
    img.paste((255, 255, 255, 255), mask=mask)
    img.save(path)


def dvd_mpeg(*, standard='ntsc', seconds=2.0, tone=440, pattern='testsrc2',
             subs: list | None = None) -> Path:
    """DVD-compliant MPEG-PS (MPEG-2 + AC-3). `subs` = [(start, end, text), ...] adds a subpicture stream."""
    size, rate, target = _DVD[standard]
    params = dict(standard=standard, seconds=seconds, tone=tone, pattern=pattern, subs=subs)

    def build(tmp: Path):
        work = tmp.parent / f'{tmp.stem}-work'
        if work.exists():
            shutil.rmtree(work)
        work.mkdir()
        base = work / 'base.mpg'
        fx._ffmpeg(['-f', 'lavfi', '-i', f'{pattern}=size={size}:rate={rate}:duration={seconds}',
                    '-f', 'lavfi', '-i', f'sine=frequency={tone}:sample_rate=48000:duration={seconds}',
                    '-target', target, '-b:v', '2000k', *_BITEXACT, str(base)])
        if subs:
            spus = []
            for n, (start, end, text) in enumerate(subs):
                png = work / f'sub{n}.png'
                _subtitle_png(png, text)
                yoff = 400 if standard == 'ntsc' else 480
                spus.append(f'<spu start="{start}" end="{end}" image="{png}" xoffset="0" yoffset="{yoff}"/>')
            xml = work / 'subs.xml'
            xml.write_text(f'<subpictures><stream>{"".join(spus)}</stream></subpictures>')
            with open(base, 'rb') as src, open(tmp, 'wb') as dst:
                subprocess.run(['spumux', '-s', '0', str(xml)], stdin=src, stdout=dst, stderr=subprocess.DEVNULL,
                               check=True, env={**os.environ, 'VIDEO_FORMAT': standard.upper()})
        else:
            shutil.copyfile(base, tmp)
        shutil.rmtree(work)

    return fx._cached('dvd.mpg', params, build)


def dvd_tree_source(*, titlesets=((2.0,),), standard='ntsc', split_vobs=False, subs=None) -> Path:
    """Cached DVD root holding VIDEO_TS/ + AUDIO_TS/. `titlesets` = per titleset, per title duration.

    `split_vobs=True` splits each VTS_xx_1.VOB at a sector boundary into _1/_2 (as real
    discs split VOBs at 1 GB), so multi-VOB concatenation paths can be exercised.
    """
    params = dict(titlesets=[list(t) for t in titlesets], standard=standard, split=split_vobs, subs=subs)

    def build(tmp: Path):
        xml = ['<dvdauthor dest="%s"><vmgm/>' % (tmp / 'DVD')]
        for t_index, titles in enumerate(titlesets):
            xml.append('<titleset><titles>')
            for n, seconds in enumerate(titles):
                mpg = dvd_mpeg(standard=standard, seconds=seconds, tone=440 + 110 * (t_index * 4 + n),
                               subs=subs)
                xml.append(f'<pgc><vob file="{mpg}"/></pgc>')
            xml.append('</titles></titleset>')
        xml.append('</dvdauthor>')
        (tmp / 'dvd.xml').write_text(''.join(xml))
        _run(['dvdauthor', '-x', str(tmp / 'dvd.xml')], env={**os.environ, 'VIDEO_FORMAT': standard.upper()})
        (tmp / 'dvd.xml').unlink()
        (tmp / 'DVD' / 'AUDIO_TS').mkdir(exist_ok=True)
        if split_vobs:
            for vob in sorted((tmp / 'DVD' / 'VIDEO_TS').glob('VTS_*_1.VOB')):
                data = vob.read_bytes()
                cut = (len(data) // 2048 // 2) * 2048
                vob.write_bytes(data[:cut])
                vob.with_name(vob.name.replace('_1.VOB', '_2.VOB')).write_bytes(data[cut:])

    return _cached_dir('dvdtree', params, build) / 'DVD'


def dvd_tree(dest: Path, **kw) -> Path:
    """Copy a cached DVD-Video tree (see dvd_tree_source) to `dest`."""
    src = dvd_tree_source(**kw)
    dest.mkdir(parents=True, exist_ok=True)
    for child in sorted(src.iterdir()):
        shutil.copytree(child, dest / child.name)
    return dest


# --- ISO images --------------------------------------------------------------------

def dvd_iso(dest: Path, *, label='TEST_DVD', **tree_kw) -> Path:
    params = dict(label=label, **{k: (list(map(list, v)) if k == 'titlesets' else v) for k, v in tree_kw.items()})

    def build(out: Path):
        tree = out.parent / f'{out.stem}-tree'
        if tree.exists():
            shutil.rmtree(tree)
        dvd_tree(tree, **tree_kw)
        _run(['mkisofs', '-dvd-video', '-V', label, '-o', str(out), str(tree)])
        shutil.rmtree(tree)

    return _copy(fx._cached('dvd.iso', params, build), dest)


def data_iso(dest: Path, *, label='DATA_DISC', files: dict | None = None) -> Path:
    """Plain ISO 9660 + Joliet image of {relative path: text}."""
    files = files or {'README.TXT': 'hello\n', 'DOCS/NOTES.TXT': 'notes\n', 'IMAGES/scan.jpg': 'not really a jpeg\n'}
    params = dict(label=label, files=files)

    def build(out: Path):
        tree = out.parent / f'{out.stem}-tree'
        if tree.exists():
            shutil.rmtree(tree)
        for rel, text in files.items():
            (tree / rel).parent.mkdir(parents=True, exist_ok=True)
            (tree / rel).write_text(text)
        _run(['mkisofs', '-J', '-r', '-V', label, '-o', str(out), str(tree)])
        shutil.rmtree(tree)

    return _copy(fx._cached('data.iso', params, build), dest)


def udf_iso(dest: Path, *, label='UDF_DISC', hybrid=False) -> Path:
    """Pure UDF (or ISO+UDF hybrid) image made with `hdiutil makehybrid`."""
    params = dict(label=label, hybrid=hybrid)

    def build(out: Path):
        tree = out.parent / f'{out.stem}-tree'
        if tree.exists():
            shutil.rmtree(tree)
        (tree / 'FOLDER').mkdir(parents=True)
        (tree / 'FOLDER' / 'file1.txt').write_text('udf content\n')
        (tree / 'report.pdf').write_text('%PDF-1.4 fake\n')
        flags = ['-iso', '-udf'] if hybrid else ['-udf']
        target = out.with_name(out.stem + '-hd.iso')
        _run(['hdiutil', 'makehybrid', *flags, '-udf-volume-name', label, '-default-volume-name', label,
              '-o', str(target), str(tree)])
        os.replace(target, out)
        shutil.rmtree(tree)

    return _copy(fx._cached('udf.iso', params, build), dest)


def damaged_copy(src: Path, dest: Path, *, truncate: int = 0, append: bytes = b'') -> Path:
    data = src.read_bytes()
    if truncate:
        data = data[:-truncate]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data + append)
    return dest


def _copy(src: Path, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


# --- MKVs with VobSub (what MakeMKV writes) ---------------------------------------

ENGLISH_SUBS = [
    ('00:00:00.10', '00:00:00.40', 'THE CAT IS ON THE TABLE'),
    ('00:00:00.50', '00:00:00.80', 'WE WERE AT THE PARK TODAY'),
    ('00:00:00.90', '00:00:01.20', 'THIS IS WHAT YOU WANT'),
    ('00:00:01.30', '00:00:01.60', 'THEY HAVE ONE FOR YOU'),
    ('00:00:01.70', '00:00:01.95', 'AND THAT WAS ALL'),
]


def vobsub_mkv(dest: Path, *, seconds=2.0, sub_langs=('eng',), subs=ENGLISH_SUBS, standard='ntsc',
               pattern='testsrc2') -> Path:
    """MKV (MPEG-2 + AC-3) with one VobSub track per entry in `sub_langs` (none if empty)."""
    params = dict(seconds=seconds, langs=list(sub_langs), subs=subs, standard=standard, pattern=pattern, genpts=True)
    size = _DVD[standard][0]

    def build(out: Path):
        mpg = dvd_mpeg(standard=standard, seconds=seconds, pattern=pattern, subs=subs if sub_langs else None)
        args = ['-fflags', '+genpts', '-i', str(mpg), '-map', '0:v', '-map', '0:a']
        for _ in sub_langs:
            args += ['-map', '0:s']
        args += ['-c:v', 'copy', '-c:a', 'copy']
        if sub_langs:
            args += ['-c:s', 'dvdsub', '-s:s', size]
            for i, lang in enumerate(sub_langs):
                args += [f'-metadata:s:s:{i}', f'language={lang}']
        fx._ffmpeg([*args, *_BITEXACT, str(out)])

    return _copy(fx._cached('vobsub.mkv', params, build), dest)


# --- sandbox environment -----------------------------------------------------------

_USERBASE = CACHE / 'pyuserbase'
_USERCUSTOMIZE = '''\
# Loaded by the characterization harness's child Python only (via PYTHONUSERBASE).
# 1) keep the real user site-packages importable;
# 2) make tempfile names deterministic so commands that mention temp paths snapshot stably.
import random, site, tempfile
site.addsitedir({real_site!r})


class _DeterministicNames(tempfile._RandomNameSequence):
    @property
    def rng(self):
        if not hasattr(self, '_det_rng'):
            self._det_rng = random.Random(20240101)
        return self._det_rng


tempfile._name_sequence = _DeterministicNames()

# 3) opt-in: freeze the clock openpyxl stamps into docProps/core.xml (otherwise the
#    compressed .xlsx size wobbles by a byte from run to run).
import os
if os.environ.get('AMICHAR_OPENPYXL_UTCNOW'):
    import datetime as _dt, types as _types
    _fixed = _dt.datetime.fromisoformat(os.environ['AMICHAR_OPENPYXL_UTCNOW'])

    class _FixedDatetime(_dt.datetime):
        @classmethod
        def utcnow(cls):
            return _fixed

    _clock = _types.ModuleType('datetime')
    _clock.__dict__.update(_dt.__dict__)
    _clock.datetime = _FixedDatetime
    try:
        import openpyxl.packaging.core as _core, openpyxl.writer.excel as _excel
        _core.datetime = _clock
        _excel.datetime = _clock
    except Exception:
        pass
'''


def _userbase() -> Path:
    site_dir = _USERBASE / 'lib' / f'python{sys.version_info.major}.{sys.version_info.minor}' / 'site-packages'
    target = site_dir / 'usercustomize.py'
    text = _USERCUSTOMIZE.format(real_site=site.getusersitepackages())
    if not target.exists() or target.read_text() != text:
        site_dir.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    return _USERBASE


class SandboxEnv(dict):
    """Env dict whose sandbox-relative values are filled in by `prepare(sandbox)` during setup.

    run.py calls scenario['setup'] before it reads scenario['env'], so the same dict object
    can carry the sandbox path into the script's environment.
    """

    def __init__(self, *, home=False, tmpdir=False, deterministic_tmp=False, freeze_openpyxl=False, **extra):
        super().__init__(extra)
        self.home, self.tmpdir, self.det = home, tmpdir, deterministic_tmp or freeze_openpyxl
        if freeze_openpyxl:
            self['AMICHAR_OPENPYXL_UTCNOW'] = '2024-01-01T00:00:00'

    def prepare(self, sandbox: Path) -> None:
        if self.home:
            (sandbox / 'home').mkdir(exist_ok=True)
            self['HOME'] = str(sandbox / 'home')
        if self.tmpdir:
            (sandbox / 'tmp').mkdir(exist_ok=True)
            self['TMPDIR'] = str(sandbox / 'tmp') + '/'
        if self.det or self.home:
            # A changed HOME would otherwise hide ~/.local site-packages (pymediainfo, openpyxl).
            self['PYTHONUSERBASE'] = str(_userbase()) if self.det else site.getuserbase()


# --- fake mounts -------------------------------------------------------------------

def fake_mounts(parent: Path, pattern: str, sources: list, *, link=False, timeout: float = 300) -> threading.Thread:
    """Watch `parent` for new, empty directories matching `pattern`; fill the n-th with sources[n].

    Each source is a directory whose children are copied (or hard-linked, `link=True`, which
    is fast enough for the short window between `makemkvcon` returning and the script's glob).
    """
    def fill(target: Path, src: Path):
        for child in sorted(src.iterdir()):
            if child.is_dir():
                shutil.copytree(child, target / child.name)
            elif link:
                os.link(child, target / child.name)
            else:
                shutil.copyfile(child, target / child.name)

    def watch():
        seen = set()
        pending = list(sources)
        deadline = time.monotonic() + timeout
        while pending and time.monotonic() < deadline:
            try:
                candidates = sorted(parent.glob(pattern)) if parent.exists() else []
            except OSError:
                candidates = []
            for cand in candidates:
                try:
                    ident = (cand.name, cand.stat().st_ino)
                    if ident in seen or not cand.is_dir() or any(cand.iterdir()):
                        continue
                    seen.add(ident)
                    fill(cand, pending.pop(0))
                except OSError:
                    continue
                if not pending:
                    break
            time.sleep(0.0005)

    thread = threading.Thread(target=watch, daemon=True)
    thread.start()
    return thread
