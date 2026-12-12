"""Characterization harness for ami_scripts.

Runs scripts exactly as staff do (as real processes), with a recording layer ("shims")
in front of every external tool. Each shim logs the tool name, its exact arguments, and
the working directory, then runs the real tool. A run produces a snapshot of:

  * every external command executed, in order;
  * the script's exit code, stdout, and stderr; and
  * every file the script created or changed, with sizes, and normalized contents for
    text outputs (JSON, CSV, TXT, XML, logs).

Snapshots are normalized (sandbox paths, dates, times, durations, versions) so that the
same behavior always produces the same snapshot. Comparing a snapshot taken before a
refactor step with one taken after shows exactly what changed.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GOLDEN = Path(__file__).resolve().parent / 'golden'

# External tools whose calls are recorded and then passed through to the real binary.
PASS_THROUGH_TOOLS = [
    'ffmpeg', 'ffprobe', 'mediainfo', 'mediaconch', 'sox', 'rawcooked', 'mkvmerge',
    'mkvextract', 'rsync', 'bagit.py', 'exiftool', 'qcli', 'tesseract', 'md5', 'md5sum',
    'dvpackager', 'dvrescue', 'whisper', 'mkvinfo', 'mkvpropedit', 'flac', 'metaflac', 'lame',
]
# Tools that must never really run in tests (network, hardware, destructive); their calls
# are recorded and they exit successfully without doing anything.
RECORD_ONLY_TOOLS = ['aws', 'makemkvcon', 'drutil', 'diskutil', 'hdiutil', 'ddrescue', 'open', 'say']

TEXT_SUFFIXES = {'.json', '.csv', '.txt', '.xml', '.log', '.md', '.html', '.srt', '.vtt', '.yaml', '.yml', '.tsv', '.framemd5', '.md5'}


def _shim_source(tool: str, real: str | None, log: Path) -> str:
    run = f'exec "{real}" "$@"' if real else 'exit 0'
    return f'''#!/bin/bash
{{ printf '%s' "{tool}"; for a in "$@"; do printf '\\x1f%s' "$a"; done; printf '\\x1e%s\\n' "$PWD"; }} >> "{log}"
{run}
'''


def make_shims(shim_dir: Path, log: Path) -> None:
    shim_dir.mkdir(parents=True, exist_ok=True)
    clean_path = os.environ['PATH']
    for tool in PASS_THROUGH_TOOLS + RECORD_ONLY_TOOLS:
        real = shutil.which(tool, path=clean_path) if tool in PASS_THROUGH_TOOLS else None
        if tool in PASS_THROUGH_TOOLS and not real:
            continue
        shim = shim_dir / tool
        shim.write_text(_shim_source(tool, real, log))
        shim.chmod(0o755)


# --- normalization -----------------------------------------------------------------

_PATTERNS = [
    (re.compile(r'\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?'), '<DATETIME>'),
    (re.compile(r'\b(speed|fps|elapsed|bitrate|time)=\s*[\d.:N/A-]+\S*'), r'\1=<N>'),
    (re.compile(r'\b\d{4}[-/:]\d{2}[-/:]\d{2}\b'), '<DATE>'),
    (re.compile(r'\b\d{8}[_-]?\d{6}\b'), '<STAMP>'),
    (re.compile(r'\b\d{1,2}:\d{2}:\d{2}(?:[.,]\d+)?\b'), '<TIME>'),
    (re.compile(r'\b\d+(?:\.\d+)? ?(?:seconds|secs|s)\b(?! *[A-Za-z])'), '<SECONDS>'),
    (re.compile(r'(?i)(version|ver\.?)\s*[:=]?\s*v?\d+(?:\.\d+)+\S*'), r'\1 <VERSION>'),
    (re.compile(r'0x[0-9a-f]{6,}'), '<ADDR>'),
]


class Normalizer:
    def __init__(self, sandbox: Path):
        self.replacements = [(str(sandbox.resolve()), '<SANDBOX>'), (str(sandbox), '<SANDBOX>'),
                             (str(REPO), '<REPO>'), (str(Path.home()), '<HOME>'),
                             (tempfile.gettempdir(), '<TMP>')]

    def text(self, value: str) -> str:
        # Progress meters rewrite one line with carriage returns; how many updates appear
        # depends on machine speed, so keep only the final state of each line.
        value = '\n'.join(line.split('\r')[-1] for line in value.split('\n'))
        # Progress lines snapshot an encode in flight (frame counts depend on timing).
        value = re.sub(r'(?m)^\s*(?:frame|size)=.*$', '<PROGRESS>', value)
        for old, new in self.replacements:
            value = value.replace(old, new)
        for pattern, repl in _PATTERNS:
            value = pattern.sub(repl, value)
        return value


# --- running a script --------------------------------------------------------------

def run_script(module: str, args: list[str], sandbox: Path, *, stdin: str | None = None,
               env: dict | None = None, timeout: int = 600) -> dict:
    """Run `python -m ami_scripts.<module> <args>` inside `sandbox` with tool recording."""
    sandbox.mkdir(parents=True, exist_ok=True)
    work = sandbox.parent / f'.{sandbox.name}-harness'
    if work.exists():
        shutil.rmtree(work)
    log = work / 'commands.log'
    make_shims(work / 'shims', log)
    log.touch()
    before = _tree(sandbox)
    run_env = dict(os.environ)
    run_env.update(env or {})
    run_env['PATH'] = f"{work / 'shims'}{os.pathsep}{os.environ['PATH']}"
    run_env['PYTHONPATH'] = str(REPO)
    run_env['PYTHONHASHSEED'] = '0'
    run_env.setdefault('TZ', 'America/New_York')
    proc = subprocess.run([sys.executable, '-m', f'ami_scripts.{module}', *args], cwd=sandbox,
                          env=run_env, input=stdin, capture_output=True, text=True, timeout=timeout)
    norm = Normalizer(sandbox)
    commands = []
    for line in log.read_text(errors='replace').splitlines():
        if not line:
            continue
        argv_part, _, cwd = line.partition('\x1e')
        argv = argv_part.split('\x1f')
        commands.append({'argv': [norm.text(a) for a in argv], 'cwd': norm.text(cwd)})
    after = _tree(sandbox)
    files = {}
    for rel, (size, digest) in sorted(after.items()):
        if before.get(rel) == (size, digest):
            continue
        path = sandbox / rel
        entry = {'size': size, 'status': 'changed' if rel in before else 'created'}
        if path.suffix.lower() in TEXT_SUFFIXES and size < 2_000_000:
            entry['content'] = norm.text(path.read_text(errors='replace'))
        files[norm.text(rel)] = entry
    deleted = sorted(norm.text(rel) for rel in before if rel not in after)
    shutil.rmtree(work)
    return {
        'module': module,
        'args': [norm.text(a) for a in args],
        'exit_code': proc.returncode,
        'stdout': norm.text(proc.stdout),
        'stderr': norm.text(_strip_tracebacks_of_paths(proc.stderr)),
        'commands': commands,
        'files_written': files,
        'files_deleted': deleted,
    }


def _strip_tracebacks_of_paths(text: str) -> str:
    return re.sub(r'File "[^"]*/(ami_scripts/[^"]+)", line \d+', r'File "\1", line <N>', text)


def _tree(root: Path) -> dict:
    out = {}
    for path in sorted(root.rglob('*')):
        if path.is_file() and '-harness' not in path.parts[len(root.parts) - 1]:
            data = path.read_bytes()
            out[str(path.relative_to(root))] = (len(data), hashlib.md5(data).hexdigest())
    return out


# --- golden files ------------------------------------------------------------------

def save(snapshot: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot, indent=2, sort_keys=True, ensure_ascii=False) + '\n')


def diff(expected: dict, actual: dict) -> list[str]:
    """Readable differences between two snapshots (empty list means identical)."""
    out = []
    for key in ('exit_code', 'files_deleted'):
        if expected.get(key) != actual.get(key):
            out.append(f'{key} differs: expected {expected.get(key)!r}, actual {actual.get(key)!r}')
    for key in ('stdout', 'stderr'):
        e_lines, a_lines = (expected.get(key) or '').splitlines(), (actual.get(key) or '').splitlines()
        if e_lines != a_lines:
            i = next((n for n, (x, y) in enumerate(zip(e_lines, a_lines)) if x != y), min(len(e_lines), len(a_lines)))
            out.append(f'{key} differs at line {i + 1} ({len(e_lines)} vs {len(a_lines)} lines):\n'
                       f'  expected: {e_lines[i] if i < len(e_lines) else "(end)"!r}\n'
                       f'  actual:   {a_lines[i] if i < len(a_lines) else "(end)"!r}')
    exp_cmds, act_cmds = expected.get('commands', []), actual.get('commands', [])
    if exp_cmds != act_cmds:
        out.append(f'external commands differ ({len(exp_cmds)} expected, {len(act_cmds)} actual):')
        for i in range(max(len(exp_cmds), len(act_cmds))):
            e = exp_cmds[i] if i < len(exp_cmds) else None
            a = act_cmds[i] if i < len(act_cmds) else None
            if e != a:
                out.append(f'  #{i + 1}\n    expected: {" ".join(e["argv"]) if e else "(none)"}\n    actual:   {" ".join(a["argv"]) if a else "(none)"}')
    exp_files, act_files = expected.get('files_written', {}), actual.get('files_written', {})
    for name in sorted(set(exp_files) | set(act_files)):
        e, a = exp_files.get(name), act_files.get(name)
        if e != a:
            if e is None or a is None:
                out.append(f'file {name}: {"missing" if a is None else "unexpected"}')
            elif e.get('content') != a.get('content'):
                out.append(f'file {name}: content differs')
            else:
                out.append(f'file {name}: size {e.get("size")} -> {a.get("size")}')
    return out
