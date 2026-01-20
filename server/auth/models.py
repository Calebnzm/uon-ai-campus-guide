"""
User model with email domain validation.
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import bcrypt

db = SQLAlchemy()

# Allowed email domain
ALLOWED_EMAIL_DOMAIN = "@students.uonbi.ac.ke"


class User(db.Model):
    """User model for authentication."""
    
    __tablename__ = "users"
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<User {self.email}>"
    
    def set_password(self, password: str) -> None:
        """Hash and set the password."""
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(
            password.encode("utf-8"), salt
        ).decode("utf-8")
    
    def check_password(self, password: str) -> bool:
        """Verify password against hash."""
        return bcrypt.checkpw(
            password.encode("utf-8"),
            self.password_hash.encode("utf-8")
        )
    
    @staticmethod
    def validate_email(email: str) -> tuple[bool, str]:
        """
        Validate email format and domain.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not email:
            return False, "Email is required"
        
        email = email.lower().strip()
        
        if not email.endswith(ALLOWED_EMAIL_DOMAIN):
            return False, f"Email must end with {ALLOWED_EMAIL_DOMAIN}"
        
        # Basic email format validation
        local_part = email.replace(ALLOWED_EMAIL_DOMAIN, "")
        if not local_part or "@" in local_part:
            return False, "Invalid email format"
        
        return True, ""
