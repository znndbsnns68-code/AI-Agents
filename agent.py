"""Main coordinator that routes requests to specialist agents."""
from google import genai
from config import GEMINI_MODEL, get_api_key
from gemini_resilience import generate_content
from search_agent import search_agent
from analysis_agent import analysis_agent
from coding_agent import coding_agent

_client = None
# Used only by the CLI/backwards-compatible callers. Streamlit passes a
# per-session history list to run_agent instead of sharing this module list.
conversation_history = []


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=get_api_key())
    return _client


def _classify(prompt: str) -> str:
    """Choose a specialist. Fall back to CHAT if classification fails."""
    response = _get_client().models.generate_content(
        model=GEMINI_MODEL,
        contents=(
            "صنّف طلب المستخدم في فئة واحدة فقط من: SEARCH, CODE, ANALYZE, CHAT.\n"
            "SEARCH: معلومات حديثة أو حقائق تحتاج إلى بحث ويب.\n"
            "CODE: كتابة البرامج أو شرحها أو تصحيحها.\n"
            "ANALYZE: تحليل أو مقارنة أو استدلال منظم.\n"
            "CHAT: المحادثة والأسئلة العامة.\n"
            "أعد اسم الفئة فقط.\n\nالطلب: " + prompt
        ),
    )
    parts = (response.text or "CHAT").strip().upper().strip(" .,:;`").split()
    route = parts[0] if parts else "CHAT"
    return route if route in {"SEARCH", "CODE", "ANALYZE", "CHAT"} else "CHAT"


def run_agent(prompt: str, history=None) -> str:
    """Run one request; an optional caller-owned history isolates sessions."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("يرجى كتابة سؤال أو طلب غير فارغ.")

    active_history = conversation_history if history is None else history
    if not isinstance(active_history, list):
        raise TypeError("history must be a list")

    route = _classify(prompt.strip())
    if route == "SEARCH":
        result = search_agent(prompt)
        answer = result["answer"]
        if result.get("sources"):
            answer += "\n\nالمصادر:\n" + "\n".join(result["sources"])
        elif not result.get("searched"):
            answer += "\n\nملاحظة: لم يتم إرفاق مصادر ويب مؤكدة."
    elif route == "CODE":
        answer = coding_agent(prompt)
    elif route == "ANALYZE":
        answer = analysis_agent(prompt)
    else:
        response = _get_client().models.generate_content(
            model=GEMINI_MODEL,
            contents=active_history[-12:] + [
                {"role": "user", "parts": [{"text": prompt}]}
            ],
        )
        answer = response.text or "لم أتمكن من إنشاء إجابة. حاول مرة أخرى."

    active_history.extend([
        {"role": "user", "parts": [{"text": prompt}]},
        {"role": "model", "parts": [{"text": answer}]},
    ])
    return answer


def reset_memory(history=None) -> None:
    """Clear a supplied session history or the CLI's default history."""
    target = conversation_history if history is None else history
    target.clear()
