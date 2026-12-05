from app.routers import auth, dashboard, course, course_note, course_task, projects, chat, project_tasks, project_files
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Request
from pathlib import Path
from fastapi import FastAPI

app = FastAPI(debug=True)

BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI()
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(course.router)
app.include_router(course_note.router)
app.include_router(course_task.router)
app.include_router(projects.router)
app.include_router(chat.router)
app.include_router(project_tasks.router)
app.include_router(project_files.router)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", include_in_schema=False)
def home_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={},
    )
