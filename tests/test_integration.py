import pytest
from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer

from src.analysis import semantic_search


def get_database():
    client = MongoClient(semantic_search.MONGO_URI, serverSelectionTimeoutMS=3000)
    try:
        client.admin.command("ping")
    except errors.ServerSelectionTimeoutError:
        pytest.skip("MongoDB is not running, so the integration tests were skipped")
    return client[semantic_search.DATABASE_NAME]


# Test 7: stored debate chunks can be read back with their embeddings
def test_chunks_are_stored_with_embeddings():
    db = get_database()
    chunk = db["clean_debates"].find_one({"embedding": {"$exists": True}})

    assert chunk is not None
    assert len(chunk["embedding"]) == 384


# Test 8: semantic search uses the stored data and returns results
def test_semantic_search_returns_results():
    db = get_database()
    model = SentenceTransformer(semantic_search.MODEL_NAME)
    results = semantic_search.semantic_search(db["clean_debates"], model, "rent pressure zones")

    assert len(results) == 5
    assert "title" in results[0]


# Test 9: debates are in the team's merged collection
def test_debates_in_merged_collection():
    db = get_database()
    count = db["ask_the_dail"].count_documents({"type": "Debate"})

    assert count > 0
