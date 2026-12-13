"""LTC (Linear Timecode) detection in one audio channel, shared by every script that looks for it.

The reference implementation is classify_audio's (December 2026): decode the channel with
ffmpeg, pipe it through ltcdump, and accept it as LTC only if the decoded timecodes form a
running sequence at a plausible frame rate, not merely because some timecode-shaped strings
came out of ltcdump (which noise or music can produce).

Used by classify_audio, video_processing (-p auto) and remake_servicecopy_bags (-p auto).
Requires ffmpeg and ltcdump (ltc-tools).
"""
from __future__ import annotations

import logging
import re
import subprocess
from typing import List, Optional, Tuple

PROBE_DURATION = 240          # seconds of audio to decode
MATCH_THRESHOLD = 6           # at least this many valid timecodes ...
MIN_UNIQUE = 4                # ... with at least this many distinct values ...
MIN_MONOTONIC_RATIO = 0.6     # ... and this share of steps moving steadily forward (or backward)
FPS_CANDIDATES = (24, 25, 30)

Timecode = Tuple[int, int, int, int]  # (hours, minutes, seconds, frames)

_TC = re.compile(r'(?P<h>\d{2}):(?P<m>\d{2}):(?P<s>\d{2})[.:;](?P<f>\d{2})')
logger = logging.getLogger(__name__)


def score_timecodes(
    ltcdump_output: str,
    match_threshold: int = MATCH_THRESHOLD,
    min_unique: int = MIN_UNIQUE,
    min_monotonic_ratio: float = MIN_MONOTONIC_RATIO,
    fps_candidates: Tuple[int, ...] = FPS_CANDIDATES,
) -> Tuple[bool, Optional[int], float, List[Timecode]]:
    """Decide whether ltcdump's output is real LTC.

    Returns (is_ltc, best_fps, best_ratio, timecodes): for each candidate frame rate, the valid
    timecodes are converted to frame counts and scored by the share of consecutive steps that move
    forward (or backward, for reversed tape) by at most two seconds.
    """
    raw = [(int(m.group('h')), int(m.group('m')), int(m.group('s')), int(m.group('f')))
           for m in _TC.finditer(ltcdump_output)]
    if not raw:
        return False, None, 0.0, []

    def to_frames(h, m, s, f, fps):
        return (((h * 60) + m) * 60 + s) * fps + f

    # Deduplicate preserving order
    seen = set()
    ordered_unique = []
    for tc in raw:
        if tc not in seen:
            seen.add(tc)
            ordered_unique.append(tc)

    best_ratio = 0.0
    best_fps: Optional[int] = None
    best_valid_seq: List[Timecode] = []

    for fps in fps_candidates:
        valid = [(h, m, s, f) for (h, m, s, f) in ordered_unique
                 if m < 60 and s < 60 and f < fps]

        if len(valid) < match_threshold or len(set(valid)) < min_unique:
            continue

        frames = [to_frames(h, m, s, f, fps) for (h, m, s, f) in valid]
        if len(frames) < 2:
            continue

        deltas = [frames[i + 1] - frames[i] for i in range(len(frames) - 1)]
        max_jump = 2 * fps

        good_fwd = sum(1 for d in deltas if 0 < d <= max_jump)
        good_rev = sum(1 for d in deltas if -max_jump <= d < 0)
        ratio = max(good_fwd, good_rev) / len(deltas)

        # On a tie in ratio, prefer the rate under which more timecodes are valid: real 30 fps
        # LTC also scores 1.0 at 24 fps once frames 24-29 are dropped as "invalid".
        if ratio > 0 and (ratio, len(valid)) > (best_ratio, len(best_valid_seq)):
            best_ratio = ratio
            best_fps = fps
            best_valid_seq = valid

    if best_fps is not None and best_ratio >= min_monotonic_ratio and len(best_valid_seq) >= match_threshold:
        return True, best_fps, best_ratio, best_valid_seq

    return False, best_fps, best_ratio, best_valid_seq


def detect_ltc_in_channel(
    input_file,
    stream_index: int,
    channel_1based: int,
    probe_duration: float = PROBE_DURATION,
    start: float = 0,
    match_threshold: int = MATCH_THRESHOLD,
    min_unique: int = MIN_UNIQUE,
    min_monotonic_ratio: float = MIN_MONOTONIC_RATIO,
    fps_candidates: Tuple[int, ...] = FPS_CANDIDATES,
) -> Tuple[bool, Optional[int], float, List[Timecode]]:
    """Look for LTC in one channel (1-based) of one audio stream.

    Returns (is_ltc, best_fps, best_ratio, timecodes); see score_timecodes(). Any failure to run
    ffmpeg or ltcdump counts as "no LTC".
    """
    ch0 = channel_1based - 1
    pan_filter = f"pan=mono|c0=c{ch0}"

    ffmpeg_command = [
        "ffmpeg", "-hide_banner", "-nostats", "-loglevel", "error",
        "-ss", str(start),
        "-t", str(probe_duration),
        "-i", str(input_file),
        "-map", f"0:{stream_index}",
        "-af", pan_filter,
        "-ar", "48000", "-ac", "1",
        "-f", "wav", "pipe:1"
    ]
    ltcdump_command = ["ltcdump", "-"]

    try:
        # ffmpeg's stderr is discarded: an unread stderr pipe fills up and stalls the ffmpeg | ltcdump pipeline
        ffmpeg_proc = subprocess.Popen(ffmpeg_command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        ltcdump_proc = subprocess.Popen(
            ltcdump_command,
            stdin=ffmpeg_proc.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        if ffmpeg_proc.stdout:
            ffmpeg_proc.stdout.close()
        ltcdump_out, _ = ltcdump_proc.communicate()
        ffmpeg_proc.wait()
    except Exception as e:
        logger.debug(f"[LTC] Exception for {input_file} s{stream_index} ch{channel_1based}: {e}")
        return False, None, 0.0, []

    return score_timecodes(ltcdump_out, match_threshold, min_unique, min_monotonic_ratio, fps_candidates)
