"""
Settings for my debates work, in one place.
Values can be overridden with environment variables (e.g. in a .env file).
"""
import os
from datetime import date
from pathlib import Path
from pymongo import MongoClient

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

ROOT = Path(__file__).resolve().parents[2]          # the repository root
if load_dotenv is not None:
    load_dotenv(ROOT / ".env")

# MongoDB
# The team's MongoDB (database/nosql/compose.yaml) listens on port 27018
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27018")
MONGO_DB = os.getenv("MONGO_DB", "ask_the_dail")

# Oireachtas API
API_BASE = os.getenv("OIREACHTAS_API_BASE", "https://api.oireachtas.ie/v1")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "60"))        # seconds
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "4"))
PAUSE_BETWEEN_REQUESTS = float(os.getenv("PAUSE_BETWEEN_REQUESTS", "0.5"))
PAGE_SIZE = 500                                                  # records per API request
API_MAX = 10000                                                  # most results one API query returns

# Scope: the current (34th) Dáil, from its first sitting to the run date
WINDOW_START = os.getenv("WINDOW_START", "2024-12-18")
def window_end():
    return os.getenv("WINDOW_END") or date.today().isoformat()

# Cleaning
MIN_WORDS = 8          # shorter speeches are interjections ("Hear, hear.")
CHUNK_WORDS = 200      # all-MiniLM-L6-v2 reads about 256 word-pieces, roughly 200 words

# AI search
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# Output folders
FIGURES = ROOT / "results" / "figures"
OUTPUTS = ROOT / "results" / "outputs"
PROCESSED = ROOT / "data" / "processed"
SAMPLE = ROOT / "data" / "sample"
