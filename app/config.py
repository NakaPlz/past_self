from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

DATA_DIR = Path(os.getenv("PASTSELF_DATA_DIR", ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
CORPUS_PATH = DATA_DIR / "corpus.jsonl"
META_PATH = DATA_DIR / "meta.json"

SUBQ_API_KEY = os.getenv("SUBQ_API_KEY", "")
SUBQ_BASE_URL = os.getenv("SUBQ_BASE_URL", "https://api.subq.ai/v1")
SUBQ_MODEL = os.getenv("SUBQ_MODEL", "subq-savant-1.4")

# Savant reads up to 4M tokens in one request. Leave headroom for the
# instructions, the question and the answer.
MODEL_CONTEXT_TOKENS = 4_000_000
DEFAULT_CONTEXT_BUDGET = 3_600_000

# Rough token estimate, calibrated against Savant's tokenizer (~3.3 chars/token
# on mixed English/Spanish archives). Slightly conservative on purpose.
CHARS_PER_TOKEN = 3.3


def ensure_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
