
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    true,
    false,
)
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    location = Column(String(100), nullable=True)
    website_url = Column(String(255), nullable=True)
    github_url = Column(String(255), nullable=True)
    bio = Column(String(500), nullable=True)
    role_position = Column(String(100), nullable=True)
    profile_picture_path = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    is_active = Column(Boolean, nullable=False, default=True, server_default=true())
    is_admin = Column(Boolean, nullable=False, default=False, server_default=false())


class UserSkill(Base):
    __tablename__ = "user_skills"

    __table_args__ = (
        UniqueConstraint("user_id", "skill", name="uq_user_skill"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill = Column(String(100), nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class UserInterest(Base):
    __tablename__ = "user_interests"

    __table_args__ = (
        UniqueConstraint("user_id", "interest", name="uq_user_interest"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    interest = Column(String(100), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
