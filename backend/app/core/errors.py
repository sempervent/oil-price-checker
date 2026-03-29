from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class APIErrorBody(BaseModel):
    code: str
    message: str
    request_id: str | None = None
    details: dict[str, Any] | None = None


class APIErrorEnvelope(BaseModel):
    error: APIErrorBody
