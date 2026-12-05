from datetime import datetime

from pydantic import BaseModel


class NotificationFeedItem(BaseModel):
    id: int
    type: str
    message: str
    is_read: bool
    created_at: datetime | None
    project_id: int | None
    project_name: str | None


class NotificationFeedOut(BaseModel):
    notifications: list[NotificationFeedItem]
    unread_count: int
