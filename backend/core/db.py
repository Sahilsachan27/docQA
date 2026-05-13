
import os
from pymongo import MongoClient
from django.conf import settings


_client = None
_db = None


def get_mongo_client():
    """Get or create MongoDB client singleton."""
    global _client
    if _client is None:
        uri = getattr(settings, "MONGODB_URI", None) or os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        _client = MongoClient(uri)
    return _client


def get_database():
    """Get the MongoDB database instance."""
    global _db
    if _db is None:
        db_name = getattr(settings, "MONGODB_NAME", None) or os.getenv("MONGODB_NAME", "docqa")
        client = get_mongo_client()
        _db = client[db_name]
    return _db


class _LazyDB:
    """Lazy proxy so `from core.db import db` works but defers connection."""
    def __getattr__(self, name):
        return getattr(get_database(), name)

    def __getitem__(self, name):
        return get_database()[name]


# Module-level singleton for easy import
# Usage: from core.db import db
#        db.documents.find_one(...)
db = _LazyDB()

