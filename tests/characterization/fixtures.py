"""Small, deterministic test media for characterization scenarios.

Every generator writes bit-exact output (no timestamps or encoder version tags), and
results are cached under .fixture_cache/ so repeated runs are fast and identical.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

CACHE = Path(__file__).resolve().parent / '.fixture_cache'
BITEXACT = ['-fflags', '+bitexact', '-flags:v', '+bitexact', '-flags:a', '+bitexact', '-map_metadata', '-1']

# Video standards: (width, height, rate, sample aspect ratio, field order)
NTSC = (720, 486, '30000/1001', '10/11', 'bt')
NTSC_480 = (720, 480, '30000/1001', '10/11', 'bt')
PAL = (720, 576, '25', '16/15', 'tb')
HD = (1920, 1080, '30000/1001', '1/1', 'progressive')


def _cached(name: str, params: dict, build) -> Path:
    key = hashlib.md5(json.dumps([name, params], sort_keys=True).encode()).hexdigest()[:12]
    suffix = Path(name).suffix
    target = CACHE / f'{Path(name).stem}-{key}{suffix}'
    if not target.exists():
        CACHE.mkdir(exist_ok=True)
        # Unique temp name per process: parallel runs may build the same fixture at once;
        # the atomic rename means whichever finishes last wins with identical content.
        tmp = target.with_name(f'{target.stem}.part{os.getpid()}{suffix}')
        build(tmp)
        os.replace(tmp, target)
    return target


def _ffmpeg(args: list[str]) -> None:
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args], check=True)


def _audio_source(seconds: float, channels: int, active: str, tone_hz: int = 440) -> list[str]:
    """Audio filter graph: 'both' = signal on every channel; 'left'/'right' = one channel only."""
    if active == 'both':
        return ['-f', 'lavfi', '-i', f'sine=frequency={tone_hz}:sample_rate=48000:duration={seconds},'
                                     f'pan={"stereo|c0=c0|c1=c0" if channels == 2 else "mono|c0=c0"}']
    left = 'c0' if active == 'left' else '0*c0'
    right = 'c0' if active == 'right' else '0*c0'
    return ['-f', 'lavfi', '-i', f'sine=frequency={tone_hz}:sample_rate=48000:duration={seconds},pan=stereo|c0={left}|c1={right}']


def video(dest: Path, *, standard=NTSC, seconds: float = 2.0, container: str = 'mkv', vcodec: str = 'ffv1',
          channels: int = 2, active_audio: str = 'both', pattern: str = 'testsrc2', bars_seconds: float = 0.0,
          audio_streams: int = 1) -> Path:
    """Write a test video to `dest` (copied from cache). `bars_seconds` > 0 prepends SMPTE bars + 1 kHz tone."""
    width, height, rate, sar, field = standard
    params = dict(program_audio='pink-noise' if bars_seconds else 'sine', standard=standard, seconds=seconds, container=container, vcodec=vcodec, channels=channels,
                  active=active_audio, pattern=pattern, bars=bars_seconds, audio_streams=audio_streams)

    def build(out: Path):
        def src(name, length):
            # Some sources (e.g. mandelbrot) have no duration option; trim those instead.
            if name in ('mandelbrot', 'life', 'cellauto'):
                return f'{name}=size={width}x{height}:rate={rate},trim=duration={length},setpts=PTS-STARTPTS'
            return f'{name}=size={width}x{height}:rate={rate}:duration={length}'
        vsrc = src(pattern, seconds)
        if bars_seconds:
            vsrc = (f'smptebars=size={width}x{height}:rate={rate}:duration={bars_seconds}[b];'
                    f'{src(pattern, seconds)}[p];[b][p]concat=n=2:v=1:a=0')
        total = seconds + bars_seconds
        args = ['-f', 'lavfi', '-i', vsrc]
        if bars_seconds:
            args += ['-f', 'lavfi', '-i', f'sine=frequency=1000:sample_rate=48000:duration={bars_seconds},'
                                          f'aformat=channel_layouts=stereo[t];'
                                          f'anoisesrc=color=pink:amplitude=0.2:seed=1:sample_rate=48000:duration={seconds},aformat=channel_layouts=stereo[s];'
                                          '[t][s]concat=n=2:v=0:a=1']
        else:
            for _ in range(audio_streams):
                args += _audio_source(total, channels, active_audio)
        vf = [f'setsar={sar}']
        if field != 'progressive':
            vf.append(f'setfield={"bff" if field == "bt" else "tff"}')
        args += ['-map', '0:v'] + [x for i in range(1, (2 if bars_seconds else audio_streams + 1)) for x in ('-map', f'{i}:a')]
        if vcodec == 'ffv1':
            args += ['-c:v', 'ffv1', '-level', '3', '-g', '1', '-slices', '4', '-slicecrc', '1', '-pix_fmt', 'yuv422p10le']
        elif vcodec == 'v210':
            args += ['-c:v', 'v210']
        elif vcodec == 'prores':
            args += ['-c:v', 'prores_ks', '-profile:v', '3', '-pix_fmt', 'yuv422p10le']
        elif vcodec == 'mpeg2':
            args += ['-c:v', 'mpeg2video', '-pix_fmt', 'yuv420p', '-b:v', '5M']
        elif vcodec == 'dv':
            args += ['-c:v', 'dvvideo', '-pix_fmt', 'yuv411p']
        else:
            args += ['-c:v', vcodec]
        if field != 'progressive' and vcodec in ('ffv1', 'v210', 'prores'):
            args += ['-field_order', field]
        acodec = {'mkv': 'pcm_s24le', 'mov': 'pcm_s24le', 'dv': 'pcm_s16le', 'm2t': 'mp2', 'mp4': 'aac'}.get(container, 'pcm_s24le')
        args += ['-c:a', acodec, '-vf', ','.join(vf), '-t', str(total), *BITEXACT]
        if container == 'm2t':
            args += ['-f', 'mpegts']
        elif container == 'dv':
            args += ['-f', 'dv']
        args.append(str(out))
        _ffmpeg(args)

    src = _cached(f'video.{container}', params, build)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def audio(dest: Path, *, seconds: float = 2.0, channels: int = 2, codec: str = 'pcm_s24le', rate: int = 96000,
          active: str = 'both', silence_head: float = 0.0, silence_tail: float = 0.0, tone_hz: int = 440) -> Path:
    """Write a test audio file (format from the extension of `dest`)."""
    params = dict(seconds=seconds, channels=channels, codec=codec, rate=rate, active=active,
                  head=silence_head, tail=silence_tail, tone=tone_hz, ext=dest.suffix)

    def build(out: Path):
        chain = f'sine=frequency={tone_hz}:sample_rate={rate}:duration={seconds}'
        if channels == 2:
            left = 'c0' if active in ('both', 'left') else '0*c0'
            right = 'c0' if active in ('both', 'right') else '0*c0'
            chain += f',pan=stereo|c0={left}|c1={right}'
        if silence_head or silence_tail:
            chain += f',adelay={int(silence_head * 1000)}:all=1,apad=pad_dur={silence_tail}'
        _ffmpeg(['-f', 'lavfi', '-i', chain, '-c:a', codec, *BITEXACT, str(out)])

    src = _cached(f'audio{dest.suffix}', params, build)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def write_json(dest: Path, data: dict) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=4))
    return dest
