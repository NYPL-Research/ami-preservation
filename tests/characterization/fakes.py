"""Recording fakes for the external services ami_scripts talk to (in-process harness).

Installed by inprocess.py inside a throwaway child process, BEFORE the script under test is
imported. Every interaction is appended to CALLS as {'svc', 'op', ...}; responses come from
handlers a scenario supplies (see scenarios_inprocess/). Nothing here can reach a real
service:

  * jaydebeapi        fully fake module (no JVM, no FileMaker)
  * fmrest            fully fake Server / Record / Foundset (real fmrest.exceptions classes)
  * boto3             fully fake Session / client / paginator (real botocore.exceptions classes)
  * trello (py-trello) fully fake TrelloClient (no script imports it today; present for parity)
  * requests          the real library, with HTTPAdapter.send replaced: every HTTP request made
                      through requests (directly, via Session, or via bookops_nypl_platform) is
                      recorded at the wire level and answered from the scenario's `http` handler
  * subprocess        run/call/check_call/check_output from ami_scripts code are recorded and
                      answered from the `proc` handler (never executed)
  * time.sleep        from ami_scripts code: recorded, not slept
  * getpass.getpass   recorded, answered from stdin
  * socket            connect/create_connection/getaddrinfo raise (backstop; attempts recorded)
  * datetime          datetime.now()/today()/date.today() frozen at the scenario's `now`
"""
from __future__ import annotations

import base64
import datetime as _dt
import getpass
import io
import json
import os
import socket
import subprocess
import sys
import time
import types

CALLS: list[dict] = []
HANDLERS: dict = {}

_REAL_SUBPROCESS = {name: getattr(subprocess, name) for name in ('run', 'call', 'check_call', 'check_output')}
_REAL_SLEEP = time.sleep


def record(svc: str, op: str, **data) -> None:
    CALLS.append({'svc': svc, 'op': op, **{k: _jsonable(v) for k, v in data.items()}})


def _jsonable(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, bytes):
        try:
            return value.decode('utf-8')
        except UnicodeDecodeError:
            return 'base64:' + base64.b64encode(value).decode()
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        items = [_jsonable(v) for v in value]
        return sorted(items, key=repr) if isinstance(value, (set, frozenset)) else items
    if isinstance(value, os.PathLike):
        return os.fspath(value)
    return repr(value)


def _from_ami_scripts(depth: int = 2) -> bool:
    """True when the caller `depth` frames up (or its caller chain) is ami_scripts code."""
    frame = sys._getframe(depth)
    while frame is not None:
        name = frame.f_code.co_filename
        if f'{os.sep}ami_scripts{os.sep}' in name:
            return True
        if f'{os.sep}site-packages{os.sep}' in name or f'{os.sep}lib{os.sep}python3' in name:
            return False
        frame = frame.f_back
    return False


# --- frozen clock ------------------------------------------------------------------

_RealDatetime, _RealDate = _dt.datetime, _dt.date


class _DatetimeMeta(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, _RealDatetime)

    def __subclasscheck__(cls, sub):
        return issubclass(sub, _RealDatetime)


class _DateMeta(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, _RealDate)

    def __subclasscheck__(cls, sub):
        return issubclass(sub, _RealDate)


class FakeDatetime(_RealDatetime, metaclass=_DatetimeMeta):
    frozen: _RealDatetime = None

    @classmethod
    def now(cls, tz=None):
        value = cls.frozen if tz is None else cls.frozen.replace(tzinfo=tz)
        return cls._wrap(value)

    @classmethod
    def today(cls):
        return cls._wrap(cls.frozen)

    @classmethod
    def utcnow(cls):
        return cls._wrap(cls.frozen)

    @classmethod
    def _wrap(cls, d):
        return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond, d.tzinfo)


class FakeDate(_RealDate, metaclass=_DateMeta):
    @classmethod
    def today(cls):
        f = FakeDatetime.frozen
        return cls(f.year, f.month, f.day)


def _preload_compiled_datetime_users() -> None:
    """Cython extensions (pandas) bind datetime.datetime/date by attribute lookup at import
    time and crash if they see the frozen subclasses, so load them all against the real types
    first."""
    import importlib
    import pkgutil
    try:
        import pandas
        import pandas._libs as libs
    except ImportError:
        return
    for info in pkgutil.walk_packages(libs.__path__, 'pandas._libs.'):
        try:
            importlib.import_module(info.name)
        except Exception:  # noqa: BLE001 - optional/test-only extensions
            pass


def freeze_clock(iso: str) -> None:
    _preload_compiled_datetime_users()
    FakeDatetime.frozen = _RealDatetime.fromisoformat(iso)
    _dt.datetime = FakeDatetime
    _dt.date = FakeDate


# --- socket backstop -----------------------------------------------------------------

class NetworkBlocked(OSError):
    pass


def _blocked(op):
    def deny(*args, **kwargs):
        target = args[1] if op == 'socket.connect' and len(args) > 1 else (args[0] if args else None)
        record('socket', 'BLOCKED', call=op, target=target)
        raise NetworkBlocked(f'network access blocked by characterization sandbox ({op} {target!r})')
    return deny


def block_network() -> None:
    socket.socket.connect = _blocked('socket.connect')
    socket.socket.connect_ex = _blocked('socket.connect')
    socket.create_connection = _blocked('create_connection')
    socket.getaddrinfo = _blocked('getaddrinfo')
    socket.gethostbyname = _blocked('gethostbyname')


# --- jaydebeapi ------------------------------------------------------------------------

def _norm_sql(sql: str) -> str:
    return ' '.join(str(sql).split())


class _JdbcError(Exception):
    pass


class _JdbcDatabaseError(_JdbcError):
    pass


class FakeJdbcCursor:
    def __init__(self, conn_id):
        self.conn_id = conn_id
        self.description = None
        self.rowcount = -1
        self._rows = []

    def execute(self, sql, params=None):
        sql_n = _norm_sql(sql)
        record('jdbc', 'execute', sql=sql_n, params=params)
        handler = HANDLERS.get('jdbc')
        if handler is None:
            raise _JdbcDatabaseError(f'no scripted response for SQL: {sql_n}')
        result = handler(sql_n, list(params) if params is not None else None)
        if result is None:
            self.description, self._rows, self.rowcount = None, [], 1
        else:
            cols = result.get('columns', [])
            self.description = [(c, None, None, None, None, None, None) for c in cols]
            self._rows = [tuple(r) for r in result.get('rows', [])]
            self.rowcount = len(self._rows)

    def executemany(self, sql, seq):
        for params in seq:
            self.execute(sql, params)

    def fetchone(self):
        record('jdbc', 'fetchone')
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        record('jdbc', 'fetchall', rows=len(self._rows))
        rows, self._rows = self._rows, []
        return rows

    def fetchmany(self, size=None):
        size = size or 1
        record('jdbc', 'fetchmany', size=size)
        rows, self._rows = self._rows[:size], self._rows[size:]
        return rows

    def close(self):
        record('jdbc', 'cursor.close')


class FakeJdbcConnection:
    def cursor(self):
        record('jdbc', 'cursor')
        return FakeJdbcCursor(id(self))

    def commit(self):
        record('jdbc', 'commit')

    def rollback(self):
        record('jdbc', 'rollback')

    def close(self):
        record('jdbc', 'close')


def _jdbc_connect(jclassname, url, driver_args=None, jars=None, libs=None):
    record('jdbc', 'connect', driver=jclassname, url=url, driver_args=driver_args, jars=jars, libs=libs)
    handler = HANDLERS.get('jdbc_connect')
    if handler is not None:
        handler(url, driver_args)
    return FakeJdbcConnection()


def make_jaydebeapi() -> types.ModuleType:
    mod = types.ModuleType('jaydebeapi')
    mod.__file__ = '<fake jaydebeapi>'
    mod.connect = _jdbc_connect
    mod.Error = _JdbcError
    mod.DatabaseError = _JdbcDatabaseError
    mod.InterfaceError = type('InterfaceError', (_JdbcError,), {})
    mod.OperationalError = type('OperationalError', (_JdbcDatabaseError,), {})
    mod.ProgrammingError = type('ProgrammingError', (_JdbcDatabaseError,), {})
    mod.__version__ = 'fake'
    return mod


# --- fmrest ------------------------------------------------------------------------------

class FakeFmRecord:
    def __init__(self, data: dict, record_id: int, in_portal: bool = False):
        self._data = {}
        for key, value in data.items():
            if key.startswith('portal_') and isinstance(value, list):
                value = FakeFoundset([FakeFmRecord(r, i + 1, True) for i, r in enumerate(value)])
            self._data[key] = value
        if not in_portal:
            self._data.setdefault('recordId', str(record_id))
            self._data.setdefault('modId', '1')

    def __getattr__(self, key):
        try:
            return self.__dict__['_data'][key]
        except KeyError:
            raise AttributeError(f"'{key}' is not a field of this record") from None

    def __getitem__(self, key):
        return self._data[key]

    def keys(self):
        return list(self._data)

    def values(self):
        return list(self._data.values())

    def to_dict(self, ignore_portals=False, ignore_internal_ids=False):
        out = {k: v for k, v in self._data.items() if not (ignore_portals and k.startswith('portal_'))}
        if ignore_internal_ids:
            out.pop('recordId', None)
            out.pop('modId', None)
        return out


class FakeFoundset(list):
    pass


class FakeFmServer:
    def __init__(self, url, user='', password='', database='', layout='', verify_ssl=True,
                 api_version=None, **kwargs):
        record('fmrest', 'Server', url=url, user=user, password=password, database=database,
               layout=layout, verify_ssl=verify_ssl, api_version=api_version, kwargs=kwargs)
        self.url, self.database, self.layout = url, database, layout

    def login(self):
        record('fmrest', 'login')
        handler = HANDLERS.get('fm_login')
        if handler is not None:
            handler()
        return 'FAKE-FM-TOKEN'

    def logout(self):
        record('fmrest', 'logout')
        return True

    def find(self, query, sort=None, offset=1, limit=100, portals=None, scripts=None, layout=None,
             request_layout=None, response_layout=None, date_format=None):
        record('fmrest', 'find', query=query, sort=sort, offset=offset, limit=limit, portals=portals,
               scripts=scripts, layout=layout, request_layout=request_layout,
               response_layout=response_layout, date_format=date_format)
        return self._foundset(HANDLERS.get('fm_find'), query, offset, limit, portals)

    def get_records(self, offset=1, limit=100, sort=None, portals=None, scripts=None, layout=None,
                    request_layout=None, response_layout=None, date_format=None):
        record('fmrest', 'get_records', offset=offset, limit=limit, sort=sort, portals=portals,
               layout=layout, request_layout=request_layout, response_layout=response_layout)
        return self._foundset(HANDLERS.get('fm_get_records'), None, offset, limit, portals)

    def _foundset(self, handler, query, offset, limit, portals):
        from fmrest.exceptions import FileMakerError
        rows = handler(query, offset, limit, portals) if handler else []
        if not rows:
            # The real Data API answers an empty find with error 401.
            raise FileMakerError('401', 'No records match the request')
        return FakeFoundset([FakeFmRecord(r, offset + i) for i, r in enumerate(rows)])

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)

        def method(*args, **kwargs):
            record('fmrest', name, args=args, kwargs=kwargs)
            handler = HANDLERS.get('fm_other')
            return handler(name, args, kwargs) if handler else None
        return method


def make_fmrest() -> tuple[types.ModuleType, types.ModuleType]:
    import fmrest.exceptions as real_exceptions  # pure exception classes; safe offline
    mod = types.ModuleType('fmrest')
    mod.__file__ = '<fake fmrest>'
    mod.__path__ = []
    mod.Server = FakeFmServer
    mod.CloudServer = FakeFmServer
    mod.exceptions = real_exceptions
    mod.__version__ = 'fake'
    return mod, real_exceptions


# --- boto3 -------------------------------------------------------------------------------

class FakePaginator:
    def __init__(self, service, op):
        self.service, self.op = service, op

    def paginate(self, **kwargs):
        record('aws', f'{self.service}.paginate', operation=self.op, kwargs=kwargs)
        handler = HANDLERS.get('aws_pages')
        pages = handler(self.service, self.op, kwargs) if handler else [{}]
        return iter(pages)


class FakeAwsClient:
    def __init__(self, service):
        self._service = service

    def get_paginator(self, op):
        record('aws', f'{self._service}.get_paginator', operation=op)
        return FakePaginator(self._service, op)

    def upload_file(self, Filename, Bucket, Key, ExtraArgs=None, Callback=None, Config=None):
        record('aws', f'{self._service}.upload_file', Filename=Filename, Bucket=Bucket, Key=Key,
               ExtraArgs=ExtraArgs)
        return self._respond('upload_file', {'Filename': Filename, 'Bucket': Bucket, 'Key': Key})

    def download_file(self, Bucket, Key, Filename, ExtraArgs=None, Callback=None, Config=None):
        record('aws', f'{self._service}.download_file', Bucket=Bucket, Key=Key, Filename=Filename)
        return self._respond('download_file', {'Filename': Filename, 'Bucket': Bucket, 'Key': Key})

    def _respond(self, op, kwargs):
        handler = HANDLERS.get('aws')
        return handler(self._service, op, kwargs) if handler else {}

    def __getattr__(self, op):
        if op.startswith('_'):
            raise AttributeError(op)

        def method(*args, **kwargs):
            record('aws', f'{self._service}.{op}', args=args, kwargs=kwargs)
            return self._respond(op, kwargs)
        return method


class FakeAwsSession:
    def __init__(self, aws_access_key_id=None, aws_secret_access_key=None, aws_session_token=None,
                 region_name=None, botocore_session=None, profile_name=None):
        record('aws', 'Session', aws_access_key_id=aws_access_key_id,
               aws_secret_access_key=aws_secret_access_key, aws_session_token=aws_session_token,
               region_name=region_name, profile_name=profile_name)
        handler = HANDLERS.get('aws_session')
        if handler is not None:
            handler(profile_name)
        self.profile_name = profile_name or 'default'
        self.region_name = region_name

    def client(self, service, **kwargs):
        record('aws', 'Session.client', service=service, kwargs=kwargs)
        return FakeAwsClient(service)

    def resource(self, service, **kwargs):
        record('aws', 'Session.resource', service=service, kwargs=kwargs)
        return FakeAwsClient(service)


def make_boto3() -> types.ModuleType:
    mod = types.ModuleType('boto3')
    mod.__file__ = '<fake boto3>'
    mod.Session = FakeAwsSession
    mod.session = types.SimpleNamespace(Session=FakeAwsSession)

    def client(service, **kwargs):
        record('aws', 'boto3.client', service=service, kwargs=kwargs)
        return FakeAwsClient(service)

    def resource(service, **kwargs):
        record('aws', 'boto3.resource', service=service, kwargs=kwargs)
        return FakeAwsClient(service)
    mod.client, mod.resource = client, resource
    mod.__version__ = 'fake'
    return mod


# --- py-trello ---------------------------------------------------------------------------

def make_trello() -> types.ModuleType:
    mod = types.ModuleType('trello')
    mod.__file__ = '<fake trello>'

    class _Recorder:
        def __init__(self, path):
            self._path = path

        def __getattr__(self, name):
            if name.startswith('_'):
                raise AttributeError(name)

            def method(*args, **kwargs):
                record('trello', f'{self._path}.{name}', args=args, kwargs=kwargs)
                handler = HANDLERS.get('trello')
                result = handler(self._path, name, args, kwargs) if handler else None
                return result if result is not None else _Recorder(f'{self._path}.{name}()')
            return method

    class TrelloClient(_Recorder):
        def __init__(self, api_key=None, api_secret=None, token=None, token_secret=None, **kwargs):
            record('trello', 'TrelloClient', api_key=api_key, api_secret=api_secret, token=token,
                   token_secret=token_secret)
            super().__init__('client')

    mod.TrelloClient = TrelloClient
    return mod


# --- requests (wire-level) ---------------------------------------------------------------

_DEFAULT_HEADER_NAMES = {'user-agent', 'accept-encoding', 'connection', 'content-length'}


def install_requests_fake() -> None:
    import requests
    from requests.adapters import HTTPAdapter
    from requests.structures import CaseInsensitiveDict

    def send(self, request, stream=False, timeout=None, verify=True, cert=None, proxies=None):
        body = request.body
        if isinstance(body, bytes):
            body = body.decode('utf-8', errors='replace')
        content_type = request.headers.get('Content-Type', '')
        if body and 'json' in content_type:
            try:
                body = json.loads(body)
            except ValueError:
                pass
        headers = {k: v for k, v in request.headers.items()
                   if k.lower() not in _DEFAULT_HEADER_NAMES and not (k.lower() == 'accept' and v == '*/*')}
        if 'user-agent' in {k.lower() for k in request.headers} and not str(request.headers['User-Agent']).startswith('python-requests/'):
            headers['User-Agent'] = request.headers['User-Agent']
        record('http', request.method, url=request.url, body=body, headers=headers,
               timeout=timeout, verify=verify, stream=stream)
        handler = HANDLERS.get('http')
        spec = handler(request.method, request.url, body) if handler else None
        if spec is None:
            spec = {'status': 501, 'text': 'UNSCRIPTED: characterization scenario has no response for this request'}
        if isinstance(spec, BaseException):
            raise spec
        resp = requests.Response()
        resp.status_code = spec.get('status', 200)
        resp.reason = spec.get('reason', {200: 'OK', 201: 'Created', 206: 'Partial Content', 401: 'Unauthorized',
                                          404: 'Not Found', 500: 'Internal Server Error',
                                          501: 'Not Implemented'}.get(resp.status_code, 'Status'))
        if 'json' in spec:
            content = json.dumps(spec['json']).encode()
            hdrs = {'Content-Type': 'application/json'}
        elif 'content' in spec:
            content = spec['content'] if isinstance(spec['content'], bytes) else spec['content'].encode()
            hdrs = {}
        else:
            content = spec.get('text', '').encode()
            hdrs = {'Content-Type': 'text/plain'}
        hdrs.update(spec.get('headers', {}))
        resp.headers = CaseInsensitiveDict(hdrs)
        resp.raw = io.BytesIO(content)
        resp.encoding = 'utf-8'
        resp.url = request.url
        resp.request = request
        resp.connection = self
        return resp

    HTTPAdapter.send = send


# --- subprocess, sleep, getpass ----------------------------------------------------------

def _proc_result(cmd, kwargs, call):
    record('proc', call, cmd=cmd, **{k: kwargs[k] for k in ('shell', 'cwd', 'capture_output', 'text', 'timeout', 'check')
                                      if k in kwargs})
    handler = HANDLERS.get('proc')
    spec = handler(cmd, kwargs) if handler else {}
    if isinstance(spec, BaseException):
        raise spec
    text = kwargs.get('text') or kwargs.get('universal_newlines') or kwargs.get('encoding')
    out, err = spec.get('stdout', ''), spec.get('stderr', '')
    if not text:
        out, err = out.encode(), err.encode()
    return subprocess.CompletedProcess(cmd, spec.get('returncode', 0), out, err)


def install_subprocess_fake() -> None:
    def run(*args, **kwargs):
        if not _from_ami_scripts():
            return _REAL_SUBPROCESS['run'](*args, **kwargs)
        cmd = args[0] if args else kwargs.pop('args')
        cp = _proc_result(cmd, kwargs, 'run')
        if not (kwargs.get('capture_output') or kwargs.get('stdout') == subprocess.PIPE):
            if cp.stdout:
                sys.stdout.write(cp.stdout if isinstance(cp.stdout, str) else cp.stdout.decode())
            cp.stdout = None
            cp.stderr = None
        if kwargs.get('check') and cp.returncode:
            raise subprocess.CalledProcessError(cp.returncode, cmd, cp.stdout, cp.stderr)
        return cp

    def call(*args, **kwargs):
        if not _from_ami_scripts():
            return _REAL_SUBPROCESS['call'](*args, **kwargs)
        cmd = args[0] if args else kwargs.pop('args')
        return _proc_result(cmd, kwargs, 'call').returncode

    def check_call(*args, **kwargs):
        if not _from_ami_scripts():
            return _REAL_SUBPROCESS['check_call'](*args, **kwargs)
        cmd = args[0] if args else kwargs.pop('args')
        cp = _proc_result(cmd, kwargs, 'check_call')
        if cp.returncode:
            raise subprocess.CalledProcessError(cp.returncode, cmd)
        return 0

    def check_output(*args, **kwargs):
        if not _from_ami_scripts():
            return _REAL_SUBPROCESS['check_output'](*args, **kwargs)
        cmd = args[0] if args else kwargs.pop('args')
        cp = _proc_result(cmd, kwargs, 'check_output')
        if cp.returncode:
            raise subprocess.CalledProcessError(cp.returncode, cmd, cp.stdout, cp.stderr)
        return cp.stdout

    subprocess.run, subprocess.call = run, call
    subprocess.check_call, subprocess.check_output = check_call, check_output

    def sleep(seconds):
        if _from_ami_scripts():
            record('time', 'sleep', seconds=seconds)
            return
        _REAL_SLEEP(seconds)
    time.sleep = sleep

    def fake_getpass(prompt='Password: ', stream=None):
        record('getpass', 'getpass', prompt=prompt)
        sys.stdout.write(prompt)
        line = sys.stdin.readline()
        if not line:
            raise EOFError
        return line.rstrip('\n')
    getpass.getpass = fake_getpass


def install_all(handlers: dict, now: str | None) -> None:
    HANDLERS.clear()
    HANDLERS.update(handlers or {})
    block_network()
    if now:
        freeze_clock(now)
    install_requests_fake()
    install_subprocess_fake()
    sys.modules['jaydebeapi'] = make_jaydebeapi()
    fm, fm_exc = make_fmrest()
    sys.modules['fmrest'] = fm
    sys.modules['fmrest.exceptions'] = fm_exc
    sys.modules['boto3'] = make_boto3()
    sys.modules['trello'] = make_trello()
