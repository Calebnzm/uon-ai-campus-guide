"""
Authentication routes for register and login.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from auth.models import db, User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Register a new user.
    
    Request Body:
        {"email": "user@students.uonbi.ac.ke", "password": "..."}
    
    Returns:
        201: User created successfully
        400: Validation error
        409: Email already exists
    """
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
    
    data = request.get_json()
    email = data.get("email", "").lower().strip()
    password = data.get("password", "")
    
    # Validate email
    is_valid, error_msg = User.validate_email(email)
    if not is_valid:
        return jsonify({"error": error_msg}), 400
    
    # Validate password
    if not password or len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    
    # Check if user exists
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({"error": "Email already registered"}), 409
    
    # Create user
    user = User(email=email)
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({
        "message": "User registered successfully",
        "email": user.email
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Login and get JWT token.
    
    Request Body:
        {"email": "user@students.uonbi.ac.ke", "password": "..."}
    
    Returns:
        200: Login successful with access_token
        400: Validation error
        401: Invalid credentials
    """
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
    
    data = request.get_json()
    email = data.get("email", "").lower().strip()
    password = data.get("password", "")
    
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    
    # Find user
    user = User.query.filter_by(email=email).first()
    
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401
    
    # Create JWT token
    access_token = create_access_token(identity=user.email)
    
    return jsonify({
        "access_token": access_token,
        "email": user.email
    }), 200
