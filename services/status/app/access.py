from bson import ObjectId
from fastapi import HTTPException

from auth_client import Role

from app.database import db
from app.security import CurrentUser


def is_admin(user: CurrentUser) -> bool:
    return user.role == Role.ADMINISTRATOR


def get_maintainer_id(user: CurrentUser) -> ObjectId | None:
    mongo_user = db.users.find_one({"id_user_grpc": str(user.id)})
    if mongo_user is None:
        return None
    return mongo_user["_id"]


def task_query(user: CurrentUser) -> dict | None:
    if is_admin(user):
        return {}
    
    maintainer_id = get_maintainer_id(user)
    if maintainer_id is None:
        return None

    return {"id_user": maintainer_id}


def check_task_access(user: CurrentUser, task: dict):
    if is_admin(user):
        return
    maintainer_id = get_maintainer_id(user)
    if maintainer_id is None or task["id_user"] != maintainer_id:
        raise HTTPException(403, "This task was launched by another user")