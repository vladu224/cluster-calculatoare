from fastapi import Depends, FastAPI

from app.routers import clusters, computers
from app.security import CurrentUser, get_current_user

app = FastAPI(title="Manager Service", root_path="/api/manager")
app.include_router(computers.router)
app.include_router(clusters.router)


@app.get("/health")
def health():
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
