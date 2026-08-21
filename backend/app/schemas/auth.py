"""Authentication schemas"""
from pydantic import BaseModel, EmailStr, Field, field_validator


# bcrypt only hashes the first 72 bytes of a secret; anything longer raises
# inside passlib and surfaces as a 500. Reject it up-front with a clear 400.
_BCRYPT_MAX_PASSWORD_BYTES = 72
_MIN_PASSWORD_LENGTH = 8


def _validate_password(value: str) -> str:
    if len(value) < _MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {_MIN_PASSWORD_LENGTH} characters long")
    if len(value.encode("utf-8")) > _BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError("Password must be at most 72 bytes long")
    return value


class UserRegister(BaseModel):
    """User registration request"""

    email: EmailStr
    password: str
    full_name: str | None = Field(default=None, max_length=200)

    _validate_password = field_validator("password")(_validate_password)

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

    _validate_password = field_validator("password")(_validate_password)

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
