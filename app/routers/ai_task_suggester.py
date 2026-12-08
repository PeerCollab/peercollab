from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db                    
from app.utils.dependencies import get_current_user              
from app.models.project_task import ProjectTask
from app.schemas.ai_task_suggester import (
    SuggestTasksRequest, AddTasksRequest, SuggestedTask,
)
from app.services.ai_task_suggester_service import (
    suggest_tasks,
    AIServiceError,
    InvalidProjectDescriptionError,
)
from app.utils.project_access import get_project_for_member as ensure_member

router = APIRouter(prefix="/api/projects/{project_id}/ai", tags=["AI Task Suggester"])


@router.post("/suggest-tasks", response_model=list[SuggestedTask])
def suggest(
    project_id: int,
    task_suggestion: SuggestTasksRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Check project access and return task suggestions for its description."""
    
    ensure_member(project_id, db, user)
    try:
        suggestions = suggest_tasks(task_suggestion.project_description)
    except InvalidProjectDescriptionError as e:
        raise HTTPException(422, str(e))
    except AIServiceError as e:
        if e.rate_limited:
            raise HTTPException(
                429,
                "The AI service is receiving too many requests. Please wait a minute and try again.",
            )
        raise HTTPException(503, str(e))
    return suggestions


@router.post("/add-tasks", status_code=201)
def add_selected_tasks(
    project_id: int,
    body: AddTasksRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Save selected suggestions as new To Do tasks on the project board."""
    ensure_member(project_id, db, user)

    last = (
        db.query(func.max(ProjectTask.position))
        .filter(ProjectTask.project_id == project_id, ProjectTask.status == "To Do")
        .scalar()
    )
    # Add new tasks after the existing To Do tasks, or start at zero if none exist.
    next_position = 0 if last is None else last + 1

    created = [
        ProjectTask(
            project_id=project_id,
            title=t.title,
            description=t.description,
            priority=getattr(t.priority, "value", t.priority),  # enum -> "High"
            status="To Do",
            position=next_position + i,
            created_by_id=user.id,
        )
        for i, t in enumerate(body.tasks)
    ]
    db.add_all(created)
    db.commit()
    return {"created": len(created)}