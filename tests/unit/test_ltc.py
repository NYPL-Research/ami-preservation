#!/usr/bin/env python3
"""Unit tests for ami_scripts/common/ltc.py's scoring (no ffmpeg or ltcdump needed).

    python3 tests/unit/test_ltc.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ami_scripts.common.ltc import score_timecodes  # noqa: E402


def dump(timecodes):
    """Text in ltcdump's output format for these (h, m, s, f) timecodes."""
    return '\n'.join(f'00000000   {h:02d}:{m:02d}:{s:02d}:{f:02d} |   0   0' for h, m, s, f in timecodes)


def running(fps, seconds=2, start_s=0):
    return [(1, 0, s, f) for s in range(start_s, start_s + seconds) for f in range(fps)]


def check(name, timecodes, expect_ltc, expect_fps=None):
    is_ltc, fps, ratio, _ = score_timecodes(dump(timecodes))
    # not LTC: no frame rate should be reported
    ok = is_ltc == expect_ltc and (fps == expect_fps if expect_ltc else fps is None)
    print(f"{'ok  ' if ok else 'FAIL'} {name}: is_ltc={is_ltc} fps={fps} ratio={ratio:.2f}")
    return ok


def main():
    results = [
        check('24 fps LTC', running(24), True, 24),
        check('25 fps LTC', running(25), True, 25),
        check('30 fps LTC', running(30), True, 30),
        check('30 fps LTC, reversed (tape played backwards)', running(30)[::-1], True, 30),
        check('random timecode-like strings', [(3, 17, 42, 5), (12, 1, 9, 20), (7, 55, 3, 11), (19, 30, 30, 2),
                                               (0, 4, 58, 27), (22, 13, 7, 14), (9, 9, 9, 9), (15, 41, 26, 0)], False),
        check('one timecode repeated (stuck)', [(1, 0, 0, 0)] * 10, False),
        check('too few frames to judge', [(1, 0, 0, f) for f in range(4)], False),
        check('nothing decoded', [], False),
    ]
    if not all(results):
        sys.exit(1)
    print(f'All {len(results)} LTC scoring checks passed.')


if __name__ == '__main__':
    main()
