import os
from pathlib import Path

from dotenv import load_dotenv

_here = Path(__file__).parent      # backend/app/
_backend = _here.parent            # backend/
_root = _backend.parent            # cold_outreach/

load_dotenv(_root / ".env")
load_dotenv(_backend / ".env")
load_dotenv()

APOLLO_API_KEY: str = os.environ.get("APOLLO_API_KEY", "UuY9OYXAEBE0A38h790SnA")
OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
SENDGRID_API_KEY: str = os.environ.get("SENDGRID_API_KEY", "")
FROM_EMAIL: str = os.environ.get("FROM_EMAIL", "")
FROM_NAME: str = os.environ.get("FROM_NAME", "")

OPENAI_EMAIL_MODEL: str = os.environ.get("OPENAI_EMAIL_MODEL", "gpt-4o")
OPENAI_RESEARCH_MODEL: str = os.environ.get("OPENAI_RESEARCH_MODEL", "gpt-4o-mini")

DATABASE_URL: str = os.environ.get(
    "DATABASE_URL",
    f"sqlite:///{_backend / 'state' / 'outreach.db'}"
)

BACKEND_DIR = _backend
CACHE_DIR = _backend / "cache"
OUTPUT_DIR = _backend / "output"
FIXTURES_DIR = _backend / "fixtures"
