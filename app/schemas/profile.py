from pydantic import BaseModel, Field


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


class SkillsInterestsUpdate(BaseModel):
    skills: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)