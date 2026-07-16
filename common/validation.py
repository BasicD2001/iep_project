"""Shared request-body validation helpers used by every service.

Kept dependency-free (no Flask import) so it can be unit tested in isolation
and reused by services that otherwise share nothing.
"""
import re

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
_OBJECT_ID_RE = re.compile(r"^[0-9a-fA-F]{24}$")


class ValidationError(Exception):
    """Raised by field checks below; carries the exact message the API must return."""

    def __init__(self, message):
        super().__init__(message)
        self.message = message


def require_field(body, field):
    """Raises ValidationError if `field` is absent or an empty string.

    Only an exact empty string counts as missing -- a whitespace-only value
    is considered present, matching the spec's "string length 0" rule.
    """
    if not isinstance(body, dict) or field not in body or body[field] == "":
        raise ValidationError(f"Field {field} is missing.")
    return body[field]


def is_valid_email(email):
    return isinstance(email, str) and bool(_EMAIL_RE.match(email))


def is_valid_object_id(value):
    return isinstance(value, str) and bool(_OBJECT_ID_RE.match(value))
