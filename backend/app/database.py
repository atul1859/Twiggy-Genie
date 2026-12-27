import mongomock
from pymongo import MongoClient

from app.config import env

_db = None


def connect():
    """MongoDB if MONGO_URL is set (failure is fatal), otherwise in-memory."""
    global _db
    url = env("MONGO_URL")
    if url:
        client = MongoClient(url, serverSelectionTimeoutMS=5000, tz_aware=True)
        client.admin.command("ping")
        print("MongoDB connected")
    else:
        client = mongomock.MongoClient(tz_aware=True)
        print("WARNING: MONGO_URL not set, using an in-memory database")
    _db = client[env("DATABASE_NAME", "twiggy_genie")]
    _db.users.create_index("email", unique=True)
    _db.sessions.create_index("token", unique=True)
    _db.dishes.create_index("restaurant_id")
    _db.orders.create_index("user_id")
    return _db


def db():
    return _db if _db is not None else connect()
