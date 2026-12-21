"""Configuration for the AI-Agents project."""
import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
# Current stable Flash fallback; can be overridden through environment/Streamlit secrets.
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.8-flash").strip()


def get_api_key() -> str:
    """Read the Gemini key from environment variables or Streamlit secrets."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip() or GEMINI_API_KEY

    if not api_key:
        try:
            import streamlit as st

            api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        except Exception:
            # Streamlit secrets are unavailable outside a configured app runtime.
            api_key = ""

    if not api_key:
        raise RuntimeError(
            "لم يتم العثور على GEMINI_API_KEY. أضف المفتاح إلى ملف .env "
            "أو إلى أسرار التطبيق أو متغيرات البيئة."
        )
    return api_key
