import logging
from typing import cast


class UvicornProcessor:
    def __call__(self, _, __, event):
        if record := cast(logging.LogRecord, event.get("_record")):
            if record.name != "uvicorn.access":
                return event
            if len(event.get("positional_args", [])) == 0:
                return event
            (
                client_addr,
                method,
                full_path,
                http_version,
                status_code,
            ) = cast(list[str], event.get("positional_args"))
            event.update(
                {
                    "client.address": client_addr,
                    "http.request.method": method,
                    "http.response.status_code": status_code,
                    "network.protocol.name": "HTTP",
                    "network.protocol.version": http_version,
                    "url.path": full_path.split("?")[0],
                }
            )
            if "?" in full_path:
                event["url.query"] = full_path.split("?")[1]
            event["event"] = None

        return event
