"""Observability: request ids, structured JSON logs and OpenTelemetry-style spans.

Each request gets an id (the client's `X-Request-ID` if it looks safe, else a new one),
returned in the response header and attached to every log line. Code inside a request
records spans with `span("name", **attributes)`; the middleware stores them with the
request's root span in `request_traces`.
"""

from __future__ import annotations

import contextvars
import json
import logging
import re
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id", default=None
)
_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


def new_request_id(incoming: str | None) -> str:
    return incoming if incoming and _SAFE_ID.match(incoming) else uuid.uuid4().hex


@dataclass
class Span:
    name: str
    start_ms: float
    duration_ms: float = 0.0
    attributes: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "start_ms": round(self.start_ms, 1),
            "duration_ms": round(self.duration_ms, 1),
            "attributes": self.attributes,
        }


class Tracer:
    """The spans of one request, timed from the request's start."""

    def __init__(self) -> None:
        self.t0 = time.perf_counter()
        self.spans: list[Span] = []

    def now_ms(self) -> float:
        return (time.perf_counter() - self.t0) * 1000

    def add(self, name: str, start_ms: float, duration_ms: float, **attributes: Any) -> None:
        self.spans.append(Span(name, start_ms, duration_ms, attributes))

    @contextmanager
    def span(self, name: str, **attributes: Any) -> Iterator[dict[str, Any]]:
        start = self.now_ms()
        attrs = dict(attributes)
        try:
            yield attrs
        except Exception as exc:
            attrs["error"] = type(exc).__name__
            raise
        finally:
            self.spans.append(Span(name, start, self.now_ms() - start, attrs))


tracer_var: contextvars.ContextVar[Tracer | None] = contextvars.ContextVar("tracer", default=None)


@contextmanager
def span(name: str, **attributes: Any) -> Iterator[dict[str, Any]]:
    """A span in the current request's trace (a no-op outside a request)."""
    tracer = tracer_var.get()
    if tracer is None:
        yield dict(attributes)
        return
    with tracer.span(name, **attributes) as attrs:
        yield attrs


class JsonFormatter(logging.Formatter):
    """One JSON object per line: time, level, logger, message, request_id and extras."""

    _STD = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "color_message"}

    def format(self, record: logging.LogRecord) -> str:
        body: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "msg": record.getMessage(),
        }
        rid = request_id_var.get()
        if rid:
            body["request_id"] = rid
        for k, v in vars(record).items():
            if k not in self._STD and not k.startswith("_"):
                body[k] = v
        if record.exc_info:
            body["exc"] = self.formatException(record.exc_info)
        return json.dumps(body, default=str)


def configure_logging(json_logs: bool = True, level: int = logging.INFO) -> None:
    handler = logging.StreamHandler()
    if json_logs:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers[:] = []
        logging.getLogger(name).propagate = True
    logging.getLogger("uvicorn.access").disabled = True  # the middleware logs each request
