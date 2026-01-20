#!/usr/bin/env python3
"""
UoN AI Campus Guide - Flask Backend Server

A REST API server for the Chain-of-Thought RAG system with authentication.
"""
import os
from datetime import timedelta

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity

from auth import db, auth_bp

app = Flask(__name__)
CORS(app)

# Configuration
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///users.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev-secret-change-in-production")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=24)

# Initialize extensions
db.init_app(app)
jwt = JWTManager(app)

# Register auth blueprint
app.register_blueprint(auth_bp)

# Create database tables
with app.app_context():
    db.create_all()

# Initialize RAG Chain lazily to handle startup errors gracefully
_rag_chain = None


def get_rag_chain():
    """Get or initialize the RAG chain instance."""
    global _rag_chain
    if _rag_chain is None:
        from rag import RAGChain
        _rag_chain = RAGChain()
    return _rag_chain


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy"})


@app.route("/api/inference", methods=["POST"])
@jwt_required()
def inference():
    """
    Chain-of-Thought inference endpoint (protected).
    
    Headers:
        Authorization: Bearer <access_token>
    
    Request Body:
        {
            "query": "Your question here",
            "show_reasoning": true  // optional, defaults to true
        }
    
    Response:
        {
            "answer": "...",
            "sources": [...],
            "query": "...",
            "context_used": {...}  // when show_reasoning is true
        }
    """
    # Get current user from JWT
    current_user = get_jwt_identity()
    
    # Validate request
    if not request.is_json:
        return jsonify({
            "error": "Content-Type must be application/json"
        }), 400
    
    data = request.get_json()
    
    # Validate required fields
    if "query" not in data or not data["query"]:
        return jsonify({
            "error": "Missing required field: 'query'"
        }), 400
    
    query = data["query"].strip()
    show_reasoning = data.get("show_reasoning", True)
    
    try:
        # Get RAG chain and generate response
        chain = get_rag_chain()
        result = chain.generate_response(query, show_reasoning=show_reasoning)
        result["user"] = current_user
        return jsonify(result)
    
    except ValueError as e:
        # API key or configuration errors
        return jsonify({
            "error": "Configuration error",
            "message": str(e)
        }), 500
    
    except Exception as e:
        # General errors
        return jsonify({
            "error": "Inference failed",
            "message": str(e)
        }), 500


if __name__ == "__main__":
    print("=" * 60)
    print("🎓 UoN AI Campus Guide - Flask Backend Server")
    print("=" * 60)
    
    # Pre-initialize RAG chain to catch errors early
    try:
        print("\n⏳ Initializing RAG Chain...")
        get_rag_chain()
        print("✅ RAG Chain initialized successfully!")
    except ValueError as e:
        print(f"\n❌ Setup Error: {e}")
        print("\n📋 Quick Fix:")
        print("   export GEMINI_API_KEY='your-api-key'")
        print("   uv run python app.py")
        exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        exit(1)
    
    print("\n🚀 Starting server on http://localhost:5000")
    print("\n📋 Endpoints:")
    print("   POST /api/auth/register - Register new user")
    print("   POST /api/auth/login    - Login and get JWT token")
    print("   POST /api/inference     - Chain-of-thought (requires auth)")
    print("   GET  /api/health        - Health check")
    print("-" * 60)
    
    app.run(host="0.0.0.0", port=5000, debug=True)
