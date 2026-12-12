"""Head color-bar and tone detection shared by trim_colorbars.py and video_processing.py.

Moved verbatim from the two scripts, which carried identical copies. Two behaviors are now
explicit parameters instead of module globals:

* min_bar_duration: trim_colorbars' --min-bar-duration (previously applied by overwriting the
  module-level MIN_BAR_DURATION that find_bar_end read at run time).
* detailed: trim_colorbars logs every scan stage; video_processing logs only the bar start.
"""
from __future__ import annotations

import json
import logging
import subprocess
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

LOG = logging.getLogger(__name__)


MAX_HEAD_SCAN = 300.0                # max seconds to inspect at head
MAX_BAR_START_TIME = 15.0            # do not start a head-bar run after this point
COARSE_SCAN_FPS = 2.0
REFINE_SCAN_FPS = 20.0
REFINE_WINDOW_PRE = 1.5              # seconds before coarse boundary to inspect again
REFINE_WINDOW_POST = 1.5             # seconds after coarse boundary to inspect again
MIN_BAR_DURATION = 1.0               # seconds of confirmed bars before trimming
NON_BAR_STREAK = 1.0                 # seconds of sustained non-bars required to end a run
TRIM_PADDING = 0.0                   # optional safety padding after detected boundary
ENTER_CONFIDENCE = 0.68              # average combined confidence to enter bars
KEEP_CONFIDENCE = 0.56               # per-frame threshold for "still in bars"
EXIT_CONFIDENCE = 0.35               # average confidence below this ends bars
POSITIVE_FRAME_CONFIDENCE = 0.60     # positive frame threshold for persistence logic
POSITIVE_FRACTION_TO_ENTER = 0.75    # fraction of positive frames needed to enter bars
NEGATIVE_FRACTION_TO_EXIT = 0.75     # fraction of low-confidence frames needed to exit bars
BLACK_LUMA_THRESHOLD = 12.0
WHITE_LUMA_THRESHOLD = 245.0
HARD_SEAM_MOTION = 20.0              # mean abs RGB diff [0..255] suggesting a cut / abrupt change
AUDIO_SAMPLE_RATE = 8000
TONE_WINDOW_SECONDS = 0.50           # FFT window per sampled frame
TONE_TARGET_LOW = 950.0
TONE_TARGET_HIGH = 1050.0
TONE_NEAR_LOW_1 = 800.0
TONE_NEAR_HIGH_1 = 940.0
TONE_NEAR_LOW_2 = 1060.0
TONE_NEAR_HIGH_2 = 1200.0
TONE_BROAD_LOW = 300.0
TONE_BROAD_HIGH = 3000.0
TONE_MIN_RMS = 0.0025
TONE_BOOST_WEIGHT = 0.22             # tone boosts confidence but never overrides visual failure


@dataclass
class FrameFeatures:
    time: float
    luma_mean: float
    sat_mean: float
    sat_spread: float
    structural_score: float
    color_score: float
    motion: float
    is_black: bool
    visual_confidence: float
    tone_confidence: float
    combined_confidence: float


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ffprobe_json(args: list[str]) -> dict:
    cmd = ["ffprobe", "-v", "error", "-print_format", "json"] + args
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe error: {result.stderr.strip()}")
    return json.loads(result.stdout)


def get_video_info(path: Path) -> dict:
    data = ffprobe_json(["-show_streams", "-select_streams", "v:0", str(path)])
    streams = data.get("streams", [])
    if not streams:
        raise ValueError(f"No video stream found in {path}")
    s = streams[0]

    fps_raw = s.get("avg_frame_rate") or s.get("r_frame_rate", "25/1")
    try:
        num, den = fps_raw.split("/")
        fps = float(num) / float(den)
    except Exception:
        fps = 25.0

    duration = float(s.get("duration", 0) or 0)
    if not duration:
        fmt = ffprobe_json(["-show_format", str(path)])
        duration = float(fmt.get("format", {}).get("duration", 0) or 0)

    audio_data = ffprobe_json(["-show_streams", "-select_streams", "a", str(path)])
    has_audio = len(audio_data.get("streams", [])) > 0

    return {
        "codec": s.get("codec_name", "").lower(),
        "width": int(s.get("width", 0)),
        "height": int(s.get("height", 0)),
        "fps": fps,
        "duration": duration,
        "stream_index": s.get("index", 0),
        "pix_fmt": s.get("pix_fmt", ""),
        "has_audio": has_audio,
    }


def iter_sampled_frames(
    path: Path,
    width: int,
    height: int,
    sample_rate: float,
    start_time: float,
    duration: float,
) -> Iterable[np.ndarray]:
    """Yield sampled RGB frames as HxWx3 uint8 arrays."""
    if duration <= 0:
        return

    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{start_time:.6f}",
        "-t", f"{duration:.6f}",
        "-i", str(path),
        "-an",
        "-vf", f"fps={sample_rate}",
        "-pix_fmt", "rgb24",
        "-f", "rawvideo",
        "-vsync", "0",
        "-",
    ]

    frame_size = width * height * 3
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdout is not None

    try:
        while True:
            chunk = process.stdout.read(frame_size)
            if not chunk:
                break
            if len(chunk) != frame_size:
                LOG.warning("Incomplete frame read; stopping frame iteration.")
                break
            frame = np.frombuffer(chunk, dtype=np.uint8).reshape((height, width, 3))
            yield frame
    finally:
        stderr_bytes = b""
        if process.stderr is not None:
            stderr_bytes = process.stderr.read()
        ret = process.wait()
        if ret != 0:
            stderr_text = stderr_bytes.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"ffmpeg frame decode failed: {stderr_text or f'return code {ret}'}")


def decode_audio_mono(
    path: Path,
    start_time: float,
    duration: float,
    sample_rate: int = AUDIO_SAMPLE_RATE,
) -> np.ndarray:
    """Decode audio to mono float32 PCM."""
    if duration <= 0:
        return np.empty(0, dtype=np.float32)

    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{start_time:.6f}",
        "-t", f"{duration:.6f}",
        "-i", str(path),
        "-vn",
        "-ac", "1",
        "-ar", str(sample_rate),
        "-f", "f32le",
        "-",
    ]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    if not result.stdout:
        return np.empty(0, dtype=np.float32)
    return np.frombuffer(result.stdout, dtype=np.float32)


def _saturation_from_rgb(frame: np.ndarray) -> np.ndarray:
    maxc = frame.max(axis=2).astype(np.float32)
    minc = frame.min(axis=2).astype(np.float32)
    return maxc - minc


def _luma_from_rgb(frame: np.ndarray) -> np.ndarray:
    frame_f = frame.astype(np.float32)
    return 0.2126 * frame_f[:, :, 0] + 0.7152 * frame_f[:, :, 1] + 0.0722 * frame_f[:, :, 2]


def compute_visual_features(frame: np.ndarray, prev_frame: Optional[np.ndarray]) -> tuple[float, float, float, float, float, bool, float]:
    """
    Returns:
        luma_mean, sat_mean, sat_spread, structural_score, color_score, is_black, motion
    """
    h, w, _ = frame.shape

    # Analyze a broad central/top region where bar structure is strongest and captions are less common.
    y0 = max(0, int(h * 0.08))
    y1 = min(h, int(h * 0.78))
    roi = frame[y0:y1, :, :]

    # Light downsample for speed; keeps enough structure for bars.
    roi = roi[::4, ::4, :]

    luma = _luma_from_rgb(roi)
    sat = _saturation_from_rgb(roi)

    luma_mean = float(luma.mean())
    sat_mean = float(sat.mean())
    sat_spread = float(np.percentile(sat, 95) - np.percentile(sat, 5))
    luma_p95 = float(np.percentile(luma, 95))

    is_black = luma_mean < BLACK_LUMA_THRESHOLD and luma_p95 < 25.0

    # Spatial bar structure: divide into strips and look for stable-but-distinct vertical bands.
    strip_count = 7
    strip_means = []
    strip_stds = []
    strip_width = max(1, roi.shape[1] // strip_count)
    for i in range(strip_count):
        xs = i * strip_width
        xe = roi.shape[1] if i == strip_count - 1 else min(roi.shape[1], (i + 1) * strip_width)
        strip = roi[:, xs:xe, :].astype(np.float32)
        if strip.size == 0:
            continue
        strip_means.append(strip.reshape(-1, 3).mean(axis=0))
        strip_stds.append(strip.reshape(-1, 3).std(axis=0))

    if len(strip_means) >= 2:
        strip_means_arr = np.stack(strip_means, axis=0)
        strip_stds_arr = np.stack(strip_stds, axis=0)
        adjacent_dists = np.linalg.norm(np.diff(strip_means_arr, axis=0), axis=1)
        distinct_score = clamp(float(np.median(adjacent_dists) - 22.0) / 60.0)
        alternating_score = clamp(float((adjacent_dists > 28.0).mean()))
        low_variance_score = clamp(1.0 - float(np.median(strip_stds_arr)) / 45.0)
        structural_score = clamp(
            0.45 * distinct_score +
            0.25 * alternating_score +
            0.30 * low_variance_score
        )
    else:
        structural_score = 0.0

    # Global colorfulness sanity checks.
    sat_mean_score = clamp((sat_mean - 18.0) / 60.0)
    sat_spread_score = clamp((sat_spread - 35.0) / 120.0)
    luma_mid_score = clamp(1.0 - abs(luma_mean - 128.0) / 150.0)
    color_score = clamp(
        0.35 * sat_mean_score +
        0.35 * sat_spread_score +
        0.30 * luma_mid_score
    )

    if prev_frame is None:
        motion = 0.0
    else:
        prev_small = prev_frame[y0:y1:4, ::4, :].astype(np.float32)
        curr_small = roi.astype(np.float32)
        motion = float(np.mean(np.abs(curr_small - prev_small)))

    return luma_mean, sat_mean, sat_spread, structural_score, color_score, is_black, motion


def compute_tone_confidence(audio: np.ndarray, sr: int, center_time: float, window_seconds: float = TONE_WINDOW_SECONDS) -> float:
    if audio.size == 0:
        return 0.0

    half = window_seconds / 2.0
    start = max(0, int((center_time - half) * sr))
    end = min(audio.shape[0], int((center_time + half) * sr))
    if end - start < max(256, int(0.1 * sr)):
        return 0.0

    segment = audio[start:end].astype(np.float32)
    rms = float(np.sqrt(np.mean(segment ** 2)))
    if rms < TONE_MIN_RMS:
        return 0.0

    segment = segment * np.hanning(segment.shape[0])
    spec = np.fft.rfft(segment)
    mag = np.abs(spec)
    freqs = np.fft.rfftfreq(segment.shape[0], d=1.0 / sr)

    def band_energy(lo: float, hi: float) -> float:
        mask = (freqs >= lo) & (freqs <= hi)
        if not np.any(mask):
            return 0.0
        return float(np.sum(mag[mask] ** 2))

    target = band_energy(TONE_TARGET_LOW, TONE_TARGET_HIGH)
    near = band_energy(TONE_NEAR_LOW_1, TONE_NEAR_HIGH_1) + band_energy(TONE_NEAR_LOW_2, TONE_NEAR_HIGH_2)
    broad = band_energy(TONE_BROAD_LOW, TONE_BROAD_HIGH)

    if target <= 0.0 or broad <= 0.0:
        return 0.0

    prominence = target / max(near, 1e-12)
    ratio = target / max(broad, 1e-12)

    prominence_score = clamp((prominence - 1.8) / 6.0)
    ratio_score = clamp((ratio - 0.08) / 0.35)
    rms_score = clamp((rms - TONE_MIN_RMS) / 0.05)

    return clamp(0.45 * prominence_score + 0.35 * ratio_score + 0.20 * rms_score)


def analyze_window(
    path: Path,
    info: dict,
    start_time: float,
    duration: float,
    sample_rate: float,
) -> list[FrameFeatures]:
    width = info["width"]
    height = info["height"]
    has_audio = info.get("has_audio", False)

    audio = np.empty(0, dtype=np.float32)
    if has_audio:
        try:
            audio = decode_audio_mono(path, start_time=start_time, duration=duration, sample_rate=AUDIO_SAMPLE_RATE)
        except Exception as exc:
            LOG.warning(f"  Audio analysis unavailable for this pass: {exc}")
            audio = np.empty(0, dtype=np.float32)

    frames: list[FrameFeatures] = []
    prev_frame: Optional[np.ndarray] = None

    for idx, frame in enumerate(iter_sampled_frames(path, width, height, sample_rate, start_time, duration)):
        t = start_time + (idx / sample_rate)
        luma_mean, sat_mean, sat_spread, structural_score, color_score, is_black, motion = compute_visual_features(frame, prev_frame)

        if is_black or luma_mean > WHITE_LUMA_THRESHOLD:
            visual_conf = 0.0
        else:
            visual_conf = clamp(
                0.60 * structural_score +
                0.25 * color_score +
                0.15 * clamp(1.0 - motion / 30.0)
            )

        tone_conf = compute_tone_confidence(audio, AUDIO_SAMPLE_RATE, center_time=t - start_time) if has_audio else 0.0
        combined_conf = clamp(visual_conf + (TONE_BOOST_WEIGHT * tone_conf))

        frames.append(
            FrameFeatures(
                time=t,
                luma_mean=luma_mean,
                sat_mean=sat_mean,
                sat_spread=sat_spread,
                structural_score=structural_score,
                color_score=color_score,
                motion=motion,
                is_black=is_black,
                visual_confidence=visual_conf,
                tone_confidence=tone_conf,
                combined_confidence=combined_conf,
            )
        )
        prev_frame = frame.copy()

    return frames


def _window_metrics(window: list[FrameFeatures]) -> tuple[float, float]:
    if not window:
        return 0.0, 0.0
    avg_conf = float(np.mean([f.combined_confidence for f in window]))
    positive_fraction = float(np.mean([1.0 if f.combined_confidence >= POSITIVE_FRAME_CONFIDENCE else 0.0 for f in window]))
    return avg_conf, positive_fraction


def _negative_fraction(window: list[FrameFeatures]) -> float:
    if not window:
        return 0.0
    return float(np.mean([1.0 if f.combined_confidence <= EXIT_CONFIDENCE else 0.0 for f in window]))


def find_bar_end(
    features: list[FrameFeatures],
    sample_rate: float,
    max_bar_start_time: float = MAX_BAR_START_TIME,
    assume_in_bars: bool = False,
    *,
    min_bar_duration: Optional[float] = None,
    detailed: bool = False,
) -> Optional[float]:
    if min_bar_duration is None:
        min_bar_duration = MIN_BAR_DURATION
    if not features:
        return None

    enter_len = max(2, int(round(sample_rate * max(0.75, min_bar_duration))))
    exit_len = max(2, int(round(sample_rate * max(0.75, NON_BAR_STREAK))))

    recent: deque[FrameFeatures] = deque(maxlen=max(enter_len, exit_len))
    in_bars = assume_in_bars
    bar_start: Optional[float] = features[0].time if assume_in_bars else None
    last_bar_time: Optional[float] = None

    if assume_in_bars:
        for f in features[:enter_len]:
            recent.append(f)
            if f.combined_confidence >= KEEP_CONFIDENCE:
                last_bar_time = f.time

    for f in features:
        recent.append(f)
        recent_list = list(recent)

        if not in_bars:
            if f.time > max_bar_start_time:
                break
            enter_window = recent_list[-enter_len:]
            avg_conf, positive_fraction = _window_metrics(enter_window)
            if len(enter_window) >= enter_len and avg_conf >= ENTER_CONFIDENCE and positive_fraction >= POSITIVE_FRACTION_TO_ENTER:
                in_bars = True
                first_positive = next((x.time for x in enter_window if x.combined_confidence >= POSITIVE_FRAME_CONFIDENCE), enter_window[0].time)
                bar_start = first_positive
                last_bar_time = max((x.time for x in enter_window if x.combined_confidence >= KEEP_CONFIDENCE), default=enter_window[-1].time)
                LOG.info(f"  Head bars detected starting at ~{bar_start:.2f}s")
                continue

        if in_bars:
            if f.combined_confidence >= KEEP_CONFIDENCE:
                last_bar_time = f.time

            # Abrupt seam detection: allow an abrupt transition to end bars,
            # but only if confidence collapses and motion is truly elevated.
            if (
                last_bar_time is not None and
                f.motion >= HARD_SEAM_MOTION and
                f.combined_confidence <= EXIT_CONFIDENCE and
                bar_start is not None and
                (last_bar_time - bar_start) >= min_bar_duration
            ):
                if detailed:
                    LOG.info(f"  Abrupt transition detected near {f.time:.2f}s; clamping bar end to {last_bar_time:.3f}s")
                return last_bar_time

            exit_window = recent_list[-exit_len:]
            avg_exit_conf = float(np.mean([x.combined_confidence for x in exit_window])) if exit_window else 0.0
            neg_fraction = _negative_fraction(exit_window)
            if (
                len(exit_window) >= exit_len and
                avg_exit_conf <= EXIT_CONFIDENCE and
                neg_fraction >= NEGATIVE_FRACTION_TO_EXIT and
                last_bar_time is not None and
                bar_start is not None and
                (last_bar_time - bar_start) >= min_bar_duration
            ):
                if detailed:
                    LOG.info(f"  End of head bars confirmed at {last_bar_time:.3f}s")
                return last_bar_time

    if in_bars and bar_start is not None and last_bar_time is not None and (last_bar_time - bar_start) >= min_bar_duration:
        if detailed:
            LOG.info(f"  Bars extend to scan limit / EOF. Using {last_bar_time:.3f}s")
        return last_bar_time

    return None


def detect_head_colorbars(
    path: Path,
    info: Optional[dict] = None,
    max_scan: float = MAX_HEAD_SCAN,
    *,
    min_bar_duration: Optional[float] = None,
    detailed: bool = False,
) -> Optional[float]:
    """Return the time where head color bars end, or None.

    detailed=True logs each scan stage (trim_colorbars); False logs only the bar start
    (video_processing). min_bar_duration defaults to MIN_BAR_DURATION.
    """
    if info is None:
        info = get_video_info(path)

    if info["duration"] <= 0:
        if detailed:
            LOG.warning("  Unable to determine duration; detection may be incomplete.")

    coarse_duration = min(max_scan, info["duration"] or max_scan)
    if detailed:
        LOG.info(f"  Coarse scan for head bars at {COARSE_SCAN_FPS:.1f} fps (up to {coarse_duration:.1f}s)...")
    coarse_features = analyze_window(path, info, start_time=0.0, duration=coarse_duration, sample_rate=COARSE_SCAN_FPS)
    coarse_end = find_bar_end(coarse_features, sample_rate=COARSE_SCAN_FPS, max_bar_start_time=MAX_BAR_START_TIME,
                              min_bar_duration=min_bar_duration, detailed=detailed)
    if coarse_end is None:
        if detailed:
            LOG.info("  No valid head color bars detected.")
        return None

    refine_start = max(0.0, coarse_end - REFINE_WINDOW_PRE)
    refine_stop = min(coarse_duration, coarse_end + REFINE_WINDOW_POST)
    refine_duration = max(0.0, refine_stop - refine_start)
    if refine_duration <= 0:
        return coarse_end

    if detailed:
        LOG.info(f"  Refining boundary at {REFINE_SCAN_FPS:.1f} fps from {refine_start:.2f}s to {refine_stop:.2f}s...")
    refine_features = analyze_window(path, info, start_time=refine_start, duration=refine_duration, sample_rate=REFINE_SCAN_FPS)
    refined_end = find_bar_end(refine_features, sample_rate=REFINE_SCAN_FPS, max_bar_start_time=refine_stop, assume_in_bars=True,
                               min_bar_duration=min_bar_duration, detailed=detailed)

    if refined_end is not None:
        return refined_end
    return coarse_end
