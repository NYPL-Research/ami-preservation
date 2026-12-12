"""The standard MP4 service-copy recipe, in one place.

Every script that makes an H.264/AAC service copy builds its ffmpeg command from these
pieces, so changing the recipe here changes it everywhere. Scripts still supply what is
specific to them: inputs, stream mapping, audio panning, and crop/aspect/flip filters.

Standard (approved December 2026):
  video  libx264, yuv420p, CRF 21, faststart
  deinterlace  idet,bwdif=1 for interlaced sources; none for film or other progressive sources
  audio  AAC 320 kb/s, 48 kHz
"""
from __future__ import annotations

H264_VIDEO_ARGS = ['-c:v', 'libx264', '-movflags', 'faststart', '-pix_fmt', 'yuv420p', '-crf', '21']
AAC_AUDIO_ARGS = ['-c:a', 'aac', '-b:a', '320k', '-ar', '48000']
DEINTERLACE_FILTER = 'idet,bwdif=1'


def video_filter(*filters: str | None, interlaced: bool = True) -> str:
    """Comma-joined -vf chain: the deinterlacer first (for interlaced sources), then `filters`."""
    chain = ([DEINTERLACE_FILTER] if interlaced else []) + [f for f in filters if f]
    return ','.join(chain)
