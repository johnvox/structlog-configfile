import logging
import os
from collections.abc import Iterable
from typing import cast

from structlog import DropEvent

from structlog_configfile.utils.filters.url import URLFilter


class UvicornFilter(logging.Filter):
    """Drop uvicorn access-log records for successful health probe requests.

    Matches GET requests to PROBE_PATH (default: /) that return 2xx.
    Override the path via the PROBE_PATH env var if the probe target changes.
    """

    def __init__(self, paths: Iterable[dict] = ()) -> None:
        super().__init__("uvicorn.access")
        self.ignore_path = [URLFilter(**p) for p in paths]

    def __call__(self, _, __, event):
        if record := event.get("_record"):
            record.args, old_args = event.get("positional_args"), record.args
            if not self.filter(record):
                raise DropEvent
            record.args = old_args
        return event

    def filter(self, record: logging.LogRecord | None):
        if record is None:
            return False
        if record.name != self.name:
            return True
        (
            _,
            method,
            full_path,
            _,
            status_code,
        ) = cast(tuple, record.args)
        for c in self.ignore_path:
            try:
                c.match(method, full_path, status_code)
            except DropEvent:
                return False
        return True


class ProbeFilter(UvicornFilter):
    _path = os.getenv("PROBE_PATH", "/health")

    def __init__(self, name: str = "", paths: Iterable[dict] = ()) -> None:
        super().__init__([URLFilter(path=self._path, status="2??", methods=["GET"]).__dict__])
