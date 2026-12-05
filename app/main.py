from app.routers import (
    auth,
    admin,
    chat,
    course,
    course_note,
    course_task,
    dashboard,
    project_files,
    project_notifications,
    project_tasks,
    projects,
    ai_task_suggester,
    project_members,
)
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Request
from pathlib import Path


app = FastAPI(debug=True)

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

@app.get("/health")
async def root():
    return {"message": "Hello World"}


BASE_DIR = Path(__file__).resolve().parent.parent

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(course.router)
app.include_router(course_note.router)
app.include_router(course_task.router)
app.include_router(projects.router)
app.include_router(chat.router)
app.include_router(project_members.router)
app.include_router(project_tasks.router)
app.include_router(project_notifications.global_router)
app.include_router(project_files.router)
app.include_router(admin.router)
app.include_router(ai_task_suggester.router)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", include_in_schema=False)
def home_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={},
    )
