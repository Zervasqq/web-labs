from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _clean_name(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2:
        raise ValueError("Имя должно содержать минимум 2 символа без учёта пробелов")
    if any(ch.isdigit() for ch in cleaned):
        raise ValueError("Имя не должно содержать цифр")
    return cleaned


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Мария Соколова"])
    email: EmailStr = Field(..., examples=["maria@example.com"])
    age: int = Field(..., ge=14, le=120, examples=[20])
    password: str = Field(..., min_length=6, max_length=128, examples=["StrongPass123"])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_name(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., examples=["maria@example.com"])
    password: str = Field(..., min_length=1, max_length=128, examples=["StrongPass123"])

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Мария Соколова"])
    email: EmailStr = Field(..., examples=["maria@example.com"])
    age: int = Field(..., ge=14, le=120, examples=[20])
    is_active: bool = Field(default=True, examples=[True])
    password: str = Field(default="ChangeMe123!", min_length=6, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_name(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class UserUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Мария Волкова"])
    email: EmailStr = Field(..., examples=["maria.volkova@example.com"])
    age: int = Field(..., ge=14, le=120, examples=[21])
    is_active: bool = Field(..., examples=[True])
    version: int | None = Field(default=None, ge=1, examples=[1])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_name(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    age: int
    is_active: bool
    role: str
    version: int


class ProfileUpdateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Мария Соколова"])
    age: int = Field(..., ge=14, le=120, examples=[21])
    bio: str = Field(default="", max_length=500, examples=["Учусь на бэкенд-разработчика"])
    city: str = Field(default="", max_length=100, examples=["Калининград"])
    version: int | None = Field(default=None, ge=1, examples=[1])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_name(value)


class ProfileResponse(BaseModel):
    user_id: int
    name: str
    email: EmailStr
    age: int
    role: str
    bio: str
    city: str
    version: int
    updated_at: datetime | None = None
