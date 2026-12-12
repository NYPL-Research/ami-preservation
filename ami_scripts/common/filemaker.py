"""FileMaker JDBC connection shared by the ami_scripts that query AMIDB.

Only the parts every script did identically live here: the driver class, the JDBC URL
format, and the driver JAR location. Each script still chooses its own server, database,
and credential environment variables, and keeps its own messages and error handling.
"""
from __future__ import annotations

import os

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
