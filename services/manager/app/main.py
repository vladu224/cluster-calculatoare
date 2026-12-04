from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.database import create_indexes, db
from app.links import API_ROOT
from app.security import CurrentUser, get_current_user


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_indexes()
    yield


app = FastAPI(title="Manager Service", root_path=API_ROOT, lifespan=lifespan)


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
