from fastapi import Depends, HTTPException, status, Query, WebSocketException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.models.user import User
from app.models.course import Course
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.utils.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your account is deactivated.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user
def get_project_for_member(project_id: int, db: Session, user: User) -> Project:
    """Return a project only when the user owns it or is a member."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id:
        membership = db.execute(
            select(ProjectMember.id).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user.id,
            )
        ).first()
        if membership is None:
            raise HTTPException(status_code=403, detail="Not allowed")
    return project


def get_owned_course(
    course_id: int,
    current_user: User,
    db: Session
) -> Course:
    """Fetch a course only when it belongs to the authenticated user."""
    
    course = db.execute(select(Course).where(Course.id == course_id, Course.owner_id == current_user.id)).scalars().first()

    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    return course

def get_current_user_ws(
    token: str = Query(...),  
    db: Session = Depends(get_db),
) -> User:
    print("WS dependency reached")
    try:
        return get_current_user(token=token, db=db)  
    except HTTPException: 
        print("WS dependency reached")
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)