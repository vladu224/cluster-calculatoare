from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

from app.config import settings


client = MongoClient(settings.mongo_url)
db = client[settings.mongo_db]


def create_indexes() -> None:
    db.users.create_index("id_user_grpc", unique=True)
    db.computers.create_index("ip", unique=True)
    db.computers.create_index("hostname", unique=True, sparse=True)
    db.clusters.create_index("name", unique=True)


def to_object_id(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except Exception:
        return None


def to_strings(object_ids: list[ObjectId]) -> list[str]:
    strings = []
    for object_id in object_ids:
        strings.append(str(object_id))
    return strings