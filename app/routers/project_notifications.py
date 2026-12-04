from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.notification import Notification
from app.models.project import Project
from app.models.user import User
from app.schemas.notifications import NotificationFeedOut
from app.schemas.project_notifications import (
    ProjectNotificationOut,
    ProjectNotificationsOut,
    UnreadNotificationCount,
)
from app.utils.dependencies import get_current_user, get_project_for_member

router = APIRouter(
    prefix="/api/projects/{project_id}/notifications",
    tags=["Project Notifications"],
)
global_router = APIRouter(tags=["Notifications"])
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "templates")


def unread_filter():
    return or_(Notification.is_read.is_(False), Notification.is_read.is_(None))


@global_router.get("/notifications", response_class=HTMLResponse)
def notifications_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="notifications.html",
        context={"active_page": "notifications", "page_title": "Notifications"},
    )


@global_router.get("/api/notifications", response_model=NotificationFeedOut)
def list_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(default=10, ge=1, le=100),
):
    rows = db.execute(
        select(Notification, Project.name)
        .outerjoin(Project, Project.id == Notification.project_id)
        .where(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
    ).all()
    unread_count = db.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.id,
            unread_filter(),
        )
    ).scalar_one()
    return {
        "notifications": [
            {
                "id": notification.id,
                "type": notification.type,
                "message": notification.message,
                "is_read": bool(notification.is_read),
                "created_at": notification.created_at,
                "project_id": notification.project_id,
                "project_name": project_name,
            }
            for notification, project_name in rows
        ],
        "unread_count": unread_count,
    }


@global_router.patch(
    "/api/notifications/{notification_id}/read",
    status_code=status.HTTP_204_NO_CONTENT,
)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notification = db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
    ).scalars().first()
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = True
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@global_router.patch(
    "/api/notifications/read-all",
    status_code=status.HTTP_204_NO_CONTENT,
)
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.execute(
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            unread_filter(),
        )
        .values(is_read=True)
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", response_model=ProjectNotificationsOut)
def list_project_notifications(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_project_for_member(project_id, db, current_user)
    notifications = db.execute(
        select(Notification)
        .where(
            Notification.project_id == project_id,
            Notification.user_id == current_user.id,
        )
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(100)
    ).scalars().all()
    unread_count = db.execute(
        select(func.count(Notification.id)).where(
            Notification.project_id == project_id,
            Notification.user_id == current_user.id,
            unread_filter(),
        )
    ).scalar_one()
    return {
        "notifications": [
            {
                "id": notification.id,
                "type": notification.type,
                "message": notification.message,
                "is_read": bool(notification.is_read),
                "created_at": notification.created_at,
            }
            for notification in notifications
        ],
        "unread_count": unread_count,
    }


@router.get("/unread-count", response_model=UnreadNotificationCount)
def get_project_unread_count(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_project_for_member(project_id, db, current_user)
    unread_count = db.execute(
        select(func.count(Notification.id)).where(
            Notification.project_id == project_id,
            Notification.user_id == current_user.id,
            unread_filter(),
        )
    ).scalar_one()
    return {"unread_count": unread_count}


@router.patch("/{notification_id}/read", response_model=ProjectNotificationOut)
def mark_project_notification_read(
    project_id: int,
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_project_for_member(project_id, db, current_user)
    notification = db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.project_id == project_id,
            Notification.user_id == current_user.id,
        )
    ).scalars().first()
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")

    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification


@router.patch("/read-all", status_code=status.HTTP_204_NO_CONTENT)
def mark_all_project_notifications_read(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_project_for_member(project_id, db, current_user)
    db.execute(
        update(Notification)
        .where(
            Notification.project_id == project_id,
            Notification.user_id == current_user.id,
            unread_filter(),
        )
        .values(is_read=True)
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
