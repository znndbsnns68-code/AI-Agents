"""Resilient Gemini calls with bounded retries and a configurable fallback model."""
import logging
import re
import time

from config import GEMINI_FALLBACK_MODEL, GEMINI_MODEL

logger = logging.getLogger(__name__)
_RETRYABLE_CODES = {429, 500, 502, 503, 504}
_MAX_RETRIES = 2
_BASE_DELAY_SECONDS = 1


def _status_code(exc):
    for candidate in (
        getattr(exc, "code", None),
        getattr(exc, "status_code", None),
        getattr(getattr(exc, "response", None), "status_code", None),
    ):
        try:
            if candidate is not None:
                return int(candidate)
        except (TypeError, ValueError):
            pass
    match = re.search(r"\\b(429|500|502|503|504)\\b", str(exc))
    return int(match.group(1)) if match else None


def _is_retryable(exc):
    code = _status_code(exc)
    if code in _RETRYABLE_CODES:
        return True
    message = str(exc).lower()
    return any(term in message for term in (
        "temporarily unavailable", "high demand", "resource exhausted",
        "deadline exceeded", "service unavailable",
    ))


def generate_content(client, contents, config=None, model=None):
    """Generate content; retry transient provider errors, then try fallback."""
    primary = (model or GEMINI_MODEL).strip()
    fallback = (GEMINI_FALLBACK_MODEL or "").strip()
    request = {"contents": contents}
    if config is not None:
        request["config"] = config

    last_error = None
    for attempt in range(_MAX_RETRIES + 1):
        try:
            return client.models.generate_content(model=primary, **request)
        except Exception as exc:
            last_error = exc
            if not _is_retryable(exc):
                raise
            if attempt < _MAX_RETRIES:
                delay = _BASE_DELAY_SECONDS * (2 ** attempt)
                logger.warning(
                    "Gemini model %s returned a temporary error (%s); retrying in %ss",
                    primary, _status_code(exc), delay,
                )
                time.sleep(delay)

    if fallback and fallback != primary:
        logger.warning("Primary Gemini model unavailable; trying fallback model %s", fallback)
        try:
            return client.models.generate_content(model=fallback, **request)
        except Exception as fallback_error:
            logger.exception("Gemini fallback model %s also failed", fallback)
            raise fallback_error from last_error

    raise last_error
