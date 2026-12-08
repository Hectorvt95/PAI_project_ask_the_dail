"""
MongoDB storage for the debates: connect, upsert raw records, save clean records.
"""
from datetime import datetime, timezone

from src.utils import config

_client = None


def get_db():
    """Return the database. Raises a clear error if MongoDB is not running or the address is wrong."""
    global _client
    from pymongo import MongoClient
    from pymongo.errors import ConfigurationError, ServerSelectionTimeoutError

    if _client is None:
        try:
            _client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
        except ConfigurationError as exc:
            raise ValueError(f"MONGO_URI '{config.MONGO_URI}' is not a valid MongoDB address") from exc
    try:
        _client.admin.command("ping")
    except ServerSelectionTimeoutError as exc:
        _client = None
        raise ConnectionError(f"Cannot reach MongoDB at {config.MONGO_URI}. "
                              "Is the Docker container running? (docker compose up -d)") from exc
    return _client[config.MONGO_DB]


def upsert_raw(collection, record_id, record, source, extra=None):
    """
    Insert or update one raw API record (never duplicates: _id = its Oireachtas URI).
    Returns True if it was new. Only the listed fields are set, so fields added later
    (e.g. xml_sections) are kept.
    """
    fields = {"source": source, "fetched_at": datetime.now(timezone.utc), "record": record}
    if extra:
        fields.update(extra)
    result = collection.update_one({"_id": record_id}, {"$set": fields}, upsert=True)
    return result.upserted_id is not None


def save_clean_debates(db, records):
    """Rebuild clean_debates from a list of clean chunk records, with its indexes."""
    target = db.clean_debates
    target.delete_many({})
    if records:
        target.insert_many(records)
    target.create_index("date")
    target.create_index("member")
    target.create_index([("title", "text"), ("text", "text")], name="title_text")
    return target.count_documents({})
