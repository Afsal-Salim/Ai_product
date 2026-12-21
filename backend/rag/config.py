import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    BASE_DIR = Path(__file__).resolve().parent
    DB_NAME = os.getenv("DB_NAME", "nexus.db")
    DB_PATH = BASE_DIR / DB_NAME
    GENERATED_DOCUMENTS_DIR = BASE_DIR / "generated_documents"
    API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY2")
    MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    DEBUG = os.getenv("RAG_DEBUG", "").strip().lower() in {"1", "true", "yes"}


settings = Settings()
