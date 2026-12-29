from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

from app.config import settings

client = MongoClient(settings.mongo_url)
db = client[settings.mongo_db]


def to_object_id(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except InvalidId:
        return None
