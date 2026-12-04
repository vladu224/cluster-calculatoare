from pymongo import MongoClient

from app.config import settings


client = MongoClient(settings.mongo_url)
db = client[settings.mongo_db]


def create_indexes() -> None:
    db.users.create_index("id_user_grpc", unique=True)
    db.computers.create_index("ip", unique=True)
    db.computers.create_index("hostname", unique=True, sparse=True)
    db.clusters.create_index("name", unique=True)