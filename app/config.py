import os

from dotenv import load_dotenv

load_dotenv()

PORT: int = int(os.getenv("PORT", "8000"))
APP_ENV: str = os.getenv("APP_ENV", "development")
