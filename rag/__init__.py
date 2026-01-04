"""
RAG module for Chain-of-Thought reasoning with Gemini LLM.
"""
from rag.chain import RAGChain
from rag.config import (
    GEMINI_MODEL,
    RETRIEVAL_TOP_K,
    GENERATION_CONFIG,
)

__all__ = ["RAGChain", "GEMINI_MODEL", "RETRIEVAL_TOP_K", "GENERATION_CONFIG"]
