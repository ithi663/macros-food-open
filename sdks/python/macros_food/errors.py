"""Exception hierarchy for the macros.food Python SDK."""

from __future__ import annotations

from typing import Any


class MacrosFoodError(Exception):
    """Base exception raised for all macros.food API and transport errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        body: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.body = body
        self.headers: dict[str, str] = headers or {}

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(message={self.message!r}, "
            f"status_code={self.status_code!r}, error_code={self.error_code!r})"
        )


class BadRequestError(MacrosFoodError):
    """Raised when the API rejects invalid parameters (HTTP 400 / 422)."""


class AuthenticationError(MacrosFoodError):
    """Raised when an API key is missing, invalid, or forbidden (HTTP 401 / 403)."""


class NotFoundError(MacrosFoodError):
    """Raised when a requested resource does not exist (HTTP 404)."""


class ConflictError(MacrosFoodError):
    """Raised on optimistic-concurrency stale revision or idempotency payload conflicts (HTTP 409)."""


class RateLimitError(MacrosFoodError):
    """Raised when per-minute RPM or daily API key quota is exceeded (HTTP 429)."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 429,
        error_code: str | None = None,
        retry_after: float | None = None,
        limit_rpm: int | None = None,
        daily_limit: int | None = None,
        resets_at_utc: str | None = None,
        body: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            body=body,
            headers=headers,
        )
        self.retry_after = retry_after
        self.limit_rpm = limit_rpm
        self.daily_limit = daily_limit
        self.resets_at_utc = resets_at_utc
