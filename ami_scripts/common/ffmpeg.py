"""The standard MP4 service-copy recipe, in one place.

Every script that makes an H.264/AAC service copy builds its ffmpeg command from these
pieces, so changing the recipe here changes it everywhere. Scripts still supply what is
specific to them: inputs, stream mapping, audio panning, and crop/aspect/flip filters.

Standard (approved December 2026):
  video  libx264, yuv420p, CRF 21, faststart
  deinterlace  idet,bwdif=1 for interlaced sources; none for film or other progressive sources
  audio  AAC 320 kb/s, 48 kHz
  audio-only service copies  AAC 320 kb/s, faststart; 48 kHz if the source is 96 kHz or higher,
                             otherwise the source's own rate
"""
from __future__ import annotations

import subprocess

H264_VIDEO_ARGS = ['-c:v', 'libx264', '-movflags', 'faststart', '-pix_fmt', 'yuv420p', '-crf', '21']
AAC_AUDIO_ARGS = ['-c:a', 'aac', '-b:a', '320k', '-ar', '48000']
DEINTERLACE_FILTER = 'idet,bwdif=1'


def video_filter(*filters: str | None, interlaced: bool = True) -> str:
    """Comma-joined -vf chain: the deinterlacer first (for interlaced sources), then `filters`."""
    chain = ([DEINTERLACE_FILTER] if interlaced else []) + [f for f in filters if f]
    return ','.join(chain)


def probe_sample_rate(path) -> str:
    """Sample rate of the first audio stream, via ffprobe; '48000' if it can't be determined."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "a:0",
        "-show_entries", "stream=sample_rate",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
        return out if out and out.isdigit() else "48000"
    except Exception:
        return "48000"


def service_copy_sample_rate(source_rate: str) -> str:
    """Downsample to 48 kHz if the source is 96 kHz or higher, otherwise keep the native rate."""
    return "48000" if source_rate.isdigit() and int(source_rate) >= 96000 else source_rate


def aac_service_copy_args(source_rate: str) -> list[str]:
    """Audio args for an audio-only AAC service copy made from a source at `source_rate`."""
    return ['-c:a', 'aac', '-b:a', '320k', '-ar', service_copy_sample_rate(source_rate), '-movflags', '+faststart']
