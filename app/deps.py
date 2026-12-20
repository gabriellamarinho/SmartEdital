from functools import lru_cache

from app.core.llmClient import LLMClient
from app.core.ragEngine import RAGEngine


@lru_cache(maxsize=1)
def get_llm() -> LLMClient:
    return LLMClient()


@lru_cache(maxsize=1)
def get_rag() -> RAGEngine:
    return RAGEngine()