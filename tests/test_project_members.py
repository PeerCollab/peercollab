from app.models.project_task import ProjectTask
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User


def test_project_owner_can_view_members(client, db_session, test_user):
    # Create a project owned by the test user
    project = Project(
        name="Test Project",
        description="Project for testing",
        type="Group",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    # The current Group Leader is also a project member
    db_session.add(
    ProjectMember(
        project_id=project.id,
        user_id=test_user.id,
        role="Project Manager",
    )
)
    db_session.commit()
    # Create another user
    member = User(
        full_name="Second User",
        email="second@example.com",
        password_hash="test-password",
    )
    db_session.add(member)
    db_session.commit()
    db_session.refresh(member)

    # Add the second user as a project member
    membership = ProjectMember(
        project_id=project.id,
        user_id=member.id,
        role="Developer",
    )
    db_session.add(membership)
    db_session.commit()

    # Request the project members
    response = client.get(
        f"/api/projects/{project.id}/members"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["owner"]["user_id"] == test_user.id
    assert len(data["members"]) == 1
    assert data["members"][0]["user_id"] == member.id
    assert data["members"][0]["full_name"] == "Second User"
    assert data["members"][0]["role"] == "Developer"


def test_non_member_cannot_view_project_members(
    client, db_session, test_user
):
    # Create a project owned by another user
    owner = User(
        full_name="Project Owner",
        email="owner@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        name="Private Project",
        description="Private test project",
        type="Group",
        status="Ongoing",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    # The current test user is not a member
    response = client.get(
        f"/api/projects/{project.id}/members"
    )

    assert response.status_code == 403


def test_member_can_update_own_role(client, db_session, test_user):
    project = Project(
        name="Role Test Project",
        description="Testing role updates",
        type="Group",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    membership = ProjectMember(
        project_id=project.id,
        user_id=test_user.id,
        role="Developer",
    )
    db_session.add(membership)
    db_session.commit()

    response = client.put(
    f"/api/projects/{project.id}/members/me/role",
    json={"new_role": "Designer"},
)

    assert response.status_code == 200
    assert response.json()["role"] == "Designer"

    db_session.refresh(membership)
    assert membership.role == "Designer"


def test_member_cannot_select_invalid_role(
    client, db_session, test_user
):
    project = Project(
        name="Invalid Role Test",
        description="Testing invalid roles",
        type="Group",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    membership = ProjectMember(
        project_id=project.id,
        user_id=test_user.id,
        role="Developer",
    )
    db_session.add(membership)
    db_session.commit()

    response = client.put(
    f"/api/projects/{project.id}/members/me/role",
    json={"new_role": "Pilot"},
)

    assert response.status_code == 400
def test_project_owner_can_remove_member(client, db_session, test_user):
    project = Project(
        name="Remove Member Test",
        description="Testing member removal",
        type="Group",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    member = User(
        full_name="Member To Remove",
        email="remove@example.com",
        password_hash="test-password",
    )
    db_session.add(member)
    db_session.commit()
    db_session.refresh(member)

    membership = ProjectMember(
        project_id=project.id,
        user_id=member.id,
        role="Developer",
    )
    db_session.add(membership)
    db_session.commit()

    response = client.delete(
        f"/api/projects/{project.id}/members/{member.id}"
    )

    assert response.status_code == 200

    remaining = db_session.query(ProjectMember).filter_by(
        project_id=project.id,
        user_id=member.id,
    ).first()

    assert remaining is None


def test_non_owner_cannot_remove_member(client, db_session, test_user):
    owner = User(
        full_name="Actual Owner",
        email="actualowner@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        name="Protected Project",
        description="Testing owner permissions",
        type="Group",
        status="Ongoing",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    member = User(
        full_name="Another Member",
        email="another@example.com",
        password_hash="test-password",
    )
    db_session.add(member)
    db_session.commit()
    db_session.refresh(member)

    db_session.add_all([
        ProjectMember(
            project_id=project.id,
            user_id=test_user.id,
            role="Developer",
        ),
        ProjectMember(
            project_id=project.id,
            user_id=member.id,
            role="Developer",
        ),
    ])
    db_session.commit()

    response = client.delete(
        f"/api/projects/{project.id}/members/{member.id}"
    )

    assert response.status_code == 403

def test_project_owner_can_transfer_ownership(
    client, db_session, test_user
):
    # Create a project owned by the test user
    project = Project(
        name="Ownership Transfer Test",
        description="Testing ownership transfer",
        type="Group",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    owner_membership = ProjectMember(
project_id=project.id,
    user_id=test_user.id,
    role="Project Manager",
)
    db_session.add(owner_membership)
    db_session.commit()

    # Create an existing project member
    new_owner = User(
        full_name="New Project Owner",
        email="newowner@example.com",
        password_hash="test-password",
    )
    db_session.add(new_owner)
    db_session.commit()
    db_session.refresh(new_owner)

    membership = ProjectMember(
        project_id=project.id,
        user_id=new_owner.id,
        role="Designer",
    )
    db_session.add(membership)
    db_session.commit()

    # Transfer ownership to the existing member
    response = client.put(
        f"/api/projects/{project.id}/transfer-ownership/{new_owner.id}"
    )

    assert response.status_code == 200
    assert response.json()["new_owner_id"] == new_owner.id

    # Confirm that the new owner is now the project owner
    db_session.refresh(project)
    assert project.owner_id == new_owner.id

    # Confirm that the previous owner remains a member
    previous_owner_membership = db_session.query(
        ProjectMember
    ).filter_by(
        project_id=project.id,
        user_id=test_user.id,
    ).first()

    assert previous_owner_membership is not None
    assert previous_owner_membership.role == "Developer"

    # Confirm that the new owner remains a project member
    new_owner_membership = db_session.query(ProjectMember).filter_by(
    project_id=project.id,
    user_id=new_owner.id,
).first()

    assert new_owner_membership is not None
    assert new_owner_membership.role == "Designer"


def test_transfer_ownership_when_previous_owner_has_no_membership(
    client, db_session, test_user
):
    # Create a project owned by the test user
    # Do not create a ProjectMember row for the owner
    project = Project(
        name="Missing Owner Membership Test",
        description="Testing ownership transfer without owner membership",
        type="Group",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    # Create an existing project member who will become the new owner
    new_owner = User(
        full_name="New Group Leader",
        email="newgroupleader@example.com",
        password_hash="test-password",
    )
    db_session.add(new_owner)
    db_session.commit()
    db_session.refresh(new_owner)

    # Add only the new owner as a project member
    db_session.add(
        ProjectMember(
            project_id=project.id,
            user_id=new_owner.id,
            role="Designer",
        )
    )
    db_session.commit()

    # Transfer ownership
    response = client.put(
        f"/api/projects/{project.id}/transfer-ownership/{new_owner.id}"
    )

    assert response.status_code == 200

    # Confirm that ownership was transferred
    db_session.refresh(project)
    assert project.owner_id == new_owner.id

    # Confirm that the previous owner was added as a Developer
    previous_owner_membership = db_session.query(ProjectMember).filter_by(
        project_id=project.id,
        user_id=test_user.id,
    ).first()

    assert previous_owner_membership is not None
    assert previous_owner_membership.role == "Developer"

    # Confirm that the new owner remains a member
    new_owner_membership = db_session.query(ProjectMember).filter_by(
        project_id=project.id,
        user_id=new_owner.id,
    ).first()

    assert new_owner_membership is not None
    assert new_owner_membership.role == "Designer"


def test_non_owner_cannot_transfer_ownership(
    client, db_session, test_user
):
    # Create another user who owns the project
    owner = User(
        full_name="Actual Project Owner",
        email="transferowner@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    # Create a project owned by that user
    project = Project(
        name="Protected Transfer Project",
        description="Testing transfer permissions",
        type="Group",
        status="Ongoing",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    # Add the current test user as a project member
    # Also add another member as the proposed new owner
    new_owner = User(
        full_name="Another Member",
        email="anothertransfer@example.com",
        password_hash="test-password",
    )
    db_session.add(new_owner)
    db_session.commit()
    db_session.refresh(new_owner)

    db_session.add_all([
        ProjectMember(
            project_id=project.id,
            user_id=test_user.id,
            role="Developer",
        ),
        ProjectMember(
            project_id=project.id,
            user_id=new_owner.id,
            role="Designer",
        ),
    ])
    db_session.commit()

    # A normal member tries to transfer ownership
    response = client.put(
        f"/api/projects/{project.id}/transfer-ownership/{new_owner.id}"
    )

    assert response.status_code == 403

    # Confirm that the original owner is unchanged
    db_session.refresh(project)
    assert project.owner_id == owner.id

def test_owner_cannot_transfer_to_non_member(
    client, db_session, test_user
):
    project = Project(
        name="Non Member Transfer Test",
        description="Testing transfer to non-member",
        type="Group",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    non_member = User(
        full_name="Non Member",
        email="nonmember@example.com",
        password_hash="test-password",
    )
    db_session.add(non_member)
    db_session.commit()
    db_session.refresh(non_member)

    response = client.put(
        f"/api/projects/{project.id}/transfer-ownership/{non_member.id}"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "The new owner must already be a project member"
    )

    db_session.refresh(project)
    assert project.owner_id == test_user.id
def test_user_can_join_group_with_valid_invite_code(
    client, db_session, test_user
):
    owner = User(
        full_name="Group Leader",
        email="leader@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        name="Join Test Project",
        description="Testing invite code",
        type="Group",
        status="Ongoing",
        invite_code="ABC12345",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    response = client.post(
        "/api/projects/join",
        json={"invite_code": "ABC12345"},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "Developer"

    membership = db_session.query(ProjectMember).filter_by(
        project_id=project.id,
        user_id=test_user.id,
    ).first()

    assert membership is not None
    assert membership.role == "Developer"
def test_user_cannot_join_with_invalid_invite_code(
    client, db_session, test_user
):
    response = client.post(
        "/api/projects/join",
        json={"invite_code": "WRONG123"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Invalid group invitation code"
def test_group_leader_cannot_join_own_project(
    client, db_session, test_user
):
    project = Project(
        name="Leader Join Test",
        description="Testing leader joining",
        type="Group",
        status="Ongoing",
        invite_code="LEADER123",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()

    response = client.post(
        "/api/projects/join",
        json={"invite_code": "LEADER123"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "You are already the Group Leader"
def test_existing_member_cannot_join_again(
    client, db_session, test_user
):
    owner = User(
        full_name="Project Leader",
        email="leader2@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        name="Existing Member Test",
        description="Testing duplicate membership",
        type="Group",
        status="Ongoing",
        invite_code="MEMBER123",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    membership = ProjectMember(
        project_id=project.id,
        user_id=test_user.id,
        role="Developer",
    )
    db_session.add(membership)
    db_session.commit()

    response = client.post(
        "/api/projects/join",
        json={"invite_code": "MEMBER123"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "You are already a member of this project"
def test_member_cannot_change_another_members_role(
    client, db_session, test_user
):
    owner = User(
        full_name="Project Leader",
        email="leader3@example.com",
        password_hash="test-password",
    )
    another_member = User(
        full_name="Another Member",
        email="another@example.com",
        password_hash="test-password",
    )
    db_session.add_all([owner, another_member])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(another_member)

    project = Project(
        name="Role Permission Test",
        description="Testing role permissions",
        type="Group",
        status="Ongoing",
        invite_code="ROLE12345",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    db_session.add_all([
        ProjectMember(
            project_id=project.id,
            user_id=test_user.id,
            role="Developer",
        ),
        ProjectMember(
            project_id=project.id,
            user_id=another_member.id,
            role="Designer",
        ),
    ])
    db_session.commit()

    response = client.put(
        f"/api/projects/{project.id}/members/{another_member.id}/role",
        json={"new_role": "Tester"},
    )

    assert response.status_code == 403
def test_invite_code_hidden_from_normal_member(
    client, db_session, test_user
):
    owner = User(
        full_name="Project Leader",
        email="leader4@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        name="Invite Privacy Test",
        description="Testing invite code visibility",
        type="Group",
        status="Ongoing",
        invite_code="PRIVATE123",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    membership = ProjectMember(
        project_id=project.id,
        user_id=test_user.id,
        role="Developer",
    )
    db_session.add(membership)
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.id}/members"
    )

    assert response.status_code == 200
    assert response.json()["invite_code"] is None
def test_member_can_leave_group_project(
    client, db_session, test_user
):
    owner = User(
        full_name="Project Leader",
        email="leader5@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        name="Leave Project Test",
        description="Testing member leaving",
        type="Group",
        status="Ongoing",
        invite_code="LEAVE123",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    db_session.add_all([
        ProjectMember(
            project_id=project.id,
            user_id=owner.id,
            role="Project Manager",
        ),
        ProjectMember(
            project_id=project.id,
            user_id=test_user.id,
            role="Developer",
        ),
    ])
    db_session.commit()

    response = client.delete(
        f"/api/projects/{project.id}/members/me"
    )

    assert response.status_code == 200

    membership = db_session.query(ProjectMember).filter_by(
        project_id=project.id,
        user_id=test_user.id,
    ).first()

    assert membership is None
def test_group_leader_cannot_leave_without_transfer(
    client, db_session, test_user
):
    project = Project(
        name="Leader Leave Test",
        description="Testing leader leaving",
        type="Group",
        status="Ongoing",
        invite_code="LEADER456",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    db_session.add(
        ProjectMember(
            project_id=project.id,
            user_id=test_user.id,
            role="Project Manager",
        )
    )
    db_session.commit()

    response = client.delete(
        f"/api/projects/{project.id}/members/me"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "You must transfer project ownership before leaving."
    )
def test_solo_project_owner_cannot_leave(
    client, db_session, test_user
):
    project = Project(
        name="Solo Leave Test",
        description="Testing solo owner leaving",
        type="Solo",
        status="Ongoing",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    response = client.delete(
        f"/api/projects/{project.id}/members/me"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "You cannot leave your Solo project. Please delete the project instead."
    )
def test_member_tasks_are_unassigned_when_leaving(
    client, db_session, test_user
):
    owner = User(
        full_name="Project Leader",
        email="leader6@example.com",
        password_hash="test-password",
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        name="Task Unassignment Test",
        description="Testing task unassignment",
        type="Group",
        status="Ongoing",
        invite_code="TASK12345",
        owner_id=owner.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    db_session.add_all([
        ProjectMember(
            project_id=project.id,
            user_id=owner.id,
            role="Project Manager",
        ),
        ProjectMember(
            project_id=project.id,
            user_id=test_user.id,
            role="Developer",
        ),
    ])
    db_session.commit()

    task = ProjectTask(
        project_id=project.id,
        title="Member's Task",
        assignee_id=test_user.id,
        created_by_id=owner.id,
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    response = client.delete(
        f"/api/projects/{project.id}/members/me"
    )

    assert response.status_code == 200

    db_session.refresh(task)
    assert task.assignee_id is None

def test_member_tasks_are_unassigned_when_removed(
    client, db_session, test_user
):
    member = User(
        full_name="Member To Remove",
        email="remove@example.com",
        password_hash="test-password",
    )
    db_session.add(member)
    db_session.commit()
    db_session.refresh(member)

    project = Project(
        name="Remove Member Task Test",
        description="Testing task unassignment on removal",
        type="Group",
        status="Ongoing",
        invite_code="REMOVE123",
        owner_id=test_user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    db_session.add_all([
        ProjectMember(
            project_id=project.id,
            user_id=test_user.id,
            role="Project Manager",
        ),
        ProjectMember(
            project_id=project.id,
            user_id=member.id,
            role="Developer",
        ),
    ])
    db_session.commit()

    task = ProjectTask(
        project_id=project.id,
        title="Assigned Member Task",
        assignee_id=member.id,
        created_by_id=test_user.id,
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    response = client.delete(
        f"/api/projects/{project.id}/members/{member.id}"
    )

    assert response.status_code == 200

    db_session.refresh(task)
    assert task.assignee_id is None
