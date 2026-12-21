"""Resilient Gemini calls with bounded retries and a configurable fallback model."""
import logging
import os
import re
import time

# Keep this helper independent from config.py at import time. Streamlit Cloud can
# otherwise encounter an ImportError while modules are being initialized.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
GEMINI_FALLBACK_MODEL = os.getenv(
    "GEMINI_FALLBACK_MODEL", "gemini-3.8-flash"
).strip()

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
    match = re.search(r"(429|500|502|503|504)", str(exc))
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
    fallback = GEMINI_FALLBACK_MODEL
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


def friendly_error_message(exc):
    """Return a short Arabic message for common Gemini API failures."""
    code = _status_code(exc)
    if code in {500, 502, 503, 504}:
        return (
            "خدمة Gemini تواجه ضغطاً أو عطلاً مؤقتاً. "
            "أعدنا المحاولة تلقائياً، لكن تعذر إكمال الطلب الآن. حاول بعد قليل."
        )
    if code == 429:
        return (
            "وصلت خدمة Gemini إلى حد الاستخدام المؤقت. "
            "يرجى الانتظار قليلاً ثم إعادة المحاولة."
        )
    if code in {401, 403}:
        return "تعذر التحقق من صلاحية الوصول إلى Gemini. راجع إعدادات المفتاح والصلاحيات."
    return "تعذر تنفيذ الطلب حالياً. تحقق من الاتصال والإعدادات ثم حاول مجدداً."


def redact_error_detail(exc, max_length=400):
    """Return a bounded diagnostic string with common credential formats masked."""
    detail = str(exc) or type(exc).__name__
    detail = re.sub(r"AIza[0-9A-Za-z_-]{20,}", "[مخفي]", detail)
    detail = re.sub(
        r"(?i)(api[_-]?key|authorization|token|key)\\s*[:=]\\s*[\\\"']?([^\\\"'\\s,}]+)",
        r"\\1=[مخفي]",
        detail,
    )
    return detail[:max_length]
