"""Web research specialist powered by Gemini Google Search grounding."""
import logging

from google import genai
from google.genai import types

from config import GEMINI_MODEL, get_api_key
from gemini_resilience import generate_content, redact_error_detail

logger = logging.getLogger(__name__)


def search_agent(question: str) -> dict:
    """Answer a question with Google Search grounding and return source URLs."""
    try:
        # Keep client creation inside the try block so configuration failures are
        # reported through the same safe diagnostic path as provider failures.
        client = genai.Client(api_key=get_api_key())
        response = generate_content(
            client,
            model=GEMINI_MODEL,
            contents=(
                "ابحث عن معلومات موثوقة وحديثة للإجابة عن السؤال. "
                "ميّز بين الحقائق والاستنتاجات، ولا تختلق مصادر. "
                "أرفق المصادر التي استخدمتها إن توفرت.\n\n"
                + question
            ),
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())]
            ),
        )
        answer = response.text or "لم يتم العثور على إجابة واضحة."
        sources = []
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            metadata = getattr(candidates[0], "grounding_metadata", None)
            for chunk in (getattr(metadata, "grounding_chunks", None) or []):
                web = getattr(chunk, "web", None)
                uri = getattr(web, "uri", None) if web else None
                title = getattr(web, "title", None) if web else None
                if uri:
                    item = f"{title or uri}: {uri}"
                    if item not in sources:
                        sources.append(item)
        return {"answer": answer, "searched": bool(sources), "sources": sources}
    except Exception as exc:
        detail = redact_error_detail(exc)
        logger.error("Web search agent failed (%s): %s", type(exc).__name__, detail)
        return {
            "answer": (
                "تعذر إجراء البحث عبر الويب حالياً. "
                "تفحّص التفاصيل التقنية أدناه لمعرفة سبب المشكلة."
            ),
            "searched": False,
            "sources": [],
            "error": detail,
            "error_type": type(exc).__name__,
        }
