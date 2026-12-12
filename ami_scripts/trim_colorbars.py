#!/usr/bin/env python3
"""
trim_colorbars.py

Detects color bars at the beginning of video files and trims them using FFmpeg.
Supports FFV1/MKV, ProRes/MOV, H.264/MP4 (and more).

Major improvements over the earlier version:
- Separates video and audio analysis so timestamps cannot drift between mixed metadata streams.
- Uses a structural bar detector (multi-strip spatial layout), not just global frame statistics.
- Uses a persistence-based state machine to avoid one-frame false starts / false ends.
- Uses a coarse-to-fine scan: cheap global search, then a high-FPS local refinement.
- Fixes --exact-trim so it actually performs an exact decode/re-encode path.
- Treats 1 kHz tone as a confidence boost, not as an override.

Dependencies:
- FFmpeg / FFprobe in PATH
- numpy

Usage:
    python trim_heads.py -i input.mp4
    python trim_heads.py -i /path/to/video/directory
    python trim_heads.py -i input.mp4 --output-dir /path/to/output
    python trim_heads.py -i input.mp4 --dry-run
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import os
import subprocess
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common.colorbars import (
    detect_head_colorbars,
    ffprobe_json,
    get_video_info,
)

# ---------------------------------------------------------------------------
# Configuration / tunables
# ---------------------------------------------------------------------------

SUPPORTED_EXTENSIONS = {".mkv", ".mov", ".mp4", ".mxf", ".avi", ".m4v"}

# Detection tunables live in ami_scripts/common/colorbars.py. These three are this script's
# command-line defaults (--max-head-scan, --min-bar-duration, --trim-padding).
MAX_HEAD_SCAN = 300.0                # max seconds to inspect at head
MIN_BAR_DURATION = 1.0               # seconds of confirmed bars before trimming
TRIM_PADDING = 0.0                   # optional safety padding after detected boundary

# When trimming predictive codecs in stream-copy mode, snap to first keyframe at/after boundary
KEYFRAME_SNAP_WINDOW = 10.0

PREDICTIVE_CODECS = {"h264", "hevc", "h265", "mpeg4", "mpeg2video", "mpeg1video", "vp8", "vp9", "av1"}
INTRA_CODECS = {"ffv1", "prores", "prores_ks", "v210", "rawvideo", "mjpeg", "dnxhd", "dnxhr"}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data containers
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# FFprobe helpers
# ---------------------------------------------------------------------------


def get_keyframe_timestamps(path: Path, target_time: float) -> list[float]:
    search_start = max(0.0, target_time - KEYFRAME_SNAP_WINDOW)
    search_end = target_time + KEYFRAME_SNAP_WINDOW
    data = ffprobe_json([
        "-select_streams", "v:0",
        "-show_frames",
        "-skip_frame", "nokey",
        "-read_intervals", f"{search_start}%{search_end}",
        "-show_entries", "frame=best_effort_timestamp_time",
        str(path),
    ])
    frames = data.get("frames", [])
    timestamps: list[float] = []
    for f in frames:
        t = f.get("best_effort_timestamp_time")
        if t and t != "N/A":
            try:
                timestamps.append(float(t))
            except ValueError:
                pass
    return sorted(timestamps)


def snap_to_keyframe(ts: float, keyframes: list[float], mode: str = "after") -> float:
    if not keyframes:
        return ts
    if mode == "after":
        candidates = [k for k in keyframes if k >= ts]
        return candidates[0] if candidates else keyframes[-1]
    candidates = [k for k in keyframes if k <= ts]
    return candidates[-1] if candidates else keyframes[0]


# ---------------------------------------------------------------------------
# Raw decode helpers
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Visual feature extraction
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Audio tone analysis
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Combined analysis
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Bar boundary logic
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Detection orchestration
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Trimming
# ---------------------------------------------------------------------------


def build_reencode_video_args(codec: str, pix_fmt: str) -> list[str]:
    codec = (codec or "").lower()
    pix_fmt = (pix_fmt or "").lower()

    if codec in {"h264", "avc1", "hevc", "h265", "mpeg4", "mpeg2video", "mpeg1video", "vp8", "vp9", "av1"}:
        args = ["-c:v", "libx264", "-crf", "18", "-preset", "medium"]
        if pix_fmt:
            args += ["-pix_fmt", pix_fmt]
        return args

    if codec == "ffv1":
        args = ["-c:v", "ffv1", "-level", "3", "-g", "1"]
        if pix_fmt:
            args += ["-pix_fmt", pix_fmt]
        return args

    if codec in {"prores", "prores_ks"}:
        # Rough profile preservation. This is intentionally conservative.
        profile = "3"  # hq
        if "4444" in pix_fmt:
            profile = "4"
        elif "422p10" in pix_fmt:
            profile = "3"
        elif "422" in pix_fmt:
            profile = "2"
        args = ["-c:v", "prores_ks", "-profile:v", profile]
        if pix_fmt:
            args += ["-pix_fmt", pix_fmt]
        return args

    # Conservative fallback for exact trims when the source codec is unusual.
    args = ["-c:v", "ffv1", "-level", "3", "-g", "1"]
    if pix_fmt:
        args += ["-pix_fmt", pix_fmt]
    return args


def build_ffmpeg_trim_cmd(
    input_path: Path,
    output_path: Path,
    start: float,
    info: dict,
    use_stream_copy: bool,
) -> list[str]:
    codec = info["codec"]
    pix_fmt = info.get("pix_fmt", "")

    if use_stream_copy:
        # Fast/keyframe-aligned trim.
        cmd = [
            "ffmpeg", "-v", "warning", "-stats",
            "-ss", f"{start:.6f}",
            "-i", str(input_path),
            "-map", "0:v",
            "-map", "0:a?",
            "-map", "-0:d?",
            "-c", "copy",
            "-avoid_negative_ts", "make_zero",
            "-write_tmcd", "0",
            "-metadata", "timecode=",
            "-metadata:s:v", "timecode=",
            "-y", str(output_path),
        ]
        return cmd

    # Exact trim: seek after input and decode/re-encode video.
    cmd = [
        "ffmpeg", "-v", "warning", "-stats",
        "-i", str(input_path),
        "-ss", f"{start:.6f}",
        "-map", "0:v",
        "-map", "0:a?",
        "-map", "-0:d?",
    ]
    cmd += build_reencode_video_args(codec, pix_fmt)
    cmd += [
        "-c:a", "copy",
        "-avoid_negative_ts", "make_zero",
        "-write_tmcd", "0",
        "-metadata", "timecode=",
        "-metadata:s:v", "timecode=",
        "-y", str(output_path),
    ]
    return cmd


def trim_file(
    input_path: Path,
    output_path: Path,
    start: float,
    info: dict,
    exact_trim: bool = False,
    dry_run: bool = False,
) -> bool:
    codec = info["codec"]
    is_predictive = codec in PREDICTIVE_CODECS
    use_stream_copy = not exact_trim

    if use_stream_copy and is_predictive:
        log.info(f"  Codec '{codec}' is predictive — finding first keyframe at/after boundary...")
        keyframes = get_keyframe_timestamps(input_path, start)
        if keyframes:
            snapped_start = snap_to_keyframe(start, keyframes, mode="after")
            log.info(f"  Keyframe-snapped start: {start:.3f}s → {snapped_start:.3f}s")
            start = snapped_start
        else:
            log.warning("  No keyframes found in window; using requested start timestamp")

    cmd = build_ffmpeg_trim_cmd(
        input_path=input_path,
        output_path=output_path,
        start=start,
        info=info,
        use_stream_copy=use_stream_copy,
    )

    log.info(f"  Output: {output_path}")
    if dry_run:
        log.info(f"  [DRY RUN] Would run: {' '.join(cmd)}")
        return True

    log.info(f"  Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False, text=True)
    if result.returncode != 0:
        log.error(f"  FFmpeg failed with code {result.returncode}")
        return False

    log.info(f"  ✓ Trimmed successfully → {output_path.name}")
    return True


# ---------------------------------------------------------------------------
# File discovery & output path
# ---------------------------------------------------------------------------


def find_video_files(path: Path) -> list[Path]:
    if path.is_file():
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            return [path]
        log.warning(f"File {path} has unsupported extension, attempting anyway")
        return [path]

    if path.is_dir():
        files: list[Path] = []
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(path.glob(f"*{ext}"))
            files.extend(path.glob(f"*{ext.upper()}"))
        files = sorted(set(files))
        log.info(f"Found {len(files)} video file(s) in {path}")
        return files

    raise FileNotFoundError(f"Path not found: {path}")


def make_output_path(input_path: Path, output_dir: Optional[Path], suffix: str = "_trimmed") -> Path:
    stem = input_path.stem + suffix
    ext = input_path.suffix
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir / (stem + ext)
    return input_path.parent / (stem + ext)


# ---------------------------------------------------------------------------
# Main processing
# ---------------------------------------------------------------------------


def process_file(input_path: Path, output_dir: Optional[Path], exact_trim: bool, dry_run: bool) -> bool:
    log.info(f"\n{'=' * 60}")
    log.info(f"Processing: {input_path.name}")

    try:
        info = get_video_info(input_path)
    except Exception as exc:
        log.error(f"  Could not probe {input_path.name}: {exc}")
        return False

    log.info(
        f"  Codec: {info['codec']}  |  {info['width']}×{info['height']}  |  "
        f"{info['fps']:.3f}fps  |  {info['duration']:.2f}s  |  Audio: {info.get('has_audio', False)}"
    )

    try:
        content_start = detect_head_colorbars(input_path, info, min_bar_duration=MIN_BAR_DURATION, detailed=True)
    except Exception as exc:
        log.error(f"  Detection failed for {input_path.name}: {exc}")
        return False

    if content_start is None or content_start <= 0.0:
        log.info(f"  → No trimming needed for {input_path.name}")
        return True

    if TRIM_PADDING > 0.0:
        log.info(f"  Applying {TRIM_PADDING:.2f}s padding for dirty transition.")
        content_start += TRIM_PADDING

    output_path = make_output_path(input_path, output_dir)
    return trim_file(
        input_path=input_path,
        output_path=output_path,
        start=content_start,
        info=info,
        exact_trim=exact_trim,
        dry_run=dry_run,
    )


def main() -> None:
    global MAX_HEAD_SCAN, MIN_BAR_DURATION, TRIM_PADDING

    parser = argparse.ArgumentParser(
        description="Detect and trim head color bars from video files using FFmpeg.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("-i", "--input", type=Path, required=True, help="Input video file or directory of video files")
    parser.add_argument("--output-dir", "-o", type=Path, default=None, help="Directory to write trimmed files")
    parser.add_argument("--exact-trim", action="store_true", help="Decode/re-encode video for an exact cut instead of stream-copying")
    parser.add_argument("--dry-run", "-n", action="store_true", help="Detect bars and report trims without writing files")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable debug logging")
    parser.add_argument("--max-head-scan", type=float, default=MAX_HEAD_SCAN, help=f"Max seconds to search for the end of head bars (default: {MAX_HEAD_SCAN})")
    parser.add_argument("--min-bar-duration", type=float, default=MIN_BAR_DURATION, help=f"Minimum seconds of bars to trigger trimming (default: {MIN_BAR_DURATION})")
    parser.add_argument("--trim-padding", type=float, default=TRIM_PADDING, help=f"Extra seconds to trim after the detected end of bars (default: {TRIM_PADDING})")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    MAX_HEAD_SCAN = args.max_head_scan
    MIN_BAR_DURATION = args.min_bar_duration
    TRIM_PADDING = args.trim_padding

    for tool in ("ffmpeg", "ffprobe"):
        try:
            subprocess.run([tool, "-version"], capture_output=True, check=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            log.error(f"'{tool}' not found. Please install FFmpeg.")
            sys.exit(1)

    try:
        video_files = find_video_files(args.input)
    except FileNotFoundError as exc:
        log.error(str(exc))
        sys.exit(1)

    if not video_files:
        log.warning("No supported video files found.")
        sys.exit(0)

    results: list[tuple[Path, bool]] = []
    for vf in video_files:
        ok = process_file(vf, args.output_dir, args.exact_trim, args.dry_run)
        results.append((vf, ok))

    log.info(f"\n{'=' * 60}")
    log.info(f"Summary: {sum(1 for _, ok in results if ok)}/{len(results)} file(s) processed successfully")
    failed = [vf for vf, ok in results if not ok]
    if failed:
        log.warning("Failed files:")
        for vf in failed:
            log.warning(f"  {vf}")
        sys.exit(1)


if __name__ == "__main__":
    main()
