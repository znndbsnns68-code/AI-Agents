"""Configuration for the AI-Agents project."""
import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

def get_api_key() -> str:
    """Return the API key or raise a helpful setup error."""
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "لم يتم العثور على GEMINI_API_KEY. أضف المفتاح إلى ملف .env "
            "أو إلى متغيرات البيئة قبل تشغيل النظام."
        )
    return GEMINI_API_KEY
