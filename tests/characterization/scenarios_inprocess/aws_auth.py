"""aws_auth.py: `aws sts get-caller-identity` then `aws sso login` via subprocess (faked; never executed)."""
import subprocess

IDENTITY = '{"UserId": "FAKE", "Account": "000000000000", "Arn": "arn:aws:sts::000000000000:assumed-role/fake"}\n'


def _sequence(*results):
    """Return results in order for successive subprocess calls."""
    queue = list(results)

    def handler(cmd, kwargs):
        r = queue.pop(0) if queue else {'returncode': 99}
        if isinstance(r, BaseException):
            raise r
        return r
    return handler


M = 'aws_auth'
SCENARIOS = [
    {'name': f'{M}-already-authenticated', 'module': M, 'args': ['--profile', 'fake-profile'],
     'services': {'proc': _sequence({'returncode': 0, 'stdout': IDENTITY})}},
    {'name': f'{M}-login-then-verified', 'module': M, 'args': [],
     'services': {'proc': _sequence({'returncode': 255, 'stderr': 'Error when retrieving token from sso: Token has expired\n'},
                                    {'returncode': 0}, {'returncode': 0, 'stdout': IDENTITY})}},
    {'name': f'{M}-login-ok-verify-fails', 'module': M, 'args': ['--profile', 'p'],
     'services': {'proc': _sequence({'returncode': 255, 'stderr': 'expired\n'}, {'returncode': 0}, {'returncode': 255})}},
    {'name': f'{M}-login-fails', 'module': M, 'args': ['--profile', 'p'],
     'services': {'proc': _sequence({'returncode': 255, 'stderr': 'expired\n'}, {'returncode': 1})}},
    {'name': f'{M}-check-timeout', 'module': M, 'args': [],
     'services': {'proc': _sequence(subprocess.TimeoutExpired(['aws'], 10), {'returncode': 1})}},
    {'name': f'{M}-cli-missing', 'module': M, 'args': [],
     'services': {'proc': _sequence(FileNotFoundError(2, "No such file or directory: 'aws'"))}},
]
