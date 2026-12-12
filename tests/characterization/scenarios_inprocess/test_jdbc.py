"""test_jdbc.py: JDBC connection smoke test (prints env, connects, closes)."""
from _common import FM_ENV, fail, without

SCENARIOS = [
    {'name': 'test_jdbc-prod', 'module': 'test_jdbc', 'args': [], 'env': FM_ENV},
    {'name': 'test_jdbc-dev', 'module': 'test_jdbc', 'args': ['--dev-server'], 'env': FM_ENV},
    {'name': 'test_jdbc-connect-fails', 'module': 'test_jdbc', 'args': [], 'env': FM_ENV,
     'services': {'jdbc_connect': fail(RuntimeError('java.sql.SQLException: fake refused'))}},
    {'name': 'test_jdbc-no-env', 'module': 'test_jdbc', 'args': [],
     'env': without(FM_ENV, 'FM_SERVER', 'AMI_DATABASE_PASSWORD')},
]
