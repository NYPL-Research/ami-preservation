"""FileMaker connections shared by the ami_scripts.

Two databases live on the same FileMaker servers (FM_SERVER, or FM_DEV_SERVER with
--dev-server):

  AMI database (production AMIDB)   AMI_DATABASE, AMI_DATABASE_USERNAME, AMI_DATABASE_PASSWORD
  SPEC (collection management)      SPEC_DATABASE, SPEC_LAYOUT, SPEC_DATABASE_USERNAME,
                                    SPEC_DATABASE_PASSWORD

The SPEC variables were called FM_DATABASE, FM_LAYOUT, FM_DATABASE_USERNAME and
FM_DATABASE_PASSWORD before December 2026; those old names still work as a fallback.
"""
from __future__ import annotations

import argparse
import os

# new name -> old name still accepted
SPEC_ENV = {
    'SPEC_DATABASE': 'FM_DATABASE',
    'SPEC_LAYOUT': 'FM_LAYOUT',
    'SPEC_DATABASE_USERNAME': 'FM_DATABASE_USERNAME',
    'SPEC_DATABASE_PASSWORD': 'FM_DATABASE_PASSWORD',
}


def spec_env(name: str) -> str | None:
    """A SPEC setting, e.g. spec_env('SPEC_DATABASE'), falling back to its pre-2026 FM_* name."""
    return os.getenv(name) or os.getenv(SPEC_ENV[name])


def server_ip(dev: bool = False) -> str | None:
    return os.getenv('FM_DEV_SERVER' if dev else 'FM_SERVER')


def add_dev_server_flag(parser: argparse.ArgumentParser) -> None:
    """--dev-server (args.dev_server): use FM_DEV_SERVER instead of FM_SERVER.

    --use-dev is still accepted (hidden) until the old option spellings are retired.
    """
    parser.add_argument('--dev-server', action='store_true',
                        help='Use the development server (FM_DEV_SERVER) instead of production (FM_SERVER)')
    parser.add_argument('--use-dev', dest='dev_server', action='store_true', help=argparse.SUPPRESS)

JDBC_DRIVER = 'com.filemaker.jdbc.Driver'


def jdbc_jar_path() -> str:
    """Path to the FileMaker JDBC driver JAR (fixed location, as the scripts have always used)."""
    return os.path.expanduser('~/Desktop/ami-preservation/ami_scripts/jdbc/fmjdbc.jar')


def jdbc_url(server: str, database: str) -> str:
    return f'jdbc:filemaker://{server}/{database}'


def connect(server: str, database: str, username: str, password: str, jar: str | None = None):
    """Open a jaydebeapi connection to FileMaker. Raises whatever jaydebeapi raises."""
    import jaydebeapi
    return jaydebeapi.connect(JDBC_DRIVER, jdbc_url(server, database), [username, password],
                              jar if jar is not None else jdbc_jar_path())


def data_api_server(server: str, database: str, layout: str, username: str, password: str):
    """An fmrest (FileMaker Data API) Server for https://<server>, as the scripts configure it.

    Not logged in: each script calls .login() and handles failures in its own way.
    """
    from fmrest import Server
    return Server(f"https://{server}", database=database, layout=layout, user=username, password=password,
                  verify_ssl=True, api_version='v1')


def add_spec_credential_flags(parser: argparse.ArgumentParser) -> None:
    """-u/--username and -p/--password, optional: SPEC_DATABASE_USERNAME/PASSWORD are the default."""
    parser.add_argument('-u', '--username',
                        help='FileMaker username (default: $SPEC_DATABASE_USERNAME)')
    parser.add_argument('-p', '--password',
                        help='FileMaker password (default: $SPEC_DATABASE_PASSWORD)')


def resolve_spec_credentials(parser: argparse.ArgumentParser, args: argparse.Namespace) -> argparse.Namespace:
    """Fill args.username/args.password from the environment; usage error (exit 2) if still missing."""
    args.username = args.username or spec_env('SPEC_DATABASE_USERNAME')
    args.password = args.password or spec_env('SPEC_DATABASE_PASSWORD')
    if not (args.username and args.password):
        parser.error('FileMaker credentials missing: set SPEC_DATABASE_USERNAME and '
                     'SPEC_DATABASE_PASSWORD, or pass -u/--username and -p/--password')
    return args
