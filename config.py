import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project dir first, then fallback to CWD
load_dotenv(Path(__file__).parent / ".env")
load_dotenv()

APOLLO_API_KEY: str = os.environ.get("APOLLO_API_KEY", "UuY9OYXAEBE0A38h790SnA")
OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
SENDGRID_API_KEY: str = os.environ.get("SENDGRID_API_KEY", "")
FROM_EMAIL: str = os.environ.get("FROM_EMAIL", "")
FROM_NAME: str = os.environ.get("FROM_NAME", "")

# gpt-4o for email quality; gpt-4o-mini is fine for research summaries
OPENAI_EMAIL_MODEL: str = os.environ.get("OPENAI_EMAIL_MODEL", "gpt-4o")
OPENAI_RESEARCH_MODEL: str = os.environ.get("OPENAI_RESEARCH_MODEL", "gpt-4o-mini")

PROJECT_DIR = Path(__file__).parent
CACHE_DIR = PROJECT_DIR / "cache"
OUTPUT_DIR = PROJECT_DIR / "output"
FIXTURES_DIR = PROJECT_DIR / "fixtures"
