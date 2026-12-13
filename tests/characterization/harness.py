"""Characterization harness for ami_scripts.

Runs scripts exactly as staff do (as real processes), with a recording layer ("shims")
in front of every external tool. Each shim logs the tool name, its exact arguments, and
the working directory, then runs the real tool. A run produces a snapshot of:

  * every external command executed, in order;
  * the script's exit code, stdout, and stderr; and
  * every file the script created, changed, or deleted, with sizes, and normalized
    contents for text outputs (JSON, CSV, TXT, XML, manifests, logs).

Normalization makes identical behavior give identical snapshots:
  * everywhere: sandbox/repo/home paths, dates and date-times, random temp names
    (tmpXXXXXXXX), and file-name time stamps;
  * console output only: clock times, durations in seconds, tool versions, ffmpeg and
    RAWcooked progress meters, and transfer rates. File contents and command arguments keep
    their real values (durations in a CSV, filter graphs like fps=29.97, "version 2.0").
  * BagIt manifests: the checksum of any listed file whose content contains a date is
    replaced by <DATE-DEPENDENT>, since that file legitimately changes from day to day; so is a
    tagmanifest's checksum of a manifest that lists such files.
"""
from __future__ import annotations

import fnmatch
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
    'mkvextract', 'mkvinfo', 'mkvpropedit', 'rsync', 'bagit.py', 'exiftool', 'qcli', 'tesseract',
    'md5', 'md5sum', 'dvpackager', 'dvrescue', 'whisper', 'flac', 'metaflac', 'lame', 'ltcdump',
    'shntool', 'shnsplit', 'ajv', '7z', 'isolyzer', 'dvdauthor', 'spumux', 'mkisofs', 'genisoimage',
    'xorriso', 'vobsub-to-srt', 'subtile-ocr', 'cat',
]
# Tools that must never really run in tests (network, hardware, GUI, process control):
# their calls are recorded and they exit successfully without doing anything.
RECORD_ONLY_TOOLS = ['aws', 'makemkvcon', 'drutil', 'diskutil', 'hdiutil', 'ddrescue', 'open', 'say',
                     'pkill', 'killall', 'mpv', 'ffplay']

TEXT_SUFFIXES = {'.json', '.csv', '.txt', '.xml', '.log', '.md', '.html', '.srt', '.vtt', '.yaml', '.yml',
                 '.tsv', '.framemd5', '.md5', '.cue', '.idx'}
MANIFEST_RE = re.compile(r'(?:^|/)(?:tag)?manifest-(?:md5|sha\d+)\.txt$')


def _shim_source(tool: str, real: str | None, log: Path, fake_body: str | None = None) -> str:
    if fake_body is not None:
        run = fake_body
    else:
        run = f'exec "{real}" "$@"' if real else 'exit 0'
    return f'''#!/bin/bash
{{ printf '%s' "{tool}"; for a in "$@"; do printf '\\x1f%s' "$a"; done; printf '\\x1e%s\\n' "$PWD"; }} >> "{log}"
{run}
'''


def make_shims(shim_dir: Path, log: Path, fake_tools: dict | None = None) -> None:
    shim_dir.mkdir(parents=True, exist_ok=True)
    clean_path = os.environ['PATH']
    fake_tools = fake_tools or {}
    for tool in dict.fromkeys(PASS_THROUGH_TOOLS + RECORD_ONLY_TOOLS + list(fake_tools)):
        real = shutil.which(tool, path=clean_path) if tool in PASS_THROUGH_TOOLS else None
        if tool in PASS_THROUGH_TOOLS and not real and tool not in fake_tools:
            continue
        shim = shim_dir / tool
        shim.write_text(_shim_source(tool, real, log, fake_tools.get(tool)))
        shim.chmod(0o755)


# --- normalization -----------------------------------------------------------------

_EVERYWHERE = [
    (re.compile(r'\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?'), '<DATETIME>'),
    (re.compile(r'(?<!\d)\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(?!\d)'), '<STAMP>'),
    (re.compile(r'(?<!\d)(?:19|20)\d{6}[_-]\d{6}(?!\d)'), '<STAMP>'),
    (re.compile(r'\b\d{4}[-/:]\d{2}[-/:]\d{2}\b'), '<DATE>'),
    (re.compile(r'\btmp[a-z0-9_]{8}\b'), '<TMPNAME>'),
    (re.compile(r'0x[0-9a-f]{6,}'), '<ADDR>'),
]
_CONSOLE_ONLY = [
    (re.compile(r'\b\d{1,2}:\d{2}:\d{2}(?:[.,]\d+)?\b'), '<TIME>'),
    (re.compile(r'\b\d+(?:\.\d+)? ?(?:seconds|secs|s)\b(?! *[A-Za-z])'), '<SECONDS>'),
    (re.compile(r'(?i)\b(version|ver\.?)\s*[:=]?\s*v?\d+(?:\.\d+)+\S*'), r'\1 <VERSION>'),
    (re.compile(r'\b\d+(?:[.,]\d+)?\s*(?:[kKMGT]i?B/s|[kKMG]?bytes/sec|B/s|x realtime|it/s|s/it|files?/s)'), '<RATE>'),
    (re.compile(r'\b(speed|fps|elapsed|bitrate)=\s*[\d.:N/A-]+(?:x|kbits/s|fps)?'), r'\1=<N>'),
]
# Whole console lines that only report progress (how many appear depends on timing).
_PROGRESS_LINE = re.compile(r'^\s*(?:frame=|size=|\d+(?:\.\d+)? ?[KMG]iB/s|\d+%\|).*$|^.*\b\d+(?:\.\d+)?x realtime\b.*$')


_WARNING_LINE = re.compile(r'^\S+:\d+: \w*Warning: ')


def _drop_python_warnings(text: str) -> str:
    """Drop Python warnings (e.g. matplotlib's UserWarnings) and the source line printed under each.

    Their wording depends on library versions, fonts and the graphics backend, not on what the
    script does, so they differ between machines.
    """
    out, skip_source = [], False
    for line in text.split('\n'):
        if _WARNING_LINE.match(line):
            skip_source = True
            continue
        if skip_source and line.startswith('  '):
            skip_source = False
            continue
        skip_source = False
        out.append(line)
    return '\n'.join(out)


class Normalizer:
    def __init__(self, sandbox: Path, extra_patterns=()):
        self.extra = [(re.compile(p), r) for p, r in extra_patterns]
        sandbox = Path(sandbox)
        self.replacements = [(str(sandbox.resolve()), '<SANDBOX>'), (str(sandbox), '<SANDBOX>'),
                             (str(REPO), '<REPO>'), (str(Path.home()), '<HOME>'),
                             (os.path.realpath(tempfile.gettempdir()), '<TMP>'), (tempfile.gettempdir(), '<TMP>')]

    def _paths(self, value: str) -> str:
        for old, new in self.replacements:
            value = value.replace(old, new)
        return value

    def text(self, value: str) -> str:
        """Normalize file contents, file names, and command arguments."""
        value = self._paths(value)
        for pattern, repl in [*_EVERYWHERE, *self.extra]:
            value = pattern.sub(repl, value)
        return value

    def console(self, value: str) -> str:
        """Normalize stdout/stderr: also strip progress meters, clock times, rates, versions."""
        # Progress meters rewrite one line with carriage returns: keep the final state only,
        # then drop pure progress lines entirely (their number depends on machine speed).
        value = '\n'.join(line.split('\r')[-1] for line in value.split('\n'))
        value = '\n'.join(line for line in value.split('\n') if not _PROGRESS_LINE.match(line))
        value = _drop_python_warnings(value)
        value = self.text(value)
        for pattern, repl in _CONSOLE_ONLY:
            value = pattern.sub(repl, value)
        return value


# --- running a script --------------------------------------------------------------

def run_script(module: str, args: list[str], sandbox: Path, *, stdin: str | None = None,
               env: dict | None = None, timeout: int = 600, fake_tools: dict | None = None,
               unordered_commands: bool = False, extra_patterns=(), size_insensitive=()) -> dict:
    """Run `python -m ami_scripts.<module> <args>` inside `sandbox` with tool recording.

    fake_tools: {tool name: bash body} to run instead of the real tool (still recorded), for
    tools whose real effect cannot happen in a test (e.g. mounting a disc image).
    unordered_commands: compare the command list as a set (scripts that run tools in parallel).
    extra_patterns: [(regex, replacement)] applied to everything, for values only one script
        writes nondeterministically (e.g. a wall-clock time column in a CSV).
    size_insensitive: glob patterns of output files compared by existence only (e.g. images
        that render the random sandbox path as text).
    """
    sandbox = Path(sandbox).resolve()
    sandbox.mkdir(parents=True, exist_ok=True)
    work = sandbox.parent / f'.{sandbox.name}-harness'
    if work.exists():
        shutil.rmtree(work)
    log = work / 'commands.log'
    make_shims(work / 'shims', log, fake_tools)
    log.touch()
    before = _tree(sandbox)
    run_env = dict(os.environ)
    run_env.update({'PYTHONHASHSEED': '0', 'PYTHONUNBUFFERED': '1', 'TQDM_DISABLE': '1',
                    'TZ': 'America/New_York'})
    run_env.update(env or {})
    run_env['PATH'] = f"{work / 'shims'}{os.pathsep}{run_env.get('PATH', os.environ['PATH'])}"
    if os.environ.get('AMICHAR_RUN_AS_FILE'):
        # Run the way staff often do: `python3 ami_scripts/<module>.py`, with nothing on
        # PYTHONPATH, to prove each script can still import the shared ami_scripts.common code.
        run_env.pop('PYTHONPATH', None)
        command = [sys.executable, str(REPO / 'ami_scripts' / f'{module}.py'), *args]
    else:
        run_env['PYTHONPATH'] = str(REPO)
        command = [sys.executable, '-m', f'ami_scripts.{module}', *args]
    proc = subprocess.run(command, cwd=sandbox,
                          env=run_env, input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=timeout)
    norm = Normalizer(sandbox, extra_patterns)
    commands = []
    for line in log.read_text(errors='replace').split('\n'):
        if not line:
            continue
        argv_part, _, cwd = line.partition('\x1e')
        commands.append({'argv': [norm.text(a) for a in argv_part.split('\x1f')], 'cwd': norm.text(cwd)})
    if unordered_commands:
        commands.sort(key=lambda c: json.dumps(c, sort_keys=True))
    after = _tree(sandbox)
    files = {}
    for rel, (size, digest) in sorted(after.items()):
        if before.get(rel) == (size, digest):
            continue
        path = sandbox / rel
        entry = {'size': size, 'status': 'changed' if rel in before else 'created'}
        if any(fnmatch.fnmatch(rel, pat) for pat in size_insensitive):
            entry['size'] = '<VARIES>'
        if path.suffix.lower() in TEXT_SUFFIXES and size < 2_000_000:
            raw = path.read_text(errors='replace')
            if MANIFEST_RE.search(rel):
                raw = _mask_date_dependent_checksums(raw, path.parent, norm)
            # .log files are saved console output (ffmpeg stderr, etc.): normalize them like it.
            entry['content'] = norm.console(raw) if path.suffix.lower() == '.log' else norm.text(raw)
        files[norm.text(rel)] = entry
    deleted = sorted(norm.text(rel) for rel in before if rel not in after)
    shutil.rmtree(work)
    return {
        'module': module,
        'args': [norm.text(a) for a in args],
        'exit_code': proc.returncode,
        'stdout': norm.console(proc.stdout),
        'stderr': norm.console(_strip_tracebacks_of_paths(proc.stderr)),
        'commands': commands,
        'files_written': files,
        'files_deleted': deleted,
    }


def _mask_date_dependent_checksums(manifest: str, bag_dir: Path, norm: Normalizer) -> str:
    """Replace checksums of manifest entries whose file content contains a date."""
    out = []
    for line in manifest.split('\n'):
        parts = line.split(None, 1)
        if len(parts) == 2:
            target = bag_dir / parts[1].strip()
            try:
                content = target.read_text(errors='strict')
            except (OSError, UnicodeDecodeError):
                content = None
            date_dependent = content is not None and norm.text(content) != norm._paths(content)
            # A manifest listed in tagmanifest-*.txt is date-dependent if any of its own entries are
            # (its checksum then changes whenever a dated JSON does, e.g. after midnight UTC).
            if (content is not None and not date_dependent and re.fullmatch(r'manifest-\w+\.txt', target.name)
                    and _mask_date_dependent_checksums(content, bag_dir, norm) != content):
                date_dependent = True
            if date_dependent:
                line = line.replace(parts[0], '<DATE-DEPENDENT>', 1)
        out.append(line)
    return '\n'.join(out)


def _strip_tracebacks_of_paths(text: str) -> str:
    # `python -m` adds two runpy frames to every traceback; running as a file does not.
    text = re.sub(r'(?m)^  File "[^"]*/runpy\.py", line \d+, in \w+\n(?:    .*\n)?', '', text)
    text = re.sub(r'File "[^"]*/(ami_scripts/[^"]+)", line \d+', r'File "\1", line <N>', text)
    return re.sub(r'File "[^"]*/(lib/python[\d.]+/[^"]+)", line \d+', r'File "<PYTHON>/\1", line <N>', text)


def _tree(root: Path) -> dict:
    out = {}
    for path in sorted(root.rglob('*')):
        if path.is_file():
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
                out.append(f'  #{i + 1}\n    expected: {" ".join(e["argv"]) if e else "(none)"}\n'
                           f'    actual:   {" ".join(a["argv"]) if a else "(none)"}')
    exp_files, act_files = expected.get('files_written', {}), actual.get('files_written', {})
    for name in sorted(set(exp_files) | set(act_files)):
        e, a = exp_files.get(name), act_files.get(name)
        if e != a:
            if e is None or a is None:
                out.append(f'file {name}: {"missing" if a is None else "unexpected"}')
            elif e.get('content') != a.get('content'):
                el, al = (e.get('content') or '').splitlines(), (a.get('content') or '').splitlines()
                i = next((n for n, (x, y) in enumerate(zip(el, al)) if x != y), min(len(el), len(al)))
                out.append(f'file {name}: content differs at line {i + 1}\n'
                           f'    expected: {el[i] if i < len(el) else "(end)"!r}\n'
                           f'    actual:   {al[i] if i < len(al) else "(end)"!r}')
            else:
                out.append(f'file {name}: size {e.get("size")} -> {a.get("size")}')
    return out
