from fastapi import Depends, FastAPI

from app.routers import stations, groups
from app.security import CurrentUser, get_current_user

app = FastAPI(title="Cluster Service", root_path="/api/cluster")
app.include_router(stations.router)
app.include_router(groups.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "cluster"
    }

@app.get("/me")
def me(user: CurrentUser = Depends(get_current_user)):
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role
    }
