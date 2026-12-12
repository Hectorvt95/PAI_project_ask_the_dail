import json
import os
import pprint
from pathlib import Path

from pymongo import MongoClient, errors

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"

#CHUNKS_FILE = "data/processed/debates_chunks.json"
CHUNKS_FILE = Path(__file__).resolve().parents[2]/ "data" / "processed" / "debates_chunks.json"


def load_chunks():
    if not os.path.exists(CHUNKS_FILE):
        print(f"Error: {CHUNKS_FILE} not found. Run transform_debates.py first.")
        return []
    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_chunks(collection, chunks):
    deleted = collection.delete_many({})
    print(f"Removed {deleted.deleted_count} old chunks")

    collection.insert_many(chunks)
    print(f"Inserted {collection.count_documents({})} chunks into clean_debates")


def create_indexes(collection):
    collection.create_index("date")
    collection.create_index("speakers")
    collection.create_index([("title", "text"), ("text", "text")], name="title_text")
    print("Created indexes on date, speakers, and a text index on title + text")


def show_example_queries(collection):
    print("\n1. Number of chunks from 2025 onwards:")
    print(collection.count_documents({"date": {"$gte": "2025-01-01"}}))

    print("\n2. The three most recent chunks (title, date, speakers):")
    results = collection.find(
        {},
        {"_id": 0, "title": 1, "date": 1, "speakers": 1}
    ).sort("date", -1).limit(3)
    for chunk in results:
        pprint.pprint(chunk)

    print("\n3. Debate titles about housing ($regex, ignoring case):")
    titles = collection.distinct("title", {"title": {"$regex": "housing", "$options": "i"}})
    for title in titles[:5]:
        print(" -", title)

    print("\n4. Keyword search for 'mental health services' ($text), best matches first:")
    results = collection.find(
        {"$text": {"$search": "mental health services"}},
        {"_id": 0, "title": 1, "date": 1, "score": {"$meta": "textScore"}}
    ).sort([("score", {"$meta": "textScore"})]).limit(3)
    for chunk in results:
        pprint.pprint(chunk)


def main():
    chunks = load_chunks()
    if len(chunks) == 0:
        return

    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DATABASE_NAME]["clean_debates"]
        save_chunks(collection, chunks)
        create_indexes(collection)
        show_example_queries(collection)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


if __name__ == "__main__":
    main()
