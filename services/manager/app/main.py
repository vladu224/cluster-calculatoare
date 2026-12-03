from fastapi import Depends, FastAPI
from sqlalchemy import text

from app.database import SessionLocal
from app.links import API_ROOT
from app.routers import computers, clusters
from app.security import CurrentUser, get_current_user


app = FastAPI(title="Manager Service", root_path=API_ROOT)

app.include_router(computers.router)
app.include_router(clusters.router)


@app.get("/health")
def health():
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
        
    return {
        "status": "ok",
        "service": "manager"
    }


@app.get("/me")
def me(user: CurrentUser = Depends(get_current_user)):
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role
    }
