#!/usr/bin/env python3
"""
UoN AI Campus Guide - Interactive RAG + Chain-of-Thought Demo

An AI-powered assistant for answering questions about the University of Nairobi
using RAG (Retrieval-Augmented Generation) with Chain-of-Thought reasoning.
"""
import sys


def main():
    """Run the interactive RAG demo."""
    print("=" * 60)
    print("🎓 UoN AI Campus Guide")
    print("   RAG + Chain-of-Thought Reasoning Demo")
    print("=" * 60)
    
    # Import here to catch API key errors early
    try:
        from rag import RAGChain
        chain = RAGChain()
        print("\n✅ RAG Chain initialized successfully!")
    except ValueError as e:
        print(f"\n❌ Setup Error: {e}")
        print("\n📋 Quick Fix:")
        print("   export GEMINI_API_KEY='your-api-key'")
        print("   uv run main.py")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error initializing RAG Chain: {e}")
        sys.exit(1)
    
    print("\n📖 Ask any question about UoN policies, services, or campus life.")
    print("   Type 'quit' or 'exit' to stop.\n")
    print("-" * 60)
    
    while True:
        try:
            # Get user input
            query = input("\n🔹 Your Question: ").strip()
            
            if not query:
                continue
            
            if query.lower() in ("quit", "exit", "q"):
                print("\n👋 Goodbye! Thanks for using UoN AI Campus Guide.")
                break
            
            print("\n⏳ Retrieving context and reasoning...")
            
            # Generate response
            result = chain.generate_response(query)
            
            # Display sources
            print("\n📚 Sources Referenced:")
            for i, src in enumerate(result["sources"], 1):
                print(f"   {i}. {src['source']} (Pages: {src['pages']})")
            
            # Display answer
            print("\n💡 Answer:")
            print("-" * 40)
            print(result["answer"])
            print("-" * 40)
            
        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("   Please try again with a different question.")


if __name__ == "__main__":
    main()
