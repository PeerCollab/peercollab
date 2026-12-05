from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    is_active: bool
    is_admin: bool
    created_at: datetime | None = None


class AdminUserStatusUpdate(BaseModel):
    is_active: bool