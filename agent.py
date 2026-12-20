
from google import genai
from config import GEMINI_API_KEY

client = genai.Client(api_key=GEMINI_API_KEY)

# ذاكرة المحادثة
conversation_history = []

def run_agent(prompt):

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
