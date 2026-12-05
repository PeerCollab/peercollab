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


class SkillsInterestsUpdate(BaseModel):
    skills: list[str] = Field(default_factory=list, max_length=50)
    interests: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("skills", "interests")
    @classmethod
    def validate_item_lengths(cls, items):
        for item in items:
            if len(item.strip()) > 100:
                raise ValueError("Each skill or interest must be 100 characters or fewer.")
        return items