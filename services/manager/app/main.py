from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.database import create_indexes, db
from app.links import API_ROOT, root_url, computers_url, clusters_url, users_url, tasks_url
from app.security import CurrentUser, get_current_user
from app.routers import computers, clusters, users, scripts, tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_indexes()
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
