"""Authentication schemas"""
from pydantic import BaseModel, EmailStr


class UserRegister(BaseModel):
    """User registration request"""

    email: EmailStr
    password: str
    full_name: str | None = None

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePassword123!",
                "full_name": "John Doe",
            }
        }


class UserLogin(BaseModel):
    """User login request"""

    email: EmailStr
    password: str

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePassword123!",
            }
        }


class UserResponse(BaseModel):
    """User response"""

    id: str
    email: str
    full_name: str | None = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Token response"""

    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                "token_type": "bearer",
            }
        }
