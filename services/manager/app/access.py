from bson import ObjectId
from fastapi import HTTPException

from auth_client import Role
from app.database import db
from app.security import CurrentUser


def is_admin(user: CurrentUser) -> bool:
    return user.role == Role.ADMINISTRATOR


def get_maintainer_id(user: CurrentUser) -> ObjectId | None:
    document = db.users.find_one({"id_user_grpc": str(user.id)})
    if document is None:
        return None
    return document["_id"]


def get_query(user: CurrentUser) -> list[dict] | None:
    if is_admin(user):
        return {}

    maintainer_id = get_maintainer_id(user)
    if maintainer_id is None:
        return None

    filters = {
        "$or": [
            {"id_users": maintainer_id},
            {"id_users": []}
        ]
    }

    return filters


def check_access(user: CurrentUser, document: dict) -> None:
    if is_admin(user):
        return

    maintainer_id = get_maintainer_id(user)
    if maintainer_id is None or maintainer_id not in document["id_users"]:
        raise HTTPException(403, "You are not assigned to this resource")