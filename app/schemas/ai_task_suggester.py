from pydantic import BaseModel, Field, field_validator

from app.schemas.course_task import PriorityEnum


class SuggestTasksRequest(BaseModel):
    """Validate the project description sent for task suggestions."""

    project_description: str = Field(min_length=20, max_length=2000)

    @field_validator("project_description", mode="before")
    @classmethod
    def require_meaningful_description(cls, value: object) -> object:
        """Trim the description and reject fewer than 20 non-space characters."""
        if isinstance(value, str):
            value = value.strip()
            if len(value) < 20:
                raise ValueError(
                    "Project description must be at least 20 characters long."
                )
        return value


class SuggestedTask(BaseModel):
    """A single task suggested by the AI."""

    title: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=500)
    priority: PriorityEnum

    @field_validator("title", mode="before")
    @classmethod
    def trim_title(cls, value: object) -> object:
        """Cut the title to the length allowed when saving."""
        return value.strip()[:100] if isinstance(value, str) else value

    @field_validator("description", mode="before")
    @classmethod
    def trim_description(cls, value: object) -> object:
        """Cut the description to the length allowed when saving."""
        return value.strip()[:500] if isinstance(value, str) else value


class TaskSuggestionResult(BaseModel):
    """The AI's suitability decision and any tasks it generated."""

    is_suitable: bool
    reason: str
    tasks: list[SuggestedTask]


class TaskToAdd(BaseModel):
    """A suggested task selected by the user for the project board."""

    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    priority: PriorityEnum


class AddTasksRequest(BaseModel):
    """Validate the selected tasks before adding them to the board."""

    tasks: list[TaskToAdd] = Field(min_length=1, max_length=10)

    