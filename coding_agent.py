"""Programming specialist with explicit, isolated E2B execution support."""
import re

from google import genai
from config import GEMINI_MODEL, get_api_key
from gemini_resilience import generate_content
from src.execution.adapters import ExecutionDisabledError, ExecutionError
from src.execution.manager import get_execution_manager


_PYTHON_BLOCK = re.compile(r"```(?:python|py)\s*\n(.*?)```", re.IGNORECASE | re.DOTALL)
_EXECUTION_INTENT = re.compile(
    r"(?:شغّل|شغل|نفّذ|نفذ)(?:\\s+(?:الكود|الشيفرة|البرنامج|هذا|ه))?|"
    r"اختبر\\s+(?:الكود|الشيفرة|البرنامج)|جرّب\\s+تشغيل|"
    r"\\b(?:run|execute)\\b|\\b(?:run|execute|test)\\s+(?:it|this|the code)\\b",
    re.IGNORECASE,
)


def coding_agent(request: str) -> str:
    """Generate a programming answer; generation itself never executes code."""
    client = genai.Client(api_key=get_api_key())
    response = generate_content(client,
        model=GEMINI_MODEL,
        contents=(
            "أنت وكيل برمجة ضمن منظومة AI-Agents. "
            "قدّم حلاً عملياً وآمناً، واشرح الملفات والتغييرات وطريقة الاختبار. "
            "إذا طلب المستخدم تشغيل الشيفرة، ضع الشيفرة القابلة للتشغيل في كتلة "
            "مستقلة موسومة python. لا تدّعِ أنك شغّلت الكود أو اختبرته ما لم يحدث ذلك فعلاً. "
            "حافظ على لغة المستخدم.\n\n"
            + request
        ),
    )
    return response.text or "لم أتمكن من إنشاء حل برمجي."


def execute_generated_code_if_requested(request: str, answer: str):
    """Run the first fenced Python block only after explicit user execution intent.

    ExecutionManager fails closed and delegates exclusively to the configured
    external E2B adapter. This function never falls back to local execution.
    Returns None when execution was not requested.
    """
    if not _EXECUTION_INTENT.search(request or ""):
        return None

    match = _PYTHON_BLOCK.search(answer or "")
    if not match or not match.group(1).strip():
        return {"status": "no_python_code"}

    manager = get_execution_manager()
    if manager.is_disabled:
        raise ExecutionDisabledError(
            "تشغيل الكود غير مفعّل: تحقق من إعداد E2B_API_KEY في أسرار Streamlit."
        )

    return manager.execute(
        match.group(1).strip(),
        language="python",
        timeout_seconds=10,
    )


__all__ = [
    "coding_agent",
    "execute_generated_code_if_requested",
]
