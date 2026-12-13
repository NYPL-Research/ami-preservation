#!/usr/bin/env python3
"""Record or check characterization snapshots for ami_scripts.

    python3 tests/characterization/run.py record            # take golden snapshots
    python3 tests/characterization/run.py check             # compare current behavior with them
    python3 tests/characterization/run.py check -k video    # only scenarios whose name contains "video"

Help snapshots cover every argparse script. Scenario snapshots run scripts on generated
test media inside a throwaway sandbox (see scenarios/).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
import fixtures  # noqa: E402,F401  (scenarios import it by name)

SCRIPTS = HERE.parents[1] / 'ami_scripts'
# Never executed in the real environment, even with -h: they act on Trello or the DVD drive when run.
# Their -h is checked in the in-process harness instead (scenarios_inprocess/safe_help.py),
# where credentials are fake and the network is blocked.
NO_HELP = {'dvd_iso_rip', 'trello_card_creator', 'trello_list_ids', 'trello_mdr_aggregator', 'trello_qcqueue_mover'}


def help_modules() -> list[str]:
    return sorted(p.stem for p in SCRIPTS.glob('*.py') if p.stem not in NO_HELP | {'__init__'})


def help_snapshot(module: str, sandbox_root: Path) -> dict:
    snap = harness.run_script(module, ['-h'], sandbox_root / module, timeout=120)
    return {k: snap[k] for k in ('exit_code', 'stdout', 'stderr', 'commands', 'files_written')}


def load_scenarios(keyword: str | None):
    for path in sorted(p for p in (HERE / 'scenarios').glob('*.py') if not p.name.startswith('_')):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for scenario in mod.SCENARIOS:
            if not keyword or keyword in scenario['name']:
                yield scenario


def run_scenario(scenario: dict, root: Path) -> dict:
    sandbox = root / scenario['name']
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True)
    scenario['setup'](sandbox)
    env = scenario.get('env')
    if callable(env):
        env = env(sandbox)
    fake_tools = scenario.get('fake_tools')
    if callable(fake_tools):
        fake_tools = fake_tools(sandbox)
    return harness.run_script(scenario['module'], scenario['args'](sandbox), sandbox,
                              stdin=scenario.get('stdin'), env=env, timeout=scenario.get('timeout', 600),
                              fake_tools=fake_tools, unordered_commands=scenario.get('unordered_commands', False),
                              extra_patterns=scenario.get('extra_patterns', ()),
                              size_insensitive=scenario.get('size_insensitive', ()))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=['record', 'check'])
    parser.add_argument('-k', '--keyword', help='Only scenarios (and help snapshots) whose name contains this text')
    parser.add_argument('--skip-help', action='store_true')
    parser.add_argument('--help-only', action='store_true',
                        help='Only the --help snapshots (no media scenarios; needs no external tools)')
    args = parser.parse_args()

    failures = 0
    with tempfile.TemporaryDirectory(prefix='amichar-') as tmp:
        root = Path(tmp).resolve()  # macOS: /var -> /private/var
        if not args.skip_help:
            for module in help_modules():
                if args.keyword and args.keyword not in module:
                    continue
                golden = harness.GOLDEN / 'help' / f'{module}.json'
                snap = help_snapshot(module, root / 'help')
                if args.mode == 'record':
                    harness.save(snap, golden)
                else:
                    expected = json.loads(golden.read_text()) if golden.exists() else None
                    problems = ['no golden snapshot'] if expected is None else harness.diff(expected, snap)
                    if problems:
                        failures += 1
                        print(f'HELP {module}: CHANGED\n  ' + '\n  '.join(problems))
        for scenario in ([] if args.help_only else load_scenarios(args.keyword)):
            golden = harness.GOLDEN / 'scenarios' / f"{scenario['name']}.json"
            snap = run_scenario(scenario, root / 'scenarios')
            if args.mode == 'record':
                harness.save(snap, golden)
                print(f"recorded {scenario['name']}: exit {snap['exit_code']}, "
                      f"{len(snap['commands'])} commands, {len(snap['files_written'])} files")
            else:
                expected = json.loads(golden.read_text()) if golden.exists() else None
                problems = ['no golden snapshot'] if expected is None else harness.diff(expected, snap)
                print(f"{'OK     ' if not problems else 'CHANGED'} {scenario['name']}")
                if problems:
                    failures += 1
                    print('  ' + '\n  '.join(problems))
    if args.mode == 'check':
        print(f'\n{failures} snapshot(s) changed' if failures else '\nAll snapshots match.')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
