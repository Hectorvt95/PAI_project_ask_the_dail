from pymongo import MongoClient, errors

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"


def print_summary(collection):
    print("Debate chunks:", collection.count_documents({}))
    print("Debate sections:", len(collection.distinct("section_id")))
    print("Sitting days:", len(collection.distinct("date")))

    first = collection.find({}, {"_id": 0, "date": 1}).sort("date", 1).limit(1)
    last = collection.find({}, {"_id": 0, "date": 1}).sort("date", -1).limit(1)
    for chunk in first:
        print("First date:", chunk["date"])
    for chunk in last:
        print("Last date:", chunk["date"])

    print("\nChunks per house:")
    for house in collection.distinct("house"):
        print(f"  {house}: {collection.count_documents({'house': house})}")

    total_words = 0
    chunk_count = 0
    for chunk in collection.find({}, {"_id": 0, "word_count": 1}):
        total_words += chunk["word_count"]
        chunk_count += 1
    if chunk_count > 0:
        print(f"\nAverage words per chunk: {round(total_words / chunk_count, 1)}")


def main():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DATABASE_NAME]["clean_debates"]
        print_summary(collection)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


if __name__ == "__main__":
    main()
