from typing import Literal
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

    title: str
    description: str
    priority: PriorityEnum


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

    