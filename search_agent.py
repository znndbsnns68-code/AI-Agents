
from google import genai
from google.genai import types
from config import GEMINI_API_KEY

client = genai.Client(api_key=GEMINI_API_KEY)


def search_agent(question):

    print("جاري البحث عبر Google Search...")

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=question,
            config=types.GenerateContentConfig(
                tools=[
                    types.Tool(
                        google_search=types.GoogleSearch()
                    )
                ]
            )
        )

        answer = response.text or "لم يتم العثور على إجابة."

        metadata = response.candidates[0].grounding_metadata

        if metadata and metadata.grounding_chunks:
            print("\nمصادر البحث:")
            for chunk in metadata.grounding_chunks:
                if chunk.web:
                    print(chunk.web.title)
                    print(chunk.web.uri)

            return {
                "answer": answer,
                "searched": True
            }

        return {
            "answer": answer,
            "searched": False
        }

    except Exception as e:
        print("تعذر البحث المباشر.")
        print("سبب الخطأ:", str(e))

        return {
            "answer": "تعذر إجراء البحث المباشر حالياً. يرجى المحاولة لاحقاً.",
            "searched": False
        }
