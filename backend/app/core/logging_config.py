import logging
import sys
from typing import Any

from pythonjsonlogger import jsonlogger


def setup_logging(log_format: str = "text") -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    handler = logging.StreamHandler(sys.stdout)
    if log_format == "json":
        formatter = jsonlogger.JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s %(pathname)s %(lineno)d"
        )

        class RequestIdFilter(logging.Filter):
            def filter(self, record: logging.LogRecord) -> bool:
                if not hasattr(record, "request_id"):
                    record.request_id = getattr(record, "request_id", "-")
                return True

        handler.addFilter(RequestIdFilter())
    else:
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
        )
    handler.setFormatter(formatter)
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def log_extra(request_id: str | None) -> dict[str, Any]:
    return {"request_id": request_id or "-"}
