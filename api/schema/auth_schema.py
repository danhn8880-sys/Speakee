from password_validator import PasswordValidator
from pydantic import BaseModel, EmailStr, field_validator
from fastapi import HTTPException


password_schema = PasswordValidator()
password_schema.min(8).max(
    64
).has().uppercase().has().lowercase().has().digits().has().symbols().has().no().spaces()


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    def validate_password(cls, value):
        if not password_schema.validate(value):
            raise HTTPException(
                status_code=400,
                detail="Password must be 8–64 chars, include upper/lowercase, number, symbol, and no spaces",
            )
        return value


class RegisterResponse(BaseModel):
    access_token: str
    refresh_token: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str


class VerifyRequest(BaseModel):
    auth_id: int


class GoogleLoginRequest(BaseModel):
    credential: str  # Google ID token from frontend


class GoogleLoginResponse(BaseModel):
    access_token: str
    refresh_token: str
