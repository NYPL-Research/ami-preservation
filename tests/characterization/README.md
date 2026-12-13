# Characterization tests for ami_scripts

These tests pin down what every script does **today**, so a refactor can prove it changed
nothing it did not mean to change. They do not judge whether the behavior is right.

```bash
python3 tests/characterization/run.py check              # compare current behavior with the snapshots
python3 tests/characterization/run.py check -k video     # only snapshots whose name contains "video"
python3 tests/characterization/run.py record -k NAME     # re-record after an intended, reviewed change
AMICHAR_RUN_AS_FILE=1 python3 tests/characterization/run.py check   # run scripts as plain files (python3 x.py)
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

## Service scripts (in-process snapshots)

Scripts that talk to FileMaker (JDBC and Data API), S3, Trello, SCSB, Preservica, or the NYPL
Platform are covered by a second, in-process harness:

```bash
python3 tests/characterization/run_inprocess.py check              # all service-script snapshots
python3 tests/characterization/run_inprocess.py check -k trello    # only names containing "trello"
python3 tests/characterization/run_inprocess.py record -k NAME     # re-record after a reviewed change
```

Each scenario (`scenarios_inprocess/<script>.py`) runs in a fresh child Python process with a
scrubbed environment (fake credentials only; HOME is the sandbox) and recording fakes from
`fakes.py` installed before the script is imported: jaydebeapi, fmrest, boto3 and py-trello are
replaced, `requests` is answered at the transport level, subprocess calls from ami_scripts are
recorded and never executed, and sockets are blocked as a backstop. Snapshots
(`golden/inprocess/`) hold exit code, output, every recorded service call, and every file
written (.xlsx as cell values, .pdf as page count). The clock is frozen at 2025-03-14 10:30.

## Continuous integration

`.github/workflows/tests.yml` runs on every pull request (and push to main) that touches
`ami_scripts/`, `tests/` or `pyproject.toml`, on macOS with Python 3.10:

```bash
python -m pip install -c tests/characterization/constraints.txt .
for t in tests/unit/test_*.py; do python "$t"; done            # unit tests (tests/unit/)
python tests/characterization/run.py check --help-only      # every script's --help
python tests/characterization/run_inprocess.py check        # service scripts against fakes
```

Neither step needs media tools or credentials. The media scenarios are **not** run in CI: their
output files' checksums depend on the exact ffmpeg / x264 / RAWcooked builds, so run them
locally before merging a change to a media script:

```bash
python3 tests/characterization/run.py check
```

`constraints.txt` pins the Python packages to the versions the snapshots were recorded with.
After upgrading packages locally, re-run the checks, re-record any snapshot that changes only
because of the upgrade, and regenerate `constraints.txt` from the new versions.

Python warnings (e.g. matplotlib's) are left out of the compared output: their wording depends on
library versions, fonts and the graphics backend, not on what the script does.
