import os

from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
ALLOW_PAID_MODELS = os.getenv("ALLOW_PAID_MODELS", "false").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta/muse-ember-1.1:free").strip()
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
