"""Central settings, read from environment variables (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DB_PATH = ROOT / "data" / "crm.db"
POLICY_PATH = ROOT / "data" / "sales_policy.md"
CHROMA_DIR = ROOT / "data" / "chroma"

# "provider:model". Any chat model that supports tool calling works.
CHAT_MODEL = os.getenv("CHAT_MODEL", "groq:llama-3.3-70b-versatile")
# Embeddings for the sales-policy RAG.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
