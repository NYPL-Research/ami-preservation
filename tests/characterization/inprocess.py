"""In-process characterization harness for scripts that talk to services via Python libraries.

The subprocess harness (harness.py) can only intercept external *tools*. Scripts that use
jaydebeapi, fmrest, boto3, requests, ... need their libraries replaced. Each scenario runs
in a fresh child Python process (`python inprocess.py --child ...`) that:

  1. builds a scrubbed environment (only fake credentials the scenario sets; HOME points
     into the sandbox so ~/.aws, ~/.netrc, ~/.preservica_credentials.ini etc. are never read);
  2. installs the recording fakes from fakes.py (and blocks sockets) BEFORE the script is
     imported;
  3. runs the script's entry point with runpy, as `python -m ami_scripts.<name>` would
     (or as `python ami_scripts/<name>.py` with mode='script');
  4. writes the recorded call log and exits with the script's exit code.

The parent snapshots: exit code, stdout, stderr, the call log, and every file created,
changed or deleted in the sandbox (text files verbatim, .xlsx as cell values, .pdf as page
count), all normalized with harness.Normalizer.

Scenario dict keys (scenarios_inprocess/<script>.py, list SCENARIOS):
  name      unique snapshot name               module   ami_scripts module name
  args      list or fn(sandbox) -> list         setup    optional fn(sandbox) building inputs
  env       dict or fn(sandbox) -> dict of FAKE environment variables
  stdin     optional text fed to stdin          now      frozen clock (ISO), default below
  mode      'module' (default) or 'script'      services dict of fake-service handlers:
    jdbc(sql, params) -> {'columns': [...], 'rows': [...]} | None (no result set) | raise
    jdbc_connect(url, driver_args) -> None | raise
    fm_find(query, offset, limit, portals) -> [record dicts]  (empty -> FileMaker error 401)
    fm_login() -> None | raise
    aws(service, operation, kwargs) -> dict | raise ;  aws_pages(service, op, kwargs) -> [pages]
    aws_session(profile_name) -> None | raise
    http(method, url, body) -> {'status', 'json'|'text'|'content', 'headers'} | exception
    proc(cmd, kwargs) -> {'returncode', 'stdout', 'stderr'} | exception
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import site
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCENARIO_DIR = HERE / 'scenarios_inprocess'
DEFAULT_NOW = '2025-03-14T10:30:00'
MPL_CACHE = Path(tempfile.gettempdir()) / 'amichar-inprocess-mplconfig'
SYSTEM_PATH = '/usr/bin:/bin:/usr/sbin:/sbin'


# ======================================================================================
# child side
# ======================================================================================

def load_scenario(scenario_file: str, name: str) -> dict:
    spec = importlib.util.spec_from_file_location(Path(scenario_file).stem, scenario_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for scenario in mod.SCENARIOS:
        if scenario['name'] == name:
            return scenario
    raise KeyError(name)


def _print_script_traceback(exc: BaseException) -> None:
    """Print the traceback as Python would, minus this bootstrap's and runpy's frames."""
    tb = traceback.TracebackException.from_exception(exc)
    for te in [tb] + [c for c in (tb.__cause__, tb.__context__) if c]:
        te.stack = traceback.StackSummary.from_list(
            [f for f in te.stack if not f.filename.endswith(('inprocess.py', 'runpy.py', 'fakes.py'))])
    sys.stderr.write(''.join(tb.format()))


def child_main(scenario_file: str, name: str, sandbox: str, log_path: str) -> None:
    sys.path[:0] = [str(REPO), str(HERE), str(SCENARIO_DIR)]
    scenario = load_scenario(scenario_file, name)
    sb = Path(sandbox)
    args = scenario['args'](sb) if callable(scenario.get('args')) else list(scenario.get('args', []))
    import fakes
    fakes.install_all(scenario.get('services', {}), scenario.get('now', DEFAULT_NOW))

    import runpy
    module = scenario['module']
    os.chdir(sb)
    code = 0
    try:
        if scenario.get('mode') == 'script':
            path = str(REPO / 'ami_scripts' / f'{module}.py')
            sys.path.insert(0, str(REPO / 'ami_scripts'))
            sys.argv = [path, *args]
            runpy.run_path(path, run_name='__main__')
        else:
            sys.argv = [f'ami_scripts.{module}', *args]
            runpy.run_module(f'ami_scripts.{module}', run_name='__main__', alter_sys=True)
    except SystemExit as e:
        if e.code is None:
            code = 0
        elif isinstance(e.code, int):
            code = e.code
        else:
            sys.stderr.write(f'{e.code}\n')
            code = 1
    except BaseException as e:  # noqa: BLE001 - mirror the interpreter's uncaught-exception path
        _print_script_traceback(e)
        code = 1
    finally:
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:
            pass
        Path(log_path).write_text(json.dumps(fakes.CALLS, ensure_ascii=False, default=repr))
    os._exit(code)


# ======================================================================================
# parent side
# ======================================================================================

sys.path.insert(0, str(HERE))
import harness  # noqa: E402

_BARCODE = re.compile(r'\b33433\d{9}\b')


class Normalizer(harness.Normalizer):
    """harness.Normalizer plus: child temp dirs, tracebacks, warning line numbers; and it
    keeps NYPL 14-digit barcodes (33433...) intact instead of turning them into <STAMP>."""

    def __init__(self, sandbox: Path, work: Path):
        super().__init__(sandbox)
        self.replacements.insert(0, (str(work.resolve()), '<WORK>'))
        self.replacements.insert(1, (str(work), '<WORK>'))
        self.replacements.insert(2, (str(MPL_CACHE), '<MPLCONFIG>'))

    def text(self, value: str) -> str:
        barcodes = []

        def keep(m):
            barcodes.append(m.group(0))
            return f'\x00BC{len(barcodes) - 1}\x00'
        value = _BARCODE.sub(keep, value)
        value = re.sub(r'File "[^"]*/(ami_scripts/[^"]+)", line \d+', r'File "\1", line <N>', value)
        value = re.sub(r'File "[^"]*/(?:site-packages|lib/python3\.\d+)/([^"]+)", line \d+',
                       r'File "<LIB>/\1", line <N>', value)
        value = re.sub(r'(File "[^"]+", line )\d+', r'\1<N>', value)
        value = re.sub(r'[^\s"\']*/(?:site-packages|lib/python3\.\d+)/(\S+?\.py):\d+:', r'<LIB>/\1:<N>:', value)
        value = re.sub(r'(ami_scripts/\S+?\.py):\d+:', r'\1:<N>:', value)
        value = super().text(value)
        value = re.sub(r'\btmp[a-z0-9_]{8}\b', '<TMPNAME>', value)
        return re.sub('\x00BC(\\d+)\x00', lambda m: barcodes[int(m.group(1))], value)

    def deep(self, value):
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.deep(v) for v in value]
        if isinstance(value, dict):
            return {self.text(str(k)): self.deep(v) for k, v in value.items()}
        return value


def scenario_files():
    return sorted(p for p in SCENARIO_DIR.glob('*.py') if not p.name.startswith('_'))


def load_all(keyword: str | None):
    sys.path[:0] = [str(HERE), str(SCENARIO_DIR)]
    for path in scenario_files():
        spec = importlib.util.spec_from_file_location(f'inproc_{path.stem}', path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        names = set()
        for scenario in mod.SCENARIOS:
            assert scenario['name'] not in names, scenario['name']
            names.add(scenario['name'])
            if not keyword or keyword in scenario['name']:
                yield path, scenario


def warm_matplotlib() -> None:
    """Build matplotlib's font cache once, so 'building the font cache' never shows up in a snapshot."""
    MPL_CACHE.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, '-c', 'import matplotlib.pyplot'], env=_base_env(MPL_CACHE / 'home', MPL_CACHE),
                   capture_output=True, timeout=600)


def _base_env(home: Path, tmp: Path) -> dict:
    """Scrubbed environment: nothing is inherited from the developer's shell."""
    return {
        'PATH': SYSTEM_PATH,
        'HOME': str(home),
        'TMPDIR': str(tmp),
        'LANG': 'en_US.UTF-8',
        'LC_ALL': 'en_US.UTF-8',
        'TZ': 'America/New_York',
        'PYTHONHASHSEED': '0',
        'PYTHONIOENCODING': 'utf-8',
        'PYTHONDONTWRITEBYTECODE': '1',
        'PYTHONPATH': str(REPO),
        # HOME is fake, so point Python at the real user site-packages (libraries only).
        'PYTHONUSERBASE': site.getuserbase(),
        'MPLBACKEND': 'Agg',
        'MPLCONFIGDIR': str(MPL_CACHE),
        'SOURCE_DATE_EPOCH': '0',
        'COLUMNS': '120',
        'NO_PROXY': '*',
    }


def _file_content(path: Path, size: int):
    suffix = path.suffix.lower()
    if suffix in harness.TEXT_SUFFIXES and size < 2_000_000:
        return path.read_text(errors='replace')
    if suffix == '.xlsx':
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        out = []
        for ws in wb.worksheets:
            out.append(f'## sheet: {ws.title}')
            for row in ws.iter_rows(values_only=True):
                out.append('\t'.join('' if v is None else (v.isoformat() if hasattr(v, 'isoformat') else str(v)) for v in row))
        return '\n'.join(out) + '\n'
    if suffix == '.pdf':
        try:
            from PyPDF2 import PdfReader
            return f'PDF pages: {len(PdfReader(str(path)).pages)}\n'
        except Exception as e:  # noqa: BLE001
            return f'PDF unreadable: {type(e).__name__}\n'
    return None


def _tree(root: Path) -> dict:
    out = {}
    for path in sorted(root.rglob('*')):
        if path.is_file():
            data = path.read_bytes()
            out[str(path.relative_to(root))] = (len(data), hashlib.md5(data).hexdigest())
    return out


def run_scenario(scenario_file: Path, scenario: dict, root: Path, timeout: int = 600) -> dict:
    sandbox = root / scenario['name']
    work = root / f".{scenario['name']}-work"
    for d in (sandbox, work):
        if d.exists():
            shutil.rmtree(d)
    (sandbox / 'home' / 'Desktop').mkdir(parents=True)
    (work / 'tmp').mkdir(parents=True)
    if scenario.get('setup'):
        scenario['setup'](sandbox)
    before = _tree(sandbox)

    env = _base_env(sandbox / 'home', work / 'tmp')
    extra = scenario.get('env') or {}
    env.update(extra(sandbox) if callable(extra) else extra)
    log = work / 'calls.json'
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--child', str(scenario_file),
                           scenario['name'], str(sandbox), str(log)],
                          cwd=sandbox, env=env, input=scenario.get('stdin', ''), capture_output=True,
                          text=True, timeout=scenario.get('timeout', timeout))
    norm = Normalizer(sandbox, work)
    calls = json.loads(log.read_text()) if log.exists() else [{'svc': 'harness', 'op': 'NO CALL LOG (child crashed)'}]
    after = _tree(sandbox)
    files = {}
    for rel, (size, digest) in sorted(after.items()):
        if before.get(rel) == (size, digest):
            continue
        entry = {'size': size, 'status': 'changed' if rel in before else 'created'}
        content = _file_content(sandbox / rel, size)
        if content is not None:
            entry['content'] = norm.text(content)
        if (sandbox / rel).suffix.lower() in ('.xlsx', '.pdf', '.png'):
            entry.pop('size')  # container/compression bytes are not behavior; content is
        files[norm.text(rel)] = entry
    deleted = sorted(norm.text(rel) for rel in before if rel not in after)
    args = scenario['args'](sandbox) if callable(scenario.get('args')) else list(scenario.get('args', []))
    shutil.rmtree(work)
    return {
        'module': scenario['module'],
        'args': [norm.text(a) for a in args],
        'exit_code': proc.returncode,
        'stdout': norm.console(proc.stdout),
        'stderr': norm.console(proc.stderr),
        'calls': norm.deep(calls),
        'files_written': files,
        'files_deleted': deleted,
    }


def diff(expected: dict, actual: dict) -> list[str]:
    out = harness.diff(expected, actual)
    e_calls, a_calls = expected.get('calls', []), actual.get('calls', [])
    if e_calls != a_calls:
        out.append(f'service calls differ ({len(e_calls)} expected, {len(a_calls)} actual):')
        shown = 0
        for i in range(max(len(e_calls), len(a_calls))):
            e = e_calls[i] if i < len(e_calls) else None
            a = a_calls[i] if i < len(a_calls) else None
            if e != a:
                out.append(f'  #{i + 1}\n    expected: {json.dumps(e, ensure_ascii=False)}\n'
                           f'    actual:   {json.dumps(a, ensure_ascii=False)}')
                shown += 1
                if shown >= 8:
                    out.append('    ... (more differences omitted)')
                    break
    return out


if __name__ == '__main__' and len(sys.argv) == 6 and sys.argv[1] == '--child':
    child_main(*sys.argv[2:])
