"""One logging setup for every script.

Call setup() from a script's main() (never at import time, which would take over the
logging of any script that imports it).

Standard (approved December 2026):
  2026-12-12 10:15:02 - INFO - message
  plain=True: message only, for scripts whose log lines are the report itself
"""
from __future__ import annotations

import logging
from typing import Iterable

FORMAT = '%(asctime)s - %(levelname)s - %(message)s'
PLAIN_FORMAT = '%(message)s'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S'


def setup(level: int | str = logging.INFO, *, plain: bool = False, log_file: str | None = None,
          handlers: Iterable[logging.Handler] | None = None) -> None:
    """Configure the root logger: console (stderr) by default, or `log_file`, or `handlers`."""
    kwargs = dict(level=level, format=PLAIN_FORMAT if plain else FORMAT, datefmt=DATE_FORMAT)
    if handlers is not None:
        kwargs['handlers'] = list(handlers)
    elif log_file:
        kwargs['filename'] = log_file
    logging.basicConfig(**kwargs)
