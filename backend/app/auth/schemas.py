import re
from typing import Dict, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class StoreTypeSummary(BaseModel):
    id: int
    code: str
    name: str

    class Config:
        from_attributes = True


class StoreSummary(BaseModel):
    id: int
    name: str
    code: Optional[str] = None
    store_type: Optional[StoreTypeSummary] = None

    class Config:
        from_attributes = True


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=1, description="Email, phone or username")
    password: str = Field(..., min_length=1)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1, description="Cryptographic refresh token")


class UserRegisterRequest(BaseModel):
    name: Optional[str] = Field(None, max_length=150)
    firstName: Optional[str] = Field(None, max_length=100)
    surname: Optional[str] = Field(None, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=30)
    store_type_id: Optional[int] = None
    store_type_code: Optional[str] = None
    storeType: Optional[str] = None
    store_name: Optional[str] = None
    password: str = Field(..., min_length=8, description="Min 8 characters with upper, lower, number, special char")

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter.")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one number.")
        special_chars = set("@$!%*?&#^()_+-=[]{}|;:,.<>~`'\"/\\")
        if not any(c in special_chars for c in v):
            raise ValueError("Password must contain at least one special character.")
        return v

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        if isinstance(v, str):
            v = v.strip().lower()
        return v

    @field_validator("phone")
    @classmethod
    def validate_indian_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return v
        digits = re.sub(r"\D", "", v.strip())
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        if not re.match(r"^[6-9]\d{9}$", digits):
            raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return digits

    @model_validator(mode="after")
    def validate_required_fields(self):
        has_name = bool((self.name and self.name.strip()) or (self.firstName and self.firstName.strip()))
        if not has_name:
            raise ValueError("Name is required. Please provide your full name.")

        has_store_type = bool(
            self.store_type_id
            or (self.store_type_code and self.store_type_code.strip())
            or (self.storeType and self.storeType.strip())
        )
        if not has_store_type:
            raise ValueError("Store type is required. Please select a valid store type.")

        if not self.password or not self.password.strip():
            raise ValueError("Password is required and cannot be empty.")

        return self


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=1, description="Username or email")


class VerifyOtpRequest(BaseModel):
    email: str = Field(..., min_length=1)
    otp: str = Field(..., min_length=4, max_length=10)


class ResetPasswordRequest(BaseModel):
    email: str = Field(..., min_length=1)
    otp: str = Field(..., min_length=4, max_length=10)
    newPassword: str = Field(..., min_length=8)

    @field_validator("newPassword")
    @classmethod
    def validate_new_password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter.")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one number.")
        special_chars = set("@$!%*?&#^()_+-=[]{}|;:,.<>~`'\"/\\")
        if not any(c in special_chars for c in v):
            raise ValueError("Password must contain at least one special character.")
        return v


class UpdateProfileRequest(BaseModel):
    firstName: Optional[str] = Field(None, max_length=100)
    surname: Optional[str] = Field(None, max_length=100)
    name: Optional[str] = Field(None, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    currentPassword: Optional[str] = None
    newPassword: Optional[str] = Field(None, min_length=6)


class SafeUser(BaseModel):
    id: int
    name: str
    email: str

    class Config:
        from_attributes = True


class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    firstName: Optional[str] = ""
    surname: Optional[str] = ""
    phone: Optional[str] = ""
    storeType: Optional[str] = ""
    storeTypeCode: Optional[str] = ""
    isActive: bool = True
    role: Optional[str] = "owner"
    account_type: Optional[str] = "owner"
    job_role: Optional[str] = None
    employee_id: Optional[int] = None
    employee_code: Optional[str] = None
    permissions: Optional[Dict[str, Dict[str, bool]]] = None
    user: Optional[SafeUser] = None
    store: Optional[StoreSummary] = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token: Optional[str] = None
    refresh_token: Optional[str] = None
    tokenType: str = "bearer"
    token_type: str = "bearer"
    expires_in: int = 900
    refresh_expires_in: Optional[int] = None
    user: UserResponse
    store: Optional[StoreSummary] = None
