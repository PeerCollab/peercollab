import os

os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import (
    chat,
    course,
    course_note,
    course_task,
    notification,
    project,
    project_member,
    project_task,
    task_comment,
    user,
)  # noqa: F401
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.notification import Notification
from app.models.chat import Message
from app.models.project_file import ProjectFile
from app.models.project_task import ProjectTask
from app.models.task_comment import TaskComment
from app.models.user import User
from app.utils import file_storage
from app.routers.projects import (
    create_project,
    delete_project,
    generate_project_invite_code,
    get_my_projects,
    get_project_for_member,
    get_project_overview,
    join_project,
)
from app.schemas.projects import (
    ProjectCreate,
    ProjectDeleteConfirmation,
    ProjectJoin,
)


@pytest.fixture
def project_context():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        owner = User(
            full_name="Owner",
            email="owner@example.com",
            password_hash="hash",
        )
        member = User(
            full_name="Member",
            email="member@example.com",
            password_hash="hash",
        )
        outsider = User(
            full_name="Outsider",
            email="outsider@example.com",
            password_hash="hash",
        )
        db.add_all([owner, member, outsider])
        db.flush()

        project = Project(
            name="Group project",
            type="Group",
            status="Ongoing",
            owner_id=owner.id,
            invite_code="AB12CD34",
        )
        db.add(project)
        db.commit()
        yield db, owner, member, outsider, project

    Base.metadata.drop_all(engine)
    engine.dispose()


def test_create_project_adds_owner_as_member(project_context):
    db, owner, _, _, _ = project_context

    created = create_project(
        ProjectCreate(
            name="New project",
            description="A project created by the owner",
            type="Group",
            deadline=None,
        ),
        db,
        owner,
    )

    membership = (
        db.query(ProjectMember)
        .filter_by(project_id=created.id, user_id=owner.id)
        .one()
    )
    assert membership.role == "Owner"


def test_join_project_adds_membership_and_lists_project(project_context):
    db, owner, member, _, project = project_context

    joined_project = join_project(ProjectJoin(invite_code="ab12cd34"), db, member)

    assert joined_project.id == project.id
    membership = (
        db.query(ProjectMember)
        .filter_by(project_id=project.id, user_id=member.id)
        .one()
    )
    assert membership.role == "Member"
    notification = db.query(Notification).filter_by(user_id=owner.id).one()
    assert notification.type == "member_joined"
    assert notification.message == "Member joined Group project."
    assert db.query(Notification).filter_by(user_id=member.id).count() == 0

    member_projects = get_my_projects(db, member)
    assert len(member_projects) == 1
    assert member_projects[0]["id"] == project.id
    assert member_projects[0]["is_owner"] is False
    assert get_my_projects(db, owner)[0]["is_owner"] is True
    assert get_project_for_member(project.id, db, member).id == project.id


def test_join_project_rejects_invalid_and_duplicate_codes(project_context):
    db, _, member, _, _ = project_context

    with pytest.raises(HTTPException) as invalid_code:
        join_project(ProjectJoin(invite_code="ZZ99YY88"), db, member)
    assert invalid_code.value.status_code == 404

    join_project(ProjectJoin(invite_code="AB12CD34"), db, member)
    with pytest.raises(HTTPException) as duplicate_join:
        join_project(ProjectJoin(invite_code="AB12CD34"), db, member)
    assert duplicate_join.value.status_code == 409


def test_nonmember_cannot_read_project(project_context):
    db, _, _, outsider, project = project_context

    with pytest.raises(HTTPException) as forbidden:
        get_project_for_member(project.id, db, outsider)
    assert forbidden.value.status_code == 403


def test_project_overview_counts_tasks_members_and_empty_progress(project_context):
    db, owner, member, outsider, project = project_context

    empty_overview = get_project_overview(project.id, db, owner)
    assert empty_overview["total_tasks"] == 0
    assert empty_overview["progress_percentage"] == 0
    assert empty_overview["member_count"] == 1

    db.add(ProjectMember(project_id=project.id, user_id=member.id, role="Member"))
    db.add_all(
        [
            ProjectTask(project_id=project.id, title="One", status="To Do"),
            ProjectTask(project_id=project.id, title="Two", status="Doing"),
            ProjectTask(project_id=project.id, title="Three", status="Done"),
            ProjectTask(project_id=project.id, title="Four", status="Done"),
        ]
    )
    db.commit()

    overview = get_project_overview(project.id, db, member)
    assert overview["is_owner"] is False
    assert overview["total_tasks"] == 4
    assert overview["to_do_tasks"] == 1
    assert overview["doing_tasks"] == 1
    assert overview["done_tasks"] == 2
    assert overview["member_count"] == 2
    assert overview["progress_percentage"] == 50

    with pytest.raises(HTTPException) as forbidden:
        get_project_overview(project.id, db, outsider)
    assert forbidden.value.status_code == 403


def test_group_invite_code_generation_is_owner_only(project_context):
    db, owner, member, _, project = project_context
    project.invite_code = None
    db.commit()

    with pytest.raises(HTTPException) as forbidden:
        generate_project_invite_code(project.id, db, member)
    assert forbidden.value.status_code == 403

    updated = generate_project_invite_code(project.id, db, owner)
    assert len(updated.invite_code) == 8
    assert updated.invite_code.isalnum()
    assert updated.invite_code == project.invite_code


def test_confirmed_project_deletion_checks_name_and_removes_project_data(
    project_context, tmp_path, monkeypatch
):
    db, owner, member, _, project = project_context
    monkeypatch.setattr(file_storage, "UPLOAD_DIR", tmp_path)
    stored_file = file_storage.stored_path(
        "00000000-0000-0000-0000-000000000001",
        "notes.txt",
    )
    stored_file.write_text("notes", encoding="utf-8")
    task = ProjectTask(project_id=project.id, title="Task", status="Done")
    db.add_all(
        [
            ProjectMember(project_id=project.id, user_id=member.id, role="Member"),
            task,
            ProjectFile(
                project_id=project.id,
                uploaded_by_id=owner.id,
                original_filename="notes.txt",
                storage_uuid="00000000-0000-0000-0000-000000000001",
                file_size=5,
                mime_type="text/plain",
            ),
            Message(project_id=project.id, user_id=owner.id, content="Hello"),
            Notification(
                user_id=owner.id,
                project_id=project.id,
                type="file_uploaded",
                message="A file was uploaded.",
            ),
        ]
    )
    db.flush()
    db.add(TaskComment(task_id=task.id, user_id=owner.id, content="Comment"))
    db.commit()

    with pytest.raises(HTTPException) as mismatch:
        delete_project(
            project.id,
            ProjectDeleteConfirmation(confirmation_name="Wrong name"),
            db,
            owner,
        )
    assert mismatch.value.status_code == 400
    assert db.query(Project).filter_by(id=project.id).one()

    with pytest.raises(HTTPException) as forbidden:
        delete_project(
            project.id,
            ProjectDeleteConfirmation(confirmation_name=project.name),
            db,
            member,
        )
    assert forbidden.value.status_code == 403

    delete_project(
        project.id,
        ProjectDeleteConfirmation(confirmation_name=project.name),
        db,
        owner,
    )

    assert db.query(Project).filter_by(id=project.id).count() == 0
    assert db.query(ProjectMember).filter_by(project_id=project.id).count() == 0
    assert db.query(ProjectTask).filter_by(project_id=project.id).count() == 0
    assert db.query(TaskComment).count() == 0
    assert db.query(ProjectFile).filter_by(project_id=project.id).count() == 0
    assert not stored_file.exists()
    assert db.query(Message).filter_by(project_id=project.id).count() == 0
    assert db.query(Notification).filter_by(project_id=project.id).count() == 0
