from bson import ObjectId
from pymongo.client_session import ClientSession
from pymongo.collection import Collection

from app.database import client, db


def get_or_create_user(
    id_user_grpc: str,
    username: str,
    session: ClientSession
) -> ObjectId:
    user = db.users.find_one({"id_user_grpc": id_user_grpc}, session=session)
    if user is not None:
        return user["_id"]

    new_user = {
        "id_user_grpc": id_user_grpc,
        "username": username,
        "id_comp_clust": []
    }
    result = db.users.insert_one(new_user, session=session)
    return result.inserted_id