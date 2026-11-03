import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    BASE_DIR = Path(__file__).resolve().parent
    DB_PATH = BASE_DIR / "nexus.db"
    API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY2")
    MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")


settings = Settings()
