from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    location: Optional[str] = None
    github_url: Optional[str] = None
    bio: Optional[str] = None
    role_position: Optional[str] = None
    profile_picture_path: Optional[str] = None
    created_at: datetime
    is_admin: bool = False

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    is_admin: bool = False