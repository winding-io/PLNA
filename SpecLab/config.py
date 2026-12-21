"""Shared paths and parameters. Credentials are read from .env, never from the repository."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

CORPUS_PATH = BASE_DIR / "corpus"
CHROMA_DB_PATH = BASE_DIR / "chroma_db"
COLLECTION_NAME = "speclab"
EMBEDDING_MODEL = "gemini-embedding-001"
MODELS = ["gemini-flash-latest", "gemini-pro-latest"]
TEMPERATURE = 0.2
SEARCH_K = 3
BATCH_SIZE = 16
