#!/usr/bin/env python3
"""Record or check in-process characterization snapshots (scripts that use service libraries).

    python3 tests/characterization/run_inprocess.py record              # take golden snapshots
    python3 tests/characterization/run_inprocess.py check               # compare current behavior
    python3 tests/characterization/run_inprocess.py check -k trello     # only names containing "trello"
    python3 tests/characterization/run_inprocess.py list                # list scenario names

Scenarios live in scenarios_inprocess/; goldens in golden/inprocess/<name>.json. Every
FileMaker (JDBC + Data API), S3, HTTP (Trello, SCSB, Preservica, Platform), and subprocess
interaction is faked and recorded; no real service is ever contacted (see inprocess.py).
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
import inprocess  # noqa: E402

GOLDEN = harness.GOLDEN / 'inprocess'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=['record', 'check', 'list'])
    parser.add_argument('-k', '--keyword', help='Only scenarios whose name contains this text')
    parser.add_argument('-j', '--jobs', type=int, default=4, help='Scenarios to run in parallel (default 4)')
    args = parser.parse_args()

    scenarios = list(inprocess.load_all(args.keyword))
    if args.mode == 'list':
        for _, scenario in scenarios:
            print(scenario['name'])
        return 0
    if not scenarios:
        print('No scenarios match.')
        return 1

    inprocess.warm_matplotlib()
    failures = 0
    with tempfile.TemporaryDirectory(prefix='amichar-inproc-') as tmp:
        root = Path(tmp)
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            futures = [(s, pool.submit(inprocess.run_scenario, path, s, root)) for path, s in scenarios]
            for scenario, future in futures:
                name = scenario['name']
                golden = GOLDEN / f'{name}.json'
                try:
                    snap = future.result()
                except Exception as e:  # noqa: BLE001
                    failures += 1
                    print(f'ERROR   {name}: harness failure: {e!r}')
                    continue
                if args.mode == 'record':
                    harness.save(snap, golden)
                    print(f"recorded {name}: exit {snap['exit_code']}, {len(snap['calls'])} calls, "
                          f"{len(snap['files_written'])} files")
                    continue
                expected = json.loads(golden.read_text()) if golden.exists() else None
                problems = ['no golden snapshot'] if expected is None else inprocess.diff(expected, snap)
                print(f"{'OK     ' if not problems else 'CHANGED'} {name}")
                if problems:
                    failures += 1
                    print('  ' + '\n  '.join(problems))
    if args.mode == 'check':
        print(f'\n{failures} snapshot(s) changed' if failures else f'\nAll {len(scenarios)} snapshots match.')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
