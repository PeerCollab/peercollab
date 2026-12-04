import logging
import secrets
import string
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import case, delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.chat import Message
from app.models.notification import Notification
from app.models.project import Project
from app.models.project_file import ProjectFile
from app.models.project_member import ProjectMember
from app.models.project_task import ProjectTask
from app.models.task_comment import TaskComment
from app.models.user import User
from app.schemas.projects import (
    ProjectCreate,
    ProjectDeleteConfirmation,
    ProjectJoin,
    ProjectListOut,
    ProjectOverviewOut,
    ProjectOut,
    ProjectUpdate,
)
from app.services.notifications import notify_project_members
from app.utils.dependencies import get_current_user
from app.utils.file_storage import delete_stored_file

router = APIRouter(tags=["Projects"])
BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")
logger = logging.getLogger(__name__)


def generate_invite_code(db: Session) -> str:
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(8))
        if not db.query(Project).filter(Project.invite_code == code).first():
            return code


def get_owned_project(project_id: int, db: Session, user: User) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    return project


def get_project_for_member(project_id: int, db: Session, user: User) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id:
        membership = (
            db.query(ProjectMember)
            .filter(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user.id,
            )
            .first()
        )
        if membership is None:
            raise HTTPException(status_code=403, detail="Not allowed")
    return project


def delete_project_data(project: Project, db: Session) -> None:
    stored_files = db.execute(
        select(ProjectFile.storage_uuid, ProjectFile.original_filename).where(
            ProjectFile.project_id == project.id
        )
    ).all()

    task_ids = select(ProjectTask.id).where(ProjectTask.project_id == project.id)
    db.execute(delete(TaskComment).where(TaskComment.task_id.in_(task_ids)))
    db.execute(delete(ProjectTask).where(ProjectTask.project_id == project.id))
    db.execute(delete(Message).where(Message.project_id == project.id))
    db.execute(delete(ProjectFile).where(ProjectFile.project_id == project.id))
    db.execute(delete(ProjectMember).where(ProjectMember.project_id == project.id))
    db.execute(delete(Notification).where(Notification.project_id == project.id))
    db.delete(project)
    db.commit()

    failed_files = []
    for storage_uuid, original_filename in stored_files:
        try:
            delete_stored_file(storage_uuid, original_filename)
        except OSError:
            logger.exception("Could not remove stored file %s", storage_uuid)
            failed_files.append(storage_uuid)
    if failed_files:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Project was deleted, but some stored files could not be removed.",
        )


# ---------- PAGES (HTML) ----------
@router.get("/projects", response_class=HTMLResponse)
def projects_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="project/projects.html",
        context={
            "active_page": "projects",
            "page_title": "Projects",
            "solid": "btn btn-primary",
            "field": "form-input",
        },
    )


@router.get("/projects/new", response_class=HTMLResponse)
def create_project_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="project/create_project.html",
        context={"active_page": "projects", "page_title": "Create Project"},
    )


@router.get("/projects/{project_id:int}/edit", response_class=HTMLResponse)
def edit_project_page(request: Request, project_id: int):
    return templates.TemplateResponse(
        request=request,
        name="project/settings.html",
        context={
            "active_page": "projects",
            "page_title": "Project settings",
            "project_id": project_id,
        },
    )


@router.get("/projects/{project_id:int}", response_class=HTMLResponse)
def project_workspace_page(request: Request, project_id: int, tab: str = "overview"):
    page_by_tab = {
        "overview": "project/overview.html",
        "kanban": "project/kanban.html",
        "chat": "project/chat.html",
        "files": "project/files.html",
        "members": "project/members.html",
        "notifications": "project/notifications.html",
    }
    page = page_by_tab.get(tab)
    if page is None:
        raise HTTPException(status_code=404, detail="Project section not found")

    return templates.TemplateResponse(
        request=request,
        name=page,
        context={
            "active_page": "projects",
            "active_tab": tab,
            "page_title": "Project workspace",
            "project_id": project_id,
        },
    )


# ---------- API (JSON) ----------
@router.post("/api/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    project_in: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = Project(
        name=project_in.name,
        description=project_in.description,
        type=project_in.type,
        status="Ongoing",
        deadline=project_in.deadline,
        owner_id=current_user.id,
        invite_code=generate_invite_code(
            db) if project_in.type == "Group" else None,
    )
    db.add(project)
    db.flush()

    db.add(
        ProjectMember(
            project_id=project.id,
            user_id=current_user.id,
            role="Owner",
        )
    )

    db.commit()
    db.refresh(project)
    return project


@router.get("/api/projects", response_model=List[ProjectListOut])
def get_my_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    projects = (
        db.query(Project)
        .outerjoin(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(
            or_(
                Project.owner_id == current_user.id,
                ProjectMember.user_id == current_user.id,
            )
        )
        .order_by(Project.created_at.desc())
        .all()
    )
    return [
        {
            **ProjectOut.model_validate(project).model_dump(),
            "is_owner": project.owner_id == current_user.id,
        }
        for project in projects
    ]


@router.post(
    "/api/projects/join",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
)
def join_project(
    join_in: ProjectJoin,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = (
        db.query(Project)
        .filter(Project.invite_code == join_in.invite_code.upper())
        .first()
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Invalid invite code")

    if project.owner_id == current_user.id or (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == current_user.id,
        )
        .first()
        is not None
    ):
        raise HTTPException(status_code=409, detail="You are already a member")

    db.add(
        ProjectMember(
            project_id=project.id,
            user_id=current_user.id,
            role="Member",
        )
    )
    notify_project_members(
        db,
        project_id=project.id,
        project_owner_id=project.owner_id,
        actor_id=current_user.id,
        type="member_joined",
        message=f"{current_user.full_name} joined {project.name}.",
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if (
            db.query(ProjectMember)
            .filter(
                ProjectMember.project_id == project.id,
                ProjectMember.user_id == current_user.id,
            )
            .first()
            is not None
        ):
            raise HTTPException(
                status_code=409, detail="You are already a member"
            ) from exc
        raise

    return project


@router.get("/api/projects/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_project_for_member(project_id, db, current_user)


@router.get(
    "/api/projects/{project_id}/overview",
    response_model=ProjectOverviewOut,
)
def get_project_overview(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project_for_member(project_id, db, current_user)
    counts = db.execute(
        select(
            func.count(ProjectTask.id),
            func.sum(case((ProjectTask.status == "To Do", 1), else_=0)),
            func.sum(case((ProjectTask.status == "Doing", 1), else_=0)),
            func.sum(case((ProjectTask.status == "Done", 1), else_=0)),
        ).where(ProjectTask.project_id == project_id)
    ).one()
    total_tasks, to_do_tasks, doing_tasks, done_tasks = (
        int(value or 0) for value in counts
    )
    member_ids = set(
        db.execute(
            select(ProjectMember.user_id).where(
                ProjectMember.project_id == project_id
            )
        ).scalars()
    )
    member_ids.add(project.owner_id)

    return {
        **ProjectOut.model_validate(project).model_dump(),
        "is_owner": project.owner_id == current_user.id,
        "total_tasks": total_tasks,
        "to_do_tasks": to_do_tasks,
        "doing_tasks": doing_tasks,
        "done_tasks": done_tasks,
        "member_count": len(member_ids),
        "progress_percentage": (
            done_tasks / total_tasks * 100 if total_tasks else 0
        ),
    }


@router.post("/api/projects/{project_id}/invite-code", response_model=ProjectOut)
def generate_project_invite_code(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_owned_project(project_id, db, current_user)
    if project.type != "Group":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invite codes are only available for group projects",
        )
    if not project.invite_code:
        project.invite_code = generate_invite_code(db)
        db.commit()
        db.refresh(project)
    return project


@router.patch("/api/projects/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    project_in: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_owned_project(project_id, db, current_user)
    data = project_in.model_dump(exclude_unset=True)
    for key, value in data.items():
        if value is None and key in ("name", "status", "type"):
            continue
        setattr(project, key, value)

    # Keep the invite code in step with the project type
    if project.type == "Group" and not project.invite_code:
        project.invite_code = generate_invite_code(db)
    if project.type == "Solo":
        project.invite_code = None

    db.commit()
    db.refresh(project)
    return project


@router.delete("/api/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    confirmation: ProjectDeleteConfirmation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_owned_project(project_id, db, current_user)
    if confirmation.confirmation_name.strip() != project.name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project name does not match",
        )
    delete_project_data(project, db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
