# Characterization tests for ami_scripts

These tests pin down what every script does **today**, so a refactor can prove it changed
nothing it did not mean to change. They do not judge whether the behavior is right.

```bash
python3 tests/characterization/run.py check              # compare current behavior with the snapshots
python3 tests/characterization/run.py check -k video     # only snapshots whose name contains "video"
python3 tests/characterization/run.py record -k NAME     # re-record after an intended, reviewed change
```

* **Help snapshots** (`golden/help/`): `--help` output of every argparse script.
* **Scenario snapshots** (`golden/scenarios/`): each scenario builds small, deterministic test
  media (`fixtures.py`), runs a script as a real process, and records every external command
  (ffmpeg, mediainfo, rsync, …) with exact arguments, the exit code, output, and every file
  created, changed, or deleted. Scenarios live in `scenarios/`.

External tools run for real through recording shims (`harness.py`); network and hardware tools
(aws, makemkvcon, …) are recorded but never executed. Paths, dates, times, versions, and ffmpeg
progress lines are normalized so identical behavior always gives identical snapshots.

Requires the AMI toolchain (ffmpeg, mediainfo, mediaconch, sox, rawcooked, mkvmerge, bagit.py…).
