import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

API_KEY = os.getenv("AVALAI_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.avalai.ir/v1")
MODEL = os.getenv("LLM_MODEL", "gpt-4o")
MAX_STEPS = 4

if not API_KEY:
    raise ValueError("AVALAI_API_KEY not found. Check your .env file.")


