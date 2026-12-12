"""Extra deterministic fixtures for video-script characterization scenarios.

* dpx_sequence(): tiny bit-exact DPX frame sequences (for rawcooked-based scripts).
* rawcooked_mkv(): a small MKV produced by RAWcooked from a DPX sequence (cached).
* make_bag(): a minimal, hand-written BagIt bag with fixed metadata (no bagit.py dates).
* fix_mtime(): pin a file's modification time so MediaInfo-derived dates are stable.
* install_gui_stubs(): put recording stand-ins for GUI players (mpv, ffplay) first on PATH.
  The harness does not shim these, and the real ones would open windows. Each stub appends
  its argv to `<cwd>/<tool>.calls.txt`, which the harness then captures as a written file.
* install_rawcooked_progress_filter(): a transparent `rawcooked` wrapper that, only when the
  scenario sets RAWCOOKED_ENV, strips RAWcooked's carriage-return progress meter
  ("Time=… (N%)", "NN MiB/s, NN.NNx realtime") from stderr. Those numbers depend on machine
  speed and are not covered by the harness normalizer. The script under test never sees the
  difference (none of these scripts parse rawcooked's stderr); exit status is preserved.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import fixtures as fx

HERE = Path(__file__).resolve().parent
STUB_DIR = fx.CACHE / 'gui_stubs'
FIXED_MTIME = 1577880000  # 2020-01-01 12:00:00 UTC


def fix_mtime(path: Path, ts: int = FIXED_MTIME) -> Path:
    os.utime(path, (ts, ts))
    return path


def dpx_sequence(folder: Path, stem: str, *, frames: int = 3, size: str = '320x240',
                 pix_fmt: str = 'gbrp10le', rate: str = '24') -> list[Path]:
    """Write `<stem>_0000000.dpx` ... into `folder` (bit-exact, cached)."""
    params = dict(frames=frames, size=size, pix_fmt=pix_fmt, rate=rate)
    key = hashlib.md5(repr(sorted(params.items())).encode()).hexdigest()[:12]
    cache_dir = fx.CACHE / f'dpx-{key}'
    if not cache_dir.exists():
        tmp = fx.CACHE / f'dpx-{key}.part{os.getpid()}'
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        fx._ffmpeg(['-f', 'lavfi', '-i', f'testsrc2=size={size}:rate={rate}', '-frames:v', str(frames),
                    '-pix_fmt', pix_fmt, *fx.BITEXACT, '-start_number', '0', str(tmp / 'f_%07d.dpx')])
        try:
            os.replace(tmp, cache_dir)
        except OSError:
            shutil.rmtree(tmp, ignore_errors=True)
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for src in sorted(cache_dir.glob('f_*.dpx')):
        dest = folder / f"{stem}_{src.stem.split('_')[-1]}.dpx"
        shutil.copyfile(src, dest)
        out.append(dest)
    return out


def rawcooked_mkv(dest: Path, *, frames: int = 3) -> Path:
    """A RAWcooked-encoded MKV (DPX → FFV1) suitable for `rawcooked --check`."""
    target = fx.CACHE / f'rawcooked-{frames}.mkv'
    if not target.exists():
        work = fx.CACHE / f'rawcooked-work{os.getpid()}'
        shutil.rmtree(work, ignore_errors=True)
        dpx_sequence(work / 'seq', 'seq', frames=frames)
        out = work / 'out.mkv'
        subprocess.run(['rawcooked', '--no-check-padding', '-y', str(work / 'seq'), '-o', str(out)],
                       check=True, capture_output=True)
        os.replace(out, target)
        shutil.rmtree(work, ignore_errors=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(target, dest)
    return dest


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def make_bag(bag: Path) -> Path:
    """Turn `bag` (with payload already under bag/data) into a BagIt bag with fixed metadata."""
    data = bag / 'data'
    files = sorted(p for p in data.rglob('*') if p.is_file())
    (bag / 'bagit.txt').write_text('BagIt-Version: 0.97\nTag-File-Character-Encoding: UTF-8\n')
    oxum = f"{sum(p.stat().st_size for p in files)}.{len(files)}"
    (bag / 'bag-info.txt').write_text(f'Bag-Software-Agent: fixture\nBagging-Date: 2020-01-01\nPayload-Oxum: {oxum}\n')
    (bag / 'manifest-md5.txt').write_text(
        ''.join(f'{_md5(p)}  {p.relative_to(bag).as_posix()}\n' for p in files))
    (bag / 'tagmanifest-md5.txt').write_text(
        ''.join(f'{_md5(bag / n)}  {n}\n' for n in ('bag-info.txt', 'bagit.txt', 'manifest-md5.txt')))
    return bag


_STUB = '''#!/bin/bash
{{ printf '%s' "{tool}"; for a in "$@"; do printf '\\n  %s' "$a"; done; printf '\\n'; }} >> "$PWD/{tool}.calls.txt"
exit 0
'''


def install_gui_stubs() -> None:
    """No-op: the harness now records mpv/ffplay itself (RECORD_ONLY_TOOLS) and never runs them."""
    return None


RAWCOOKED_ENV = {'AMICHAR_FILTER_RAWCOOKED_PROGRESS': '1'}

def install_rawcooked_progress_filter() -> None:
    """No-op: the harness now normalizes RAWcooked's speed meter itself."""
    return None


def bars_then_content(dest: Path, *, standard=fx.NTSC, bars_seconds: float = 3.0, seconds: float = 2.0,
                      container: str = 'mkv', vcodec: str = 'ffv1') -> Path:
    """SMPTE bars + 1 kHz tone, then seeded Game-of-Life content with pink noise (or content only
    when bars_seconds == 0). Unlike fx.video's mandelbrot/testsrc patterns, trim_colorbars'
    detector does not mistake this content for bars, so the real bars→content boundary is found."""
    width, height, rate, sar, field = standard
    params = dict(kind='bars_then_life', standard=standard, bars=bars_seconds, seconds=seconds,
                  container=container, vcodec=vcodec)

    def build(out: Path):
        life = (f'life=size={width}x{height}:rate={rate}:seed=1:ratio=0.3:mold=10:'
                f'life_color=white:death_color=black:mold_color=0x6060ff,'
                f'trim=duration={seconds},setpts=PTS-STARTPTS')
        noise = (f'anoisesrc=color=pink:amplitude=0.2:seed=1:sample_rate=48000:duration={seconds},'
                 'aformat=channel_layouts=stereo')
        if bars_seconds:
            vsrc = f'smptebars=size={width}x{height}:rate={rate}:duration={bars_seconds}[b];{life}[p];[b][p]concat=n=2:v=1:a=0'
            asrc = (f'sine=frequency=1000:sample_rate=48000:duration={bars_seconds},aformat=channel_layouts=stereo[t];'
                    f'{noise}[s];[t][s]concat=n=2:v=0:a=1')
        else:
            vsrc, asrc = life, noise
        vf = [f'setsar={sar}', 'format=yuv422p' if vcodec != 'libx264' else 'format=yuv420p']
        if field != 'progressive':
            vf.append(f'setfield={"bff" if field == "bt" else "tff"}')
        args = ['-f', 'lavfi', '-i', vsrc, '-f', 'lavfi', '-i', asrc, '-map', '0:v', '-map', '1:a']
        if vcodec == 'ffv1':
            args += ['-c:v', 'ffv1', '-level', '3', '-g', '1', '-slices', '4', '-slicecrc', '1', '-pix_fmt', 'yuv422p10le']
        elif vcodec == 'prores':
            args += ['-c:v', 'prores_ks', '-profile:v', '3', '-pix_fmt', 'yuv422p10le']
        else:
            args += ['-c:v', vcodec]
        acodec = {'mp4': 'aac'}.get(container, 'pcm_s24le')
        args += ['-c:a', acodec, '-vf', ','.join(vf), '-t', str(seconds + bars_seconds), *fx.BITEXACT, str(out)]
        fx._ffmpeg(args)

    src = fx._cached(f'barslife.{container}', params, build)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def exact_sar_mov(dest: Path, *, standard, seconds: float = 1.0, audio_streams: int = 1) -> Path:
    """ProRes MOV whose SAR is stored exactly (fx.video's setsar rounds e.g. 853/720 to 77/65,
    since setsar's default max denominator is 100)."""
    width, height, rate, sar, field = standard
    params = dict(kind='exact_sar', standard=standard, seconds=seconds, audio_streams=audio_streams)

    def build(out: Path):
        args = ['-f', 'lavfi', '-i', f'testsrc2=size={width}x{height}:rate={rate}:duration={seconds}']
        for i in range(audio_streams):
            args += ['-f', 'lavfi', '-i', f'sine=frequency={440 * (i + 1)}:sample_rate=48000:duration={seconds},'
                                          'pan=stereo|c0=c0|c1=c0']
        args += ['-map', '0:v'] + [x for i in range(audio_streams) for x in ('-map', f'{i + 1}:a')]
        vf = [f'setsar={sar}:max=10000']
        if field != 'progressive':
            vf.append(f'setfield={"bff" if field == "bt" else "tff"}')
        args += ['-vf', ','.join(vf), '-c:v', 'prores_ks', '-profile:v', '3', '-pix_fmt', 'yuv422p10le',
                 '-c:a', 'pcm_s24le', '-t', str(seconds), *fx.BITEXACT, str(out)]
        fx._ffmpeg(args)

    src = fx._cached('exactsar.mov', params, build)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest
