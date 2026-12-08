from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    type: Literal["Solo", "Group"]
    deadline: Optional[date] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    type: Optional[Literal["Solo", "Group"]] = None
    status: Optional[Literal["Ongoing", "Completed"]] = None
    deadline: Optional[date] = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    type: str
    status: str
    invite_code: Optional[str] = None
    owner_id: int
    deadline: Optional[date] = None
    created_at: Optional[datetime] = None


class ProjectListOut(ProjectOut):
    is_owner: bool


class ProjectOverviewOut(ProjectOut):
    is_owner: bool
    total_tasks: int
    to_do_tasks: int
    doing_tasks: int
    done_tasks: int
    member_count: int
    progress_percentage: float


class ProjectDeleteConfirmation(BaseModel):
    confirmation_name: str = Field(min_length=1, max_length=100)


class ProjectJoin(BaseModel):
    invite_code: str = Field(
        min_length=8,
        max_length=8,
        pattern=r"^[A-Za-z0-9]{8}$",
    )
