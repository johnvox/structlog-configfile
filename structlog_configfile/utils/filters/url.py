import fnmatch
import re
from dataclasses import dataclass, field
from typing import cast

from structlog import DropEvent

GlobString = str


@dataclass
class URLFilter:
    path: GlobString = "*"
    status: GlobString = "*"
    query: GlobString = "*"
    methods: list[str] = field(default_factory=list)
    rex_path: str | None = None

    def _match_status(self, status):
        return fnmatch.fnmatch(str(status), str(self.status))

    def _match_method(self, method):
        if len(self.methods) == 0:
            return False
        for m in self.methods:
            if m.lower() == method.lower():
                return True
        return False

    def _rematch(self, method, path, status):
        if not self._match_status(status):
            return
        if not self._match_method(method):
            return
        if re.match(cast(str, self.rex_path), path) is not None:
            raise DropEvent

    def _globmatch(self, method, path, status):
        if not self._match_status(status):
            return
        if not self._match_method(method):
            return
        if "?" in path and (not fnmatch.fnmatch(path.split("?")[1], self.query)):
            return

        if not fnmatch.fnmatch(path.split("?")[0], self.path):
            return
        raise DropEvent

    @property
    def match(self):
        if self.rex_path:
            return self._rematch
        return self._globmatch
