"""
Authentication module for UoN AI Campus Guide.
"""
from auth.models import db, User
from auth.routes import auth_bp

__all__ = ["db", "User", "auth_bp"]
