from app.models.course import Course
from app.models.course_task import Task
from app.models.project_task import ProjectTask
from app.models.chat import Message
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[2]
import uuid
import shutil
from fastapi.templating import Jinja2Templates
from app.schemas.profile import (
    HeaderProfileUpdate,
    AboutProfileUpdate,
    SkillsInterestsUpdate,
)
from sqlalchemy import func, select, inspect
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, UserSkill, UserInterest
from app.models.project import Project
from app.models.project_file import ProjectFile
from app.models.project_member import ProjectMember
from app.utils.dependencies import get_current_user
from PIL import Image



router = APIRouter(tags=["User Profile"])

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
MAX_PROFILE_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB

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
    completed_tasks_count = db.query(Task).join(
    Course, Task.course_id == Course.id
).filter(
    Course.owner_id == current_user.id,
    func.lower(func.trim(Task.status)) == "done",
).count()

    # Count messages if the table exists.
    messages_count = 0
    if "messages" in existing_tables:
        messages_count = db.execute(
            select(func.count(Message.id)).where(
                Message.user_id == current_user.id
            )
        ).scalar_one()

        # Count files uploaded by this user.
    shared_files_count = 0
    if "project_files" in existing_tables:
        shared_files_count = db.execute(
            select(func.count(ProjectFile.id)).where(
                ProjectFile.uploaded_by_id == current_user.id
            )
        ).scalar_one()
    skills = db.scalars(
        select(UserSkill.skill).where(
            UserSkill.user_id == current_user.id
        )
    ).all()

    interests = db.scalars(
        select(UserInterest.interest).where(
            UserInterest.user_id == current_user.id
        )
    ).all()
    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "location": current_user.location,
        "website_url": current_user.website_url,
        "github_url": current_user.github_url,
        "bio": current_user.bio,
        "skills": skills,
        "interests": interests,
        "role_position": current_user.role_position,
        "profile_picture_path": current_user.profile_picture_path,
        "created_at": current_user.created_at,
        "statistics": {
            "projects": project_count,
            "completed_tasks": completed_tasks_count,
            "shared_files": shared_files_count,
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

        # Validate website URL.
    website_url = (
        profile_data.website_url.strip()
        if profile_data.website_url else None
    )

    if website_url:
        from urllib.parse import urlparse

        parsed_website = urlparse(website_url)

        if (
            parsed_website.scheme not in ["http", "https"]
            or not parsed_website.netloc
        ):
            raise HTTPException(
                status_code=422,
                detail="Invalid website address. Please enter a valid URL starting with http:// or https://",
            )

    current_user.website_url = website_url

    # Validate and normalize GitHub profile URL.
    github_url = profile_data.github_url.strip() if profile_data.github_url else None

    if github_url:
        from urllib.parse import urlparse

        parsed_url = urlparse(github_url)
        path_parts = [part for part in parsed_url.path.split("/") if part]

        if (
            parsed_url.scheme != "https"
            or parsed_url.netloc.lower() not in ["github.com", "www.github.com"]
            or len(path_parts) != 1
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise HTTPException(
                status_code=422,
                detail="Invalid GitHub address. Please enter https://github.com/username",
            )

        github_url = github_url.rstrip("/")

    current_user.github_url = github_url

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
        # Remove duplicate skills (case-insensitive).
    skills = []
    seen_skills = set()

    for skill in profile_data.skills:
        if skill and skill.strip():
            cleaned_skill = skill.strip()
            normalized_skill = cleaned_skill.casefold()

            if normalized_skill not in seen_skills:
                skills.append(cleaned_skill)
                seen_skills.add(normalized_skill)

    # Remove duplicate interests (case-insensitive).
    interests = []
    seen_interests = set()

    for interest in profile_data.interests:
        if interest and interest.strip():
            cleaned_interest = interest.strip()
            normalized_interest = cleaned_interest.casefold()

            if normalized_interest not in seen_interests:
                interests.append(cleaned_interest)
                seen_interests.add(normalized_interest)

    db.query(UserSkill).filter(
        UserSkill.user_id == current_user.id
    ).delete(synchronize_session=False)

    db.query(UserInterest).filter(
        UserInterest.user_id == current_user.id
    ).delete(synchronize_session=False)

    db.add_all([
        UserSkill(user_id=current_user.id, skill=skill)
        for skill in skills
    ])

    db.add_all([
        UserInterest(user_id=current_user.id, interest=interest)
        for interest in interests
    ])

    db.commit()

    return {
        "message": "Skills and Interests updated successfully.",
        "skills": skills,
        "interests": interests,
    }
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

    upload_folder = BASE_DIR / "static" / "uploads" / "profile_pictures"
    upload_folder.mkdir(parents=True, exist_ok=True)

    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".jpg", ".jpeg", ".png", ".webp"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file extension.",
        )

    # Verify the actual image content.
    file.file.seek(0)

    try:
        image = Image.open(file.file)
        image.verify()
        image_type = (image.format or "").lower()

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file.",
        )

    finally:
        file.file.seek(0)

    expected_types = {
        ".jpg": "jpeg",
        ".jpeg": "jpeg",
        ".png": "png",
        ".webp": "webp",
    }

    if image_type != expected_types.get(extension):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image.",
        )

    # Check profile picture size (maximum 2 MB).
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > MAX_PROFILE_IMAGE_SIZE:
        file.file.close()
        raise HTTPException(
            status_code=400,
            detail="Image size is too large. Maximum allowed size is 2 MB.",
        )

    filename = f"{uuid.uuid4().hex}{extension}"
    file_path = upload_folder / filename

    # Keep the old picture path before updating the profile.
    old_picture_path = current_user.profile_picture_path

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

    # Delete the old picture only after the new picture is saved successfully.
    if (
        old_picture_path
        and old_picture_path.startswith("/static/uploads/profile_pictures/")
    ):
        old_picture_file = upload_folder / Path(old_picture_path).name

        if old_picture_file != file_path and old_picture_file.exists():
            try:
                old_picture_file.unlink()
            except OSError:
                pass

    return {
        "message": "Profile picture updated successfully.",
        "profile_picture_path": current_user.profile_picture_path,
    }