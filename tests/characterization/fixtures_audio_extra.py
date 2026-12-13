"""Extra deterministic audio fixtures for the audio-script characterization scenarios.

Same conventions as fixtures.py: bit-exact ffmpeg output, cached under .fixture_cache/.
"""
from __future__ import annotations

from pathlib import Path
import shutil

import fixtures as fx

# Environment shared by scenarios of scripts that draw tqdm progress bars: tqdm prints
# rates (e.g. "12.3file/s") and timing-dependent refreshes that no normalization removes.
NO_TQDM = {'TQDM_DISABLE': '1'}


def noisy_tone(dest: Path, *, seconds: float = 2.0, silence_head: float = 0.0, silence_tail: float = 0.0,
               channels: int = 2, rate: int = 96000, codec: str = 'pcm_s24le', tone_hz: int = 440,
               tone_amp: float = 0.5, noise_amp: float = 0.001, stereo_mode: str = 'dual') -> Path:
    """A tone surrounded by low-level white noise ("tape hiss"), noise seeded for determinism.

    stereo_mode: 'dual' = identical channels (dual mono); 'stereo' = different tones per channel.
    """
    total = silence_head + seconds + silence_tail
    params = dict(kind='noisy_tone', seconds=seconds, head=silence_head, tail=silence_tail, channels=channels,
                  rate=rate, codec=codec, tone=tone_hz, amp=tone_amp, noise=noise_amp, mode=stereo_mode,
                  ext=dest.suffix)

    def build(out: Path):
        delay = int(silence_head * 1000)
        tone_l = (f'sine=frequency={tone_hz}:sample_rate={rate}:duration={seconds},volume={tone_amp},'
                  f'adelay={delay}:all=1,apad=whole_dur={total}')
        tone_r = (f'sine=frequency={tone_hz * 3 // 2}:sample_rate={rate}:duration={seconds},volume={tone_amp},'
                  f'adelay={delay}:all=1,apad=whole_dur={total}')
        noise = f'anoisesrc=color=white:amplitude={noise_amp}:seed=7:sample_rate={rate}:duration={total}'
        if channels == 1:
            graph = f'{tone_l}[t];{noise}[n];[t][n]amix=inputs=2:normalize=0'
        elif stereo_mode == 'dual':
            graph = (f'{tone_l}[t];{noise}[n];[t][n]amix=inputs=2:normalize=0,'
                     'pan=stereo|c0=c0|c1=c0')
        else:
            graph = (f'{tone_l}[tl];{tone_r}[tr];{noise},asplit[n1][n2];'
                     f'[tl][n1]amix=inputs=2:normalize=0[l];[tr][n2]amix=inputs=2:normalize=0[r];'
                     f'[l][r]join=inputs=2:channel_layout=stereo')
        fx._ffmpeg(['-f', 'lavfi', '-i', graph, '-c:a', codec, *fx.BITEXACT, str(out)])

    src = fx._cached(f'noisy{dest.suffix}', params, build)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def cue_sheet(dest: Path, titles: list[tuple[str, str]], wav_name: str = 'disc.wav') -> Path:
    """A minimal CUE sheet: titles = [(performer, title), ...], one TRACK per entry, track n at (n-1) s."""
    lines = ['PERFORMER "Various"', 'TITLE "Test Disc"', f'FILE "{wav_name}" WAVE']
    for n, (performer, title) in enumerate(titles, start=1):
        lines += [f'  TRACK {n:02d} AUDIO', f'    TITLE "{title}"', f'    PERFORMER "{performer}"',
                  f'    INDEX 01 00:{n - 1:02d}:00']
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text('\n'.join(lines) + '\n')
    return dest


def fake_aea(dest: Path, tag: bytes = b'AEA') -> Path:
    """Placeholder MiniDisc ATRAC (.aea) file: fixed bytes, not decodable audio (no ATRAC encoder exists)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(tag * 700)
    return dest


def ltc_stereo(dest: Path, *, seconds: int = 12, ltc_channel: str = 'right', fps: int = 30,
               video: bool = False) -> Path:
    """Program audio (pink noise with a slow swell, so it reads as active) on one channel and real LTC (ltcgen, from 01:00:00:00) on the other.

    The classic "timecode on a spare channel" layout that LTC detection exists for. With video=True
    the audio is muxed with an NTSC FFV1 picture into an MKV (for video_processing / remake tests).
    """
    params = dict(kind='ltc_stereo', program='pink-tremolo', seconds=seconds, ltc=ltc_channel, fps=fps, video=video, ext=dest.suffix)

    def build(out: Path):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            ltc = Path(tmp) / 'ltc.wav'
            subprocess.run(['ltcgen', '-f', str(fps), '-s', '48000', '-t', '01:00:00:00',
                            '-l', f'{seconds}:00', str(ltc)], check=True, capture_output=True)
            tone = (f'anoisesrc=color=pink:amplitude=0.3:seed=7:sample_rate=48000:duration={seconds},'
                    'tremolo=f=0.5:d=0.9')
            left, right = ('[1:a]', '[0:a]') if ltc_channel == 'right' else ('[0:a]', '[1:a]')
            graph = f'{left}{right}amerge=inputs=2,aformat=channel_layouts=stereo[a]'
            args = ['-i', str(ltc), '-f', 'lavfi', '-i', tone]
            if video:
                w, h, rate, sar, _ = fx.NTSC
                args += ['-f', 'lavfi', '-i', f'testsrc2=size={w}x{h}:rate={rate}:duration={seconds},setsar={sar}']
                args += ['-filter_complex', graph, '-map', '2:v', '-map', '[a]',
                         '-c:v', 'ffv1', '-level', '3', '-g', '1', '-c:a', 'pcm_s24le']
            else:
                args += ['-filter_complex', graph, '-map', '[a]', '-c:a', 'pcm_s24le']
            fx._ffmpeg(args + ['-t', str(seconds), *fx.BITEXACT, str(out)])

    src = fx._cached(f'ltc{dest.suffix}', params, build)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest
