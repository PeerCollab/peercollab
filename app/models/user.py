from sqlalchemy import Column, Integer, String, DateTime, Boolean, true, false
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    location = Column(String(100), nullable=True)
    github_url = Column(String(255), nullable=True)
    bio = Column(String(500), nullable=True)
    role_position = Column(String(100), nullable=True)
    profile_picture_path = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, nullable=False, default=True, server_default=true())
    is_admin = Column(Boolean, nullable=False, default=False, server_default=false())