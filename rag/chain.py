"""
RAG Chain with Chain-of-Thought reasoning using Gemini LLM.
"""
import google.generativeai as genai
from typing import Optional
import sys
import os


# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from maps.location_index import (
    resolve_location_query,
    interpret_location_results,
    generate_maps_link,
    get_or_build_location_index
)

from rag.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GENERATION_CONFIG,
    RETRIEVAL_TOP_K,
)
from vectorstore.retriever import retrieve_top_k


# Chain-of-Thought prompt template
COT_PROMPT_TEMPLATE = """You are a helpful AI assistant for the University of Nairobi (UoN) Campus Guide.

## Retrieved Context
The following information was retrieved from verified University of Nairobi sources.
This may include:
- Official university documents (policies, regulations, guides)
- Validated campus location data (buildings and directions)

Use ONLY the information provided below.

{context}

## User Question
{question}

## Instructions
Think step-by-step:

1. Identify whether the question requires document information, location information, or both.
2. Use ONLY the provided context.
3. If location details are provided, do NOT invent new directions or buildings.
4. Answer clearly and concisely.

## Important Rules
- Do NOT infer locations or directions unless explicitly provided in Location Context
- Do NOT fabricate policies or rules
- If information is insufficient, say so clearly

## Your Response
"""


class RAGChain:
    """RAG Chain with Chain-of-Thought reasoning."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the RAG chain with Gemini.
        
        Args:
            api_key: Gemini API key. Uses env var GEMINI_API_KEY if not provided.
        """
        self.api_key = api_key or GEMINI_API_KEY
        
        if not self.api_key:
            raise ValueError(
                "Gemini API key not found. Please set GEMINI_API_KEY environment variable "
                "or pass api_key to RAGChain constructor."
            )
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            generation_config=GENERATION_CONFIG
        )
        self.location_index, self.location_meta, self.location_model = (
            get_or_build_location_index()
        )
    
    def retrieve_context(self, query: str, k: int = RETRIEVAL_TOP_K) -> list[dict]:
        """Retrieve relevant context chunks for a query.
        
        Args:
            query: User's question
            k: Number of chunks to retrieve
            
        Returns:
            List of retrieved chunk dictionaries with source, page_range, and text
        """
        return retrieve_top_k(query, k=k)
    
    def build_augmented_context(
        self,
        doc_chunks: list[dict],
        location_decision: dict
    ) -> str:
        """
        Build a structured context combining document and location information.
        """
        parts = []

        # ---- Document context ----
        if doc_chunks:
            parts.append("## Document Context")
            parts.append(self.format_context(doc_chunks))

        # ---- Location context ----
        if location_decision["status"] == "MATCH":
            loc = location_decision["location"]
            parts.append("## Location Context")
            parts.append(
                f"Name: {loc['name']}\n"
                f"Campus: {loc['campus']}\n"
                f"Maps Link: {generate_maps_link(loc)}"
            )

            if loc.get("indoor_locations"):
                parts.append(
                    "Indoor Guidance:\n"
                    + str(loc["indoor_locations"])
                )

        return "\n\n".join(parts) if parts else "No relevant information found."

        
    def format_context(self, chunks: list[dict]) -> str:
        """Format retrieved chunks into a context string.
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            Formatted context string
        """
        if not chunks:
            return "No relevant documents found."
        
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.get("source", "Unknown")
            pages = chunk.get("page_range", "N/A")
            text = chunk.get("text", "")
            
            context_parts.append(
                f"### Document {i}\n"
                f"**Source**: {source}\n"
                f"**Pages**: {pages}\n"
                f"**Content**:\n{text}\n"
            )
        
        return "\n---\n".join(context_parts)
    
    def build_prompt(self, query: str, context: list[dict]) -> str:
        """Build the Chain-of-Thought prompt.
        
        Args:
            query: User's question
            context: Retrieved context chunks
            
        Returns:
            Formatted prompt string
        """
        formatted_context = self.format_context(context)
        return COT_PROMPT_TEMPLATE.format(
            context=formatted_context,
            question=query
        )
    
    def generate_response(self, query: str, show_reasoning: bool = True) -> dict:
        # ---- Step 1: Document retrieval ----
        doc_chunks = self.retrieve_context(query)

        # ---- Step 2: Location retrieval ----
        loc_results = resolve_location_query(
            query=query,
            index=self.location_index,
            meta=self.location_meta,
            model=self.location_model
        )
        loc_decision = interpret_location_results(loc_results)

        # ---- Step 3: Confidence gating ----
        has_docs = bool(doc_chunks)
        has_location = loc_decision["status"] == "MATCH"

        if not has_docs and not has_location:
            return {
                "answer": (
                    "I don't have enough information in my knowledge base "
                    "to answer this question accurately."
                ),
                "sources": [],
                "query": query
            }

        # ---- Step 4: Build hybrid context ----
        context = self.build_augmented_context(
            doc_chunks=doc_chunks,
            location_decision=loc_decision
        )

        prompt = COT_PROMPT_TEMPLATE.format(
            context=context,
            question=query
        )

        # ---- Step 5: Generate response ----
        response = self.model.generate_content(prompt)

        # ---- Step 6: Build sources ----
        sources = []

        if has_docs:
            sources.extend(
                {"source": c.get("source", "Unknown"), "pages": c.get("page_range", "N/A")}
                for c in doc_chunks
            )

        if has_location:
            sources.append(
                {"source": "Campus Location Database", "pages": "N/A"}
            )

        result = {
            "answer": response.text,
            "sources": sources,
            "query": query
        }

        if show_reasoning:
            result["context_used"] = {
                "documents": len(doc_chunks),
                "location_used": has_location
            }

        return result



# Interactive testing
if __name__ == "__main__":
    print("=" * 60)
    print("UoN AI Campus Guide - RAG + Chain-of-Thought Demo")
    print("=" * 60)
    
    try:
        chain = RAGChain()
        print("\n✓ RAG Chain initialized successfully!")
        
        # Test query
        test_query = "I need to get to the undergraduate lab. How do I get there?"
        print(f"\n📝 Test Query: {test_query}")
        print("-" * 40)
        
        result = chain.generate_response(test_query)
        
        print("\n📚 Sources Used:")
        for src in result["sources"]:
            print(f"  - {src['source']} (Pages: {src['pages']})")
        
        print("\n💡 Answer:")
        print(result["answer"])
        
    except ValueError as e:
        print(f"\n❌ Error: {e}")
        print("\nTo use this demo:")
        print("  export GEMINI_API_KEY='your-api-key'")
        print("  python rag/chain.py")
