from app.models.project_task import ProjectTask
from app.models.chat import Message
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from pathlib import Path
import uuid
import shutil
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import func, select, inspect
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.utils.dependencies import get_current_user


router = APIRouter(tags=["User Profile"])

templates = Jinja2Templates(directory="templates")


class HeaderProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=100)
    role_position: str | None = Field(default=None, max_length=100)


class AboutProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=100)
    website_url: str | None = Field(default=None, max_length=255)
    github_url: str | None = Field(default=None, max_length=255)
    bio: str | None = Field(default=None, max_length=500)
class SkillsInterestsUpdate(BaseModel):
    skills: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)

# Display the profile HTML page.
@router.get("/profile", include_in_schema=False)
def profile_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={
            "request": request,
            "active_page": "profile",
            "my_projects": [],
            "unread_count": 0,
        },
    )


# Load the logged-in user's profile information.

@router.get("/api/profile")
def get_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Count projects owned by or joined by this user.
    joined_project_ids = select(ProjectMember.project_id).where(
        ProjectMember.user_id == current_user.id
    )

    project_count = db.execute(
        select(func.count(func.distinct(Project.id))).where(
            (Project.owner_id == current_user.id)
            | (Project.id.in_(joined_project_ids))
        )
    ).scalar_one()

    # Check which database tables exist.
    inspector = inspect(db.bind)
    existing_tables = inspector.get_table_names()

    # Count completed project tasks if the table exists.
    completed_tasks_count = 0
    if "project_tasks" in existing_tables:
        completed_tasks_count = db.execute(
            select(func.count(ProjectTask.id)).where(
                ProjectTask.assignee_id == current_user.id,
                ProjectTask.status == "Done",
            )
        ).scalar_one()

    # Count messages if the table exists.
    messages_count = 0
    if "messages" in existing_tables:
        messages_count = db.execute(
            select(func.count(Message.id)).where(
                Message.user_id == current_user.id
            )
        ).scalar_one()

    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "location": current_user.location,
        "website_url": current_user.website_url,
        "github_url": current_user.github_url,
        "bio": current_user.bio,
        "skills": current_user.skills or [],
        "interests": current_user.interests or [],
        "role_position": current_user.role_position,
        "profile_picture_path": current_user.profile_picture_path,
        "created_at": current_user.created_at,
        "statistics": {
            "projects": project_count,
            "completed_tasks": completed_tasks_count,
            "shared_files": 0,
            "messages": messages_count,
        },
    }


# Update profile header information.
@router.put("/api/profile/header")
def update_profile_header(
    profile_data: HeaderProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    full_name = profile_data.full_name.strip()

    if not full_name:
        raise HTTPException(
            status_code=422,
            detail="Full name cannot be empty.",
        )

    current_user.full_name = full_name
    current_user.location = (
        profile_data.location.strip() or None
        if profile_data.location is not None else None
    )
    current_user.role_position = (
        profile_data.role_position.strip() or None
        if profile_data.role_position is not None else None
    )

    db.commit()
    db.refresh(current_user)

    return {"message": "Profile header updated successfully."}


# Update About Me information.
@router.put("/api/profile/about")
def update_profile_about(
    profile_data: AboutProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    full_name = profile_data.full_name.strip()

    if not full_name:
        raise HTTPException(
            status_code=422,
            detail="Full name cannot be empty.",
        )

    current_user.full_name = full_name

    current_user.bio = (
        profile_data.bio.strip() or None
        if profile_data.bio is not None else None
    )

    current_user.location = (
        profile_data.location.strip() or None
        if profile_data.location is not None else None
    )

    current_user.website_url = (
        profile_data.website_url.strip() or None
        if profile_data.website_url is not None else None
    )

    current_user.github_url = (
        profile_data.github_url.strip() or None
        if profile_data.github_url is not None else None
    )

    db.commit()
    db.refresh(current_user)

    return {"message": "About Me section updated successfully."}
# Update Skills and Interests.
@router.put("/api/profile/skills-interests")
def update_skills_interests(
    profile_data: SkillsInterestsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    current_user.skills = [
        skill.strip()
        for skill in profile_data.skills
        if skill.strip()
    ]

    current_user.interests = [
        interest.strip()
        for interest in profile_data.interests
        if interest.strip()
    ]

    db.commit()
    db.refresh(current_user)

    return {"message": "Skills and Interests updated successfully."}

# Upload profile picture.
@router.post("/api/profile/picture")
def upload_profile_picture(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed_types = ["image/jpeg", "image/png", "image/webp"]

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WEBP images are allowed.",
        )

    upload_folder = Path("static/uploads/profile_pictures")
    upload_folder.mkdir(parents=True, exist_ok=True)

    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".jpg", ".jpeg", ".png", ".webp"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file extension.",
        )

    filename = f"{uuid.uuid4().hex}{extension}"
    file_path = upload_folder / filename

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        current_user.profile_picture_path = (
            f"/static/uploads/profile_pictures/{filename}"
        )

        db.commit()
        db.refresh(current_user)

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="Unable to save profile picture.",
        )

    finally:
        file.file.close()

    return {
        "message": "Profile picture updated successfully.",
        "profile_picture_path": current_user.profile_picture_path,
    }