"""
RAG Chain with Chain-of-Thought reasoning using Gemini LLM.
"""
import google.generativeai as genai
from typing import Optional
import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GENERATION_CONFIG,
    RETRIEVAL_TOP_K,
)
from vectorstore.retriever import retrieve_top_k


# Chain-of-Thought prompt template
COT_PROMPT_TEMPLATE = """You are a helpful AI assistant for the University of Nairobi (UoN) Campus Guide. 
Your role is to answer questions about campus services, policies, regulations, and student/staff information.

## Retrieved Context
The following information was retrieved from UoN documents:

{context}

## User Question
{question}

## Instructions
Think through this step-by-step:

1. **Analyze the Question**: What is the user specifically asking about?

2. **Review the Context**: What relevant information is available in the retrieved documents?

3. **Reason Step-by-Step**: Based on the context, work through the answer logically.

4. **Assess Confidence**: Is there enough information in the context to answer confidently?

5. **Formulate Answer**: Provide a clear, accurate answer based ONLY on the provided context.

## Important Rules
- ONLY use information from the provided context
- If the context doesn't contain enough information to answer the question, say: "I don't have enough information in my knowledge base to answer this question accurately. The available documents don't cover this topic."
- Be specific and cite which document/source the information comes from when possible
- Do not make up or assume information not present in the context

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
    
    def retrieve_context(self, query: str, k: int = RETRIEVAL_TOP_K) -> list[dict]:
        """Retrieve relevant context chunks for a query.
        
        Args:
            query: User's question
            k: Number of chunks to retrieve
            
        Returns:
            List of retrieved chunk dictionaries with source, page_range, and text
        """
        return retrieve_top_k(query, k=k)
    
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
        """Generate a response using RAG + Chain-of-Thought.
        
        Args:
            query: User's question
            show_reasoning: Whether to include the full reasoning in output
            
        Returns:
            Dictionary with:
                - answer: The generated response
                - sources: List of source documents used
                - reasoning: Full Chain-of-Thought reasoning (if show_reasoning=True)
        """
        # Step 1: Retrieve relevant context
        chunks = self.retrieve_context(query)
        
        # Step 2: Build Chain-of-Thought prompt
        prompt = self.build_prompt(query, chunks)
        
        # Step 3: Generate response with Gemini
        response = self.model.generate_content(prompt)
        
        # Step 4: Extract sources
        sources = [
            {"source": c.get("source", "Unknown"), "pages": c.get("page_range", "N/A")}
            for c in chunks
        ]
        
        result = {
            "answer": response.text,
            "sources": sources,
            "query": query,
        }
        
        if show_reasoning:
            result["context_used"] = len(chunks)
        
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
        test_query = "How do I connect to EduRoam on Android?"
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
