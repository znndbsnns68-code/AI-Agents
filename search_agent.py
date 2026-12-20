
from google import genai
from google.genai import types
from config import GEMINI_API_KEY

client = genai.Client(api_key=GEMINI_API_KEY)


def search_agent(question):

    try:
        print("جاري البحث عبر Google Search...")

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

        print("\nنتيجة البحث:")
        print(response.text)

        metadata = response.candidates[0].grounding_metadata

        if metadata and metadata.grounding_chunks:
            print("\nالمصادر:")
            for chunk in metadata.grounding_chunks:
                if chunk.web:
                    print(chunk.web.title)
                    print(chunk.web.uri)

        return response.text

    except Exception as e:
        print("\nتعذر البحث المباشر.")
        print("سيتم استخدام Gemini بدون بحث.")

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=question
        )

        print("\nإجابة Gemini:")
        print(response.text)

        return response.text
