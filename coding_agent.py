"""Programming specialist with explicit, isolated E2B execution support."""
import re

from google import genai
from config import GEMINI_MODEL, get_api_key
from gemini_resilience import generate_content
from src.execution.adapters import ExecutionDisabledError
from src.execution.manager import get_execution_manager


_PYTHON_BLOCK = re.compile(
    r"```(?:python|py)\s*\n(.*?)```", re.IGNORECASE | re.DOTALL
)
# A refusal/negative instruction always wins over a positive execution keyword.
# This intentionally errs on the side of NOT executing ambiguous requests.
_NEGATIVE_EXECUTION_INTENT = re.compile(
    r"(?:^|[\s،,.!?؛])(?:لا|لم|لن|ما)\s*"
    r"(?:(?:أريد|اريد|تريد|بدي)\s+)?(?:أن\s+)?"
    r"(?:(?:تقم|تقوم)\s+ب)?(?:ب)?(?:أ|ا)?"
    r"(?:تشغيل|تشغّل|تشغل|شغّل|شغل|تنفيذ|تنفّذ|تنفذ)"
    r"(?:\s+(?:الكود|الشيفرة|البرنامج|هذا|ه))?",
    re.IGNORECASE,
)
_NEGATIVE_ENGLISH_INTENT = re.compile(
    r"\b(?:don't|do\s+not|never|must\s+not|should\s+not)\s+"
    r"(?:run|execute|test)\b",
    re.IGNORECASE,
)
_EXECUTION_INTENT = re.compile(
    r"(?:شغّل|شغل|نفّذ|نفذ)(?:\s+(?:الكود|الشيفرة|البرنامج|هذا|ه))?|"
    r"(?:قم|قومي)\s+ب?تشغيل|"
    r"(?:اطلب|أطلب|يرجى|من\s+فضلك)\s+(?:من\s+الوكيل\s+)?"
    r"(?:أن\s+)?(?:يقوم\s+ب)?(?:تشغيل|تنفيذ)|"
    r"(?:أريد|اريد|أرغب|ارغب)\s+(?:أن\s+)?(?:يتم\s+)?"
    r"(?:تشغيل|تنفيذ)|"
    r"اختبر\s+(?:الكود|الشيفرة|البرنامج)|جرّب\s+تشغيل|"
    r"\b(?:run|execute)\b|\b(?:run|execute|test)\s+(?:it|this|the code)\b",
    re.IGNORECASE,
)

# The app owns sandbox lifecycle. Generated snippets must never create a
# second sandbox or implement a local fallback that could misreport success.
_DIRECT_SANDBOX_MANAGEMENT = re.compile(
    r"(?:^|\n)\s*(?:from\s+e2b_code_interpreter\s+import|"
    r"import\s+e2b_code_interpreter)|"
    r"\bSandbox\s*\(|\bE2B_API_KEY\b",
    re.IGNORECASE,
)


def _has_explicit_execution_intent(request: str) -> bool:
    """Return true only for a positive request, never for a negated one."""
    text = request or ""
    if _NEGATIVE_EXECUTION_INTENT.search(text) or _NEGATIVE_ENGLISH_INTENT.search(text):
        return False
    return bool(_EXECUTION_INTENT.search(text))


def coding_agent(request: str) -> str:
    """Generate a programming answer; generation itself never executes code."""
    client = genai.Client(api_key=get_api_key())
    response = generate_content(client,
        model=GEMINI_MODEL,
        contents=(
            "أنت وكيل برمجة ضمن منظومة AI-Agents. "
            "قدّم حلاً عملياً وآمناً، واشرح الملفات والتغييرات وطريقة الاختبار. "
            "إذا طلب المستخدم تشغيل الشيفرة، ضع كتلة Python واحدة فقط تحتوي منطق المهمة "
            "المطلوب، في كتلة مستقلة موسومة python. لا تستورد E2B ولا تنشئ Sandbox ولا تدِر "
            "دورة حياتها؛ التطبيق ينفذ الكتلة عبر ExecutionManager وE2B. لا تضف أي fallback "
            "محلي عند فشل التنفيذ. لا تدّعِ أنك شغّلت الكود أو اختبرته ما لم يحدث ذلك فعلاً. "
            "حافظ على لغة المستخدم.\n\n"
            + request
        ),
    )
    return response.text or "لم أتمكن من إنشاء حل برمجي."


def execute_generated_code_if_requested(request: str, answer: str):
    """Run one unambiguous Python block only after explicit positive user intent.

    ExecutionManager delegates exclusively to the configured external E2B
    adapter. This function never falls back to local execution.
    Returns None when execution was not requested.
    """
    if not _has_explicit_execution_intent(request):
        return None

    matches = _PYTHON_BLOCK.findall(answer or "")
    if not matches or not any(block.strip() for block in matches):
        return {"status": "no_python_code"}
    if len(matches) != 1:
        return {"status": "ambiguous_python_blocks"}

    source_code = matches[0].strip()
    if not source_code:
        return {"status": "no_python_code"}
    if _DIRECT_SANDBOX_MANAGEMENT.search(source_code):
        return {"status": "agent_managed_sandbox_code"}

    manager = get_execution_manager()
    if manager.is_disabled:
        raise ExecutionDisabledError(
            "تشغيل الكود غير مفعّل: تحقق من إعداد E2B_API_KEY في أسرار Streamlit."
        )

    return manager.execute(
        source_code,
        language="python",
        timeout_seconds=10,
    )


__all__ = [
    "coding_agent",
    "execute_generated_code_if_requested",
]
