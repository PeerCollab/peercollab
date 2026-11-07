from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ProjectFileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    original_filename: str
    file_size: int
    mime_type: str
    uploaded_by_id: Optional[int] = None
    uploaded_by_name: Optional[str] = None
    uploaded_at: datetime
    can_delete: bool = False