"""Gemini-backed executor for the provider-independent agent contracts."""
from config import GEMINI_MODEL, get_api_key
from gemini_resilience import generate_content


class GeminiAgentExecutor:
    """Execute one agent definition through the existing configured Gemini client."""

    def __init__(self, client=None):
        self._client = client

    def _get_client(self):
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=get_api_key())
        return self._client

    def __call__(self, agent, task, previous_results):
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task must not be empty")

        context_parts = []
        for result in previous_results:
            if result.succeeded and result.content:
                context_parts.append(
                    f"نتيجة {result.agent_id}:\\n{result.content[:4000]}"
                )
        prior_context = "\\n\\n".join(context_parts) or "لا توجد نتائج سابقة."

        prompt = (
            f"أنت {agent.name} ضمن منصة AI Agents Hub.\\n"
            f"دورك: {agent.role}.\\n"
            f"وصفك: {agent.description}\\n"
            f"تعليماتك: {agent.instructions}\\n\\n"
            f"مهمة المستخدم:\\n{task.strip()}\\n\\n"
            f"السياق والنتائج السابقة:\\n{prior_context}\\n\\n"
            "أنجز المهمة ضمن دورك. لا تدّع استخدام أدوات أو مصادر أو تنفيذ "
            "إجراءات لم تحدث فعلاً. إذا كانت المعلومات غير مؤكدة فاذكر ذلك. "
            "أجب بلغة المستخدم وبصياغة واضحة."
        )
        response = generate_content(
            self._get_client(),
            model=GEMINI_MODEL,
            contents=prompt,
        )
        answer = getattr(response, "text", None)
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Gemini returned an empty response")
        return answer.strip()
