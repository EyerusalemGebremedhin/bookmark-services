import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_URL_LENGTH = 2000

_SCHEME_RE = re.compile(r"^(?P<scheme>https?)://(?P<rest>.*)$", re.IGNORECASE)


def normalize_url(url: str) -> str:
    trimmed = url.strip()
    lowered = trimmed.lower()
    if lowered.startswith("https://"):
        scheme = "https"
        rest = trimmed[len("https://") :]
    elif lowered.startswith("http://"):
        scheme = "http"
        rest = trimmed[len("http://") :]
    else:
        raise ValueError("URL must start with http:// or https://")
    authority, separator, path = rest.partition("/")
    if separator:
        path = "/" + path
    else:
        path = ""
    if "@" in authority:
        host = authority.rpartition("@")[2]
    else:
        host = authority
    if ":" in host and not host.startswith("["):
        hostname, _, port = host.partition(":")
        host = f"{hostname.lower()}:{port}"
    else:
        host = host.lower()
    if not host.split(":", 1)[0]:
        raise ValueError("URL must have a non-empty host")
    return f"{scheme}://{host}{path}"


class BookmarkBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BookmarkCreate(BookmarkBase):
    url: str = Field(..., description="Bookmark URL (http:// or https://, max 2000 chars)")

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("must be a string")
        if not value.strip():
            raise ValueError("must not be empty")
        if any(ch in value for ch in ("\x00", "\r", "\n", "\t")):
            raise ValueError("must not contain control characters")
        if len(value) > MAX_URL_LENGTH:
            raise ValueError(f"must be at most {MAX_URL_LENGTH} characters")
        try:
            return normalize_url(value)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc


class BookmarkRead(BookmarkBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: str
    url: str
    created_at: datetime