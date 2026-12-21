"""Programming specialist. Produces code and explanations but does not execute it."""
from google import genai
from config import GEMINI_MODEL, get_api_key

def coding_agent(request: str) -> str:
    client = genai.Client(api_key=get_api_key())
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=(
            "أنت وكيل برمجة ضمن منظومة AI-Agents. "
            "قدّم حلاً عملياً وآمناً، واشرح الملفات والتغييرات وطريقة الاختبار. "
            "لا تدّعِ أنك شغّلت الكود أو اختبرته ما لم يحدث ذلك فعلاً. "
            "حافظ على لغة المستخدم.\n\n"
            + request
        ),
    )
    return response.text or "لم أتمكن من إنشاء حل برمجي."
