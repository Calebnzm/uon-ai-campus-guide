"""
RAG Configuration for Gemini LLM and Chain-of-Thought reasoning.
"""
import os

# Gemini API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-3-flash-preview"

# Generation parameters
GENERATION_CONFIG = {
    "temperature": 0.3,  # Lower for more focused reasoning
    "top_p": 0.9,
    "top_k": 40,
    "max_output_tokens": 2048,
}

# Retrieval settings
RETRIEVAL_TOP_K = 5  # Number of chunks to retrieve
CONFIDENCE_THRESHOLD = 0.7  # Threshold for "I don't know" responses

# Paths (relative to project root)
INDEX_FILE = "vectorstore/uon_faiss.index"
META_FILE = "vectorstore/uon_metadata.json"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
