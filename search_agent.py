"""Web research specialist using a keyless DuckDuckGo search backend.

Search results are returned directly with their source URLs. This deliberately
avoids Gemini Google Search Grounding, which may be unavailable on free API
tiers and can exhaust the same Gemini quota used by the other agents.
"""
import logging

from ddgs import DDGS

logger = logging.getLogger(__name__)


def search_agent(question: str) -> dict:
    """Search the public web without consuming the Gemini API quota."""
    if not isinstance(question, str) or not question.strip():
        return {
            "answer": "يرجى كتابة عبارة أو سؤال للبحث.",
            "searched": False,
            "sources": [],
        }

    try:
        results = DDGS().text(question.strip(), max_results=8)
        results = list(results or [])
        if not results:
            return {
                "answer": (
                    "لم يعثر محرك البحث على نتائج مناسبة. "
                    "جرّب صياغة كلمات البحث بطريقة أخرى."
                ),
                "searched": False,
                "sources": [],
            }

        lines = ["عثر البحث على النتائج التالية:"]
        sources = []
        for index, item in enumerate(results, start=1):
            title = (item.get("title") or "نتيجة بدون عنوان").strip()
            url = (item.get("href") or "").strip()
            snippet = (item.get("body") or "").strip()
            lines.append(f"{index}. **{title}**")
            if snippet:
                lines.append(snippet)
            if url:
                source = f"{title}: {url}"
                if source not in sources:
                    sources.append(source)
        lines.append(
            "\nهذه نتائج بحث أولية؛ افتح المصادر للتحقق من التفاصيل "
            "وتاريخ النشر قبل الاعتماد عليها."
        )
        return {
            "answer": "\n\n".join(lines),
            "searched": bool(sources),
            "sources": sources,
        }
    except Exception as exc:
        logger.warning("Web search failed (%s)", type(exc).__name__)
        return {
            "answer": (
                "تعذر الاتصال بمحرك البحث الخارجي حالياً. "
                "قد تكون الخدمة مؤقتاً غير متاحة أو أن الاتصال محجوب."
            ),
            "searched": False,
            "sources": [],
            "error": type(exc).__name__,
            "error_type": type(exc).__name__,
        }
