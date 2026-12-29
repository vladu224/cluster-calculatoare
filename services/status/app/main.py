from fastapi import Depends, FastAPI

from app.security import CurrentUser, get_current_user

from app.database import db
from app.links import API_ROOT, root_url, tasks_url
from app.routers import tasks, notifications


app = FastAPI(title="Job Status Service", root_path=API_ROOT)
app.include_router(tasks.router)
app.include_router(notifications.router)


@app.get("/")
def api_root():
    return {
        "links": {
            "self": {"href": root_url()},
            "tasks": {"href": tasks_url()},
        }
    }


@app.get("/health")
def health():
    db.command("ping")
    return {
        "status": "ok"
    }


@app.get("/me")
def me(user: CurrentUser = Depends(get_current_user)):
    return user