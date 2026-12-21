"""Structured analysis specialist."""
from google import genai
from config import GEMINI_MODEL, get_api_key
from gemini_resilience import generate_content

def analysis_agent(question: str) -> str:
    client = genai.Client(api_key=get_api_key())
    response = generate_content(client,
        model=GEMINI_MODEL,
        contents=(
            "أنت وكيل التحليل في منظومة متعددة الوكلاء. "
            "حلّل الطلب بخطوات واضحة، واذكر الافتراضات والقيود، "
            "ولا تعرض التخمين على أنه حقيقة. أجب باللغة التي استخدمها المستخدم.\n\n"
            + question
        ),
    )
    return response.text or "لم أتمكن من إكمال التحليل."
