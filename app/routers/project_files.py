import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.project import Project
from app.models.project_file import ProjectFile
from app.models.user import User
from app.schemas.project_files import ProjectFileOut
from app.services.notifications import notify_project_members
from app.utils.dependencies import get_current_user
from app.utils.file_storage import (
    PREVIEW_TYPES,
    check_extension,
    clean_filename,
    delete_stored_file,
    get_extension,
    save_upload,
    stored_path,
)
from app.utils.project_access import get_project_for_member

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects/{project_id}/files", tags=["Project Files"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]

NO_SNIFF = {"X-Content-Type-Options": "nosniff"}


def can_delete(file: ProjectFile, project: Project, user: User) -> bool:
    return file.uploaded_by_id == user.id or project.owner_id == user.id


def to_out(file: ProjectFile, project: Project, user: User) -> ProjectFileOut:
    out = ProjectFileOut.model_validate(file)
    out.can_delete = can_delete(file, project, user)
    return out


def get_file_in_project(db: Session, project_id: int, file_id: int) -> ProjectFile:
    file = db.execute(
        select(ProjectFile)
        .where(ProjectFile.id == file_id, ProjectFile.project_id == project_id)
        .options(selectinload(ProjectFile.uploader))
    ).scalars().first()
    if file is None:
        raise HTTPException(status_code=404, detail="File not found")
    return file


def get_existing_path(file: ProjectFile):
    path = stored_path(file.storage_uuid, file.original_filename)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File not found on the server")
    return path


@router.get("", response_model=list[ProjectFileOut])
def list_files(project_id: int, db: DbSession, current_user: CurrentUser):
    project = get_project_for_member(project_id, db, current_user)
    files = db.execute(
        select(ProjectFile)
        .where(ProjectFile.project_id == project_id)
        .options(selectinload(ProjectFile.uploader))
        .order_by(ProjectFile.uploaded_at.desc(), ProjectFile.id.desc())
    ).scalars().all()
    return [to_out(file, project, current_user) for file in files]


@router.post("", response_model=ProjectFileOut, status_code=status.HTTP_201_CREATED)
def upload_file(
    project_id: int,
    file: Annotated[UploadFile, File()],
    db: DbSession,
    current_user: CurrentUser,
):
    project = get_project_for_member(project_id, db, current_user)

    original_filename = clean_filename(file.filename)
    check_extension(original_filename)
    storage_uuid, size = save_upload(file, original_filename)

    record = ProjectFile(
        project_id=project_id,
        uploaded_by_id=current_user.id,
        original_filename=original_filename,
        storage_uuid=storage_uuid,
        file_size=size,
        mime_type=(file.content_type or "application/octet-stream")[:150],
    )
    try:
        db.add(record)
        notify_project_members(
            db,
            project_id=project_id,
            project_owner_id=project.owner_id,
            actor_id=current_user.id,
            type="file_uploaded",
            message=f'{current_user.full_name} uploaded "{original_filename}" to {project.name}.',
        )
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        delete_stored_file(storage_uuid, original_filename)
        raise
    return to_out(record, project, current_user)


@router.get("/{file_id}/download")
def download_file(project_id: int, file_id: int, db: DbSession, current_user: CurrentUser):
    get_project_for_member(project_id, db, current_user)
    file = get_file_in_project(db, project_id, file_id)
    return FileResponse(
        get_existing_path(file),
        media_type=file.mime_type or "application/octet-stream",
        filename=file.original_filename,
        content_disposition_type="attachment",
        headers=NO_SNIFF,
    )


@router.get("/{file_id}/preview")
def preview_file(project_id: int, file_id: int, db: DbSession, current_user: CurrentUser):
    get_project_for_member(project_id, db, current_user)
    file = get_file_in_project(db, project_id, file_id)

    media_type = PREVIEW_TYPES.get(get_extension(file.original_filename))
    if media_type is None:
        raise HTTPException(status_code=400, detail="Preview is not available for this file type.")

    return FileResponse(
        get_existing_path(file),
        media_type=media_type,
        filename=file.original_filename,
        content_disposition_type="inline",
        headers=NO_SNIFF,
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(project_id: int, file_id: int, db: DbSession, current_user: CurrentUser):
    project = get_project_for_member(project_id, db, current_user)
    file = get_file_in_project(db, project_id, file_id)

    if not can_delete(file, project, current_user):
        raise HTTPException(status_code=403, detail="You do not have permission to delete this file")

    storage_uuid, original_filename = file.storage_uuid, file.original_filename
    db.delete(file)
    db.commit()
    try:
        delete_stored_file(storage_uuid, original_filename)
    except OSError:
        logger.warning("Could not remove stored file %s", storage_uuid)