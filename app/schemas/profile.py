import re
from typing import Annotated
from pydantic import BaseModel, Field, field_validator


class HeaderProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=100)
    role_position: str | None = Field(default=None, max_length=100)


class AboutProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=100)
    website_url: str | None = Field(default=None, max_length=255)
    github_url: str | None = Field(default=None, max_length=255)
    bio: str | None = Field(default=None, max_length=500)

    @field_validator("github_url")
    @classmethod
    def validate_github_url(cls, value):
        if value is None or not value.strip():
            return None

        value = value.strip()

        pattern = r"^https://github\.com/[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$"

        if not re.fullmatch(pattern, value):
            raise ValueError(
                "Enter a valid GitHub profile URL, e.g. https://github.com/username"
            )

        return value


class SkillsInterestsUpdate(BaseModel):
    skills: list[Annotated[str, Field(max_length=100)]] = Field(
        default_factory=list
    )
    interests: list[Annotated[str, Field(max_length=100)]] = Field(
        default_factory=list
    )