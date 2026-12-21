"""Web research specialist powered by Gemini Google Search grounding."""
from google import genai
from google.genai import types
from config import GEMINI_MODEL, get_api_key
from gemini_resilience import generate_content

def search_agent(question: str) -> dict:
    client = genai.Client(api_key=get_api_key())
    try:
        response = generate_content(client,
            model=GEMINI_MODEL,
            contents=(
                "ابحث عن معلومات موثوقة وحديثة للإجابة عن السؤال. "
                "ميّز بين الحقائق والاستنتاجات، ولا تختلق مصادر.\n\n"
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
        return {
            "answer": "تعذر إجراء البحث عبر الويب حالياً. تحقق من الاتصال ومفتاح Gemini ثم أعد المحاولة.",
            "searched": False,
            "sources": [],
            "error": str(exc),
        }
