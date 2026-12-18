"""RAG over the sales policy (day 4).

- Splits the policy by markdown headings, so each chunk is one complete section.
- Stores embeddings in Chroma on disk (data/chroma), so you embed once, not every run.
- If no embeddings API key is set, falls back to simple keyword scoring so the lab still runs for free.
"""
import os
import re

from langchain_text_splitters import MarkdownHeaderTextSplitter

from app.config import CHROMA_DIR, EMBEDDING_MODEL, POLICY_PATH

_store = None


def _load_chunks():
    splitter = MarkdownHeaderTextSplitter(headers_to_split_on=[("#", "title"), ("##", "section")])
    return splitter.split_text(POLICY_PATH.read_text(encoding="utf-8"))


def _use_embeddings() -> bool:
    provider = EMBEDDING_MODEL.split(":")[0] if ":" in EMBEDDING_MODEL else "openai"
    return bool(os.getenv(f"{provider.upper()}_API_KEY"))


def _get_store():
    global _store
    if _store is None:
        from langchain.embeddings import init_embeddings
        from langchain_chroma import Chroma

        model = EMBEDDING_MODEL if ":" in EMBEDDING_MODEL else f"openai:{EMBEDDING_MODEL}"
        embeddings = init_embeddings(model)
        if CHROMA_DIR.exists() and any(CHROMA_DIR.iterdir()):
            _store = Chroma(persist_directory=str(CHROMA_DIR), embedding_function=embeddings)
        else:
            _store = Chroma.from_documents(_load_chunks(), embeddings, persist_directory=str(CHROMA_DIR))
    return _store


def _keyword_search(query: str, k: int):
    words = set(re.findall(r"\w+", query.lower()))
    scored = []
    for doc in _load_chunks():
        text = (doc.metadata.get("section", "") + " " + doc.page_content).lower()
        score = sum(1 for w in words if len(w) > 2 and w in text)
        scored.append((score, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc for score, doc in scored[:k] if score > 0]


def search_policy(query: str, k: int = 2) -> str:
    """Return the k most relevant policy sections, labeled with their section name."""
    docs = _get_store().similarity_search(query, k=k) if _use_embeddings() else _keyword_search(query, k)
    if not docs:
        return "No relevant section found in the sales policy."
    return "\n\n".join(f"[{d.metadata.get('section', 'Policy')}]\n{d.page_content}" for d in docs)
