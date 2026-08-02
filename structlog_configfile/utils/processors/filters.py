import copy
import functools
import logging
from collections.abc import Collection

import structlog


class ExtraFilterProcessor(structlog.stdlib.ExtraAdder):
    def __init__(self, allow: Collection[str] | None = None, disallow: Collection[str] | None = None) -> None:
        super().__init__(allow)
        if disallow is not None:
            self._copier = functools.partial(self._copy_all_but_disallow, [*disallow])

    @classmethod
    def _copy_all_but_disallow(
        cls,
        disallow: Collection[str],
        event_dict: structlog.typing.EventDict,
        record: logging.LogRecord,
    ) -> None:
        for key, value in record.__dict__.items():
            if key in structlog.stdlib._LOG_RECORD_KEYS:
                continue
            if key in disallow:
                continue
            if key not in structlog.stdlib._LOG_RECORD_KEYS:
                event_dict[key] = value


class KeyFilterProcessor:
    def __init__(self, *args) -> None:
        self.drop_keys = args

    def __call__(self, _, __, event):
        for k in self.drop_keys:
            event.pop(k, None)
        return event


class ValueFilterProcessor:
    def __init__(self, *args) -> None:
        self.drop_values = args

    def __call__(self, _, __, event):
        for k, v in copy.copy(event).items():
            if v in self.drop_values:
                event.pop(k)
        return event
