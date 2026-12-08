from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.project_member import ProjectMember


def add_project_notification(
    db: Session,
    *,
    project_id: int,
    user_id: int | None,
    actor_id: int,
    type: str,
    message: str,
) -> None:
    if user_id is None or user_id == actor_id:
        return

    message = message[:255]
    db.add(
        Notification(
            user_id=user_id,
            project_id=project_id,
            type=type,
            message=message,
            is_read=False,
        )
    )


def notify_project_members(
    db: Session,
    *,
    project_id: int,
    project_owner_id: int,
    actor_id: int,
    type: str,
    message: str,
) -> None:
    recipient_ids = set(
        db.execute(
            select(ProjectMember.user_id).where(
                ProjectMember.project_id == project_id
            )
        ).scalars()
    )
    recipient_ids.add(project_owner_id)
    for user_id in recipient_ids:
        add_project_notification(
            db,
            project_id=project_id,
            user_id=user_id,
            actor_id=actor_id,
            type=type,
            message=message,
        )
