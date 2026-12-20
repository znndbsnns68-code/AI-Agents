
from google import genai
from config import GEMINI_API_KEY
from search_agent import search_agent

client = genai.Client(api_key=GEMINI_API_KEY)

# ذاكرة المحادثة
conversation_history = []


def run_agent(prompt):

    # تحديد ما إذا كان السؤال يحتاج إلى بحث
    decision = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"""
        حدد هل السؤال يحتاج إلى بحث عن معلومات حديثة من الإنترنت.

        أجب بكلمة واحدة فقط:
        SEARCH إذا كان يحتاج إلى معلومات حديثة أو أخبار أو أسعار حالية.
        CHAT إذا كان سؤالاً عادياً أو شرحاً عاماً.

        السؤال: {prompt}
        """
    )

    if "SEARCH" in decision.text.upper():

        print("تم اختيار وكيل البحث...")

        answer = search_agent(prompt)

        conversation_history.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        conversation_history.append({
            "role": "model",
            "parts": [{"text": answer}]
        })

        return answer

    # المحادثة العادية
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
