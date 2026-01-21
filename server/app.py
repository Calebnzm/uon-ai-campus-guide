#!/usr/bin/env python3
"""
UoN AI Campus Guide - Flask Backend Server

A REST API server for the Chain-of-Thought RAG system with authentication.
"""
import os
from datetime import timedelta

import json

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity

from auth import db, auth_bp, User, ChatSession, ChatMessage

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*", "allow_headers": ["Content-Type", "Authorization"]}})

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


# ============================================================================
# Chat Session Endpoints
# ============================================================================

@app.route("/api/sessions", methods=["GET"])
@jwt_required()
def get_sessions():
    """Get all chat sessions for the current user."""
    current_user_email = get_jwt_identity()
    user = User.query.filter_by(email=current_user_email).first()

    if not user:
        return jsonify({"error": "User not found"}), 404

    sessions = ChatSession.query.filter_by(user_id=user.id).order_by(
        ChatSession.updated_at.desc()
    ).all()

    return jsonify({
        "sessions": [session.to_dict() for session in sessions]
    })


@app.route("/api/sessions", methods=["POST"])
@jwt_required()
def create_session():
    """Create a new chat session."""
    current_user_email = get_jwt_identity()
    user = User.query.filter_by(email=current_user_email).first()

    if not user:
        return jsonify({"error": "User not found"}), 404

    session = ChatSession(user_id=user.id, title="New Chat")
    db.session.add(session)
    db.session.commit()

    return jsonify(session.to_dict()), 201


@app.route("/api/sessions/<int:session_id>", methods=["DELETE"])
@jwt_required()
def delete_session(session_id):
    """Delete a chat session and all its messages."""
    current_user_email = get_jwt_identity()
    user = User.query.filter_by(email=current_user_email).first()

    if not user:
        return jsonify({"error": "User not found"}), 404

    session = ChatSession.query.filter_by(id=session_id, user_id=user.id).first()

    if not session:
        return jsonify({"error": "Session not found"}), 404

    message_count = len(session.messages)
    db.session.delete(session)
    db.session.commit()

    return jsonify({
        "message": "Session deleted",
        "deleted_messages": message_count
    })


@app.route("/api/sessions/<int:session_id>/messages", methods=["GET"])
@jwt_required()
def get_session_messages(session_id):
    """Get all messages for a specific session."""
    current_user_email = get_jwt_identity()
    user = User.query.filter_by(email=current_user_email).first()

    if not user:
        return jsonify({"error": "User not found"}), 404

    session = ChatSession.query.filter_by(id=session_id, user_id=user.id).first()

    if not session:
        return jsonify({"error": "Session not found"}), 404

    messages = ChatMessage.query.filter_by(session_id=session_id).order_by(
        ChatMessage.created_at.asc()
    ).all()

    return jsonify({
        "messages": [msg.to_dict() for msg in messages]
    })


# ============================================================================
# Inference Endpoint
# ============================================================================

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
            "session_id": 1,  // required - which chat session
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
    current_user_email = get_jwt_identity()
    user = User.query.filter_by(email=current_user_email).first()

    if not user:
        return jsonify({"error": "User not found"}), 404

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

    if "session_id" not in data:
        return jsonify({
            "error": "Missing required field: 'session_id'"
        }), 400

    query = data["query"].strip()
    session_id = data["session_id"]
    show_reasoning = data.get("show_reasoning", True)

    # Verify session belongs to user
    session = ChatSession.query.filter_by(id=session_id, user_id=user.id).first()
    if not session:
        return jsonify({"error": "Session not found"}), 404

    try:
        # Save user message
        user_message = ChatMessage(
            session_id=session_id,
            role="user",
            content=query
        )
        db.session.add(user_message)

        # Update session title if it's the first message
        if session.title == "New Chat":
            # Use first 50 chars of query as title
            session.title = query[:50] + ("..." if len(query) > 50 else "")

        db.session.commit()

        # Get RAG chain and generate response
        chain = get_rag_chain()
        result = chain.generate_response(query, show_reasoning=show_reasoning)

        # Save assistant message
        assistant_message = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=result.get("answer", ""),
            sources=json.dumps(result.get("sources", [])) if result.get("sources") else None
        )
        db.session.add(assistant_message)
        db.session.commit()

        result["user"] = current_user_email
        result["session_id"] = session_id
        return jsonify(result)

    except ValueError as e:
        # API key or configuration errors
        return jsonify({
            "error": "Configuration error",
            "message": str(e)
        }), 500

    except Exception as e:
        # General errors
        db.session.rollback()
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
