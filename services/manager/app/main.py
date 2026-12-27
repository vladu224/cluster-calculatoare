import logging

from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI

from app.config import settings
from app.database import create_indexes, db
from app.executor_client import executor_available
from app.links import API_ROOT, root_url, computers_url, clusters_url, users_url, tasks_url
from app.security import CurrentUser, get_current_user
from app.routers import computers, clusters, users, scripts, tasks


logging.basicConfig(level=logging.INFO)
log = logging.getLogger("startup")

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_indexes()

    if executor_available():
        log.info("Executor socket found at %s", settings.executor_socket)
    else:
        log.warning("Executor socket not found (EXECUTOR_SOCKET=%s): task launching runs in dummy mode", settings.executor_socket)

    if settings.job_status_url is not None:
        log.info("Job Status URL: %s", settings.job_status_url)
    else:
        log.warning("JOB_STATUS_URL not set: task links use a dummy address")
    
    yield


app = FastAPI(title="Manager Service", root_path=API_ROOT, lifespan=lifespan)

app.include_router(computers.router)
app.include_router(clusters.router)
app.include_router(users.router)
app.include_router(scripts.router)
app.include_router(tasks.router)


@app.get("/")
def api_root():
    return {
        "links": {
            "self": {"href": root_url()},
            "computers": {"href": computers_url()},
            "clusters": {"href": clusters_url()},
            "users": {"href": users_url()},
            "tasks": {"href": tasks_url()},
        }
    }


@app.get("/health")
def health():
    db.command("ping")        
    return {
        "status": "ok",
        "service": "manager"
    }


@app.get("/me")
def me(user: CurrentUser = Depends(get_current_user)):
    return {
        "id": str(user.id),
        "role": user.role.value
    }
