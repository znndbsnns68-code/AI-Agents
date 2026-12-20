
from google import genai
from config import GEMINI_API_KEY
from search_agent import search_agent

client = genai.Client(api_key=GEMINI_API_KEY)

# ذاكرة المحادثة
conversation_history = []


def run_agent(prompt):

    decision = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"""
حدد نوع السؤال.

أجب بكلمة واحدة فقط:
SEARCH إذا كان يحتاج إلى معلومات حديثة من الإنترنت.
CHAT إذا كان سؤالاً عادياً.

السؤال: {prompt}
"""
    )

    choice = decision.text.strip().upper()

    if choice == "SEARCH":

        print("اختيار وكيل البحث...")

        result = search_agent(prompt)
        answer = result["answer"]

        if not result["searched"]:
            print("تنبيه: لم يتم التحقق من المعلومات عبر الإنترنت.")

        conversation_history.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        conversation_history.append({
            "role": "model",
            "parts": [{"text": answer}]
        })

        return answer

    conversation_history.append({
        "role": "user",
        "parts": [{"text": prompt}]
    })

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=conversation_history
    )

    answer = response.text

    conversation_history.append({
        "role": "model",
        "parts": [{"text": answer}]
    })

    return answer
