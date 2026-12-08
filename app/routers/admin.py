from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.admin import AdminUserOut, AdminUserStatusUpdate
from app.utils.dependencies import get_current_admin

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

router = APIRouter(tags=["Admin"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentAdmin = Annotated[User, Depends(get_current_admin)]


@router.get("/admin/dashboard", response_class=HTMLResponse, include_in_schema=False)
def admin_dashboard_page(request: Request):
    # the page itself is public; the data it loads is only given to admins
    return templates.TemplateResponse(request=request, name="admin/dashboard.html", context={})


@router.get("/api/admin/users", response_model=list[AdminUserOut])
def list_users(db: DbSession, admin: CurrentAdmin):
    return db.execute(select(User).order_by(User.created_at.desc(), User.id.desc())).scalars().all()


@router.patch("/api/admin/users/{user_id}/status", response_model=AdminUserOut)
def set_user_status(user_id: int, body: AdminUserStatusUpdate, db: DbSession, admin: CurrentAdmin):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="You can't change your own account.")
    if user.is_admin:
        raise HTTPException(status_code=400, detail="Admin accounts can't be changed from here.")

    user.is_active = body.is_active
    db.commit()
    db.refresh(user)
    return user