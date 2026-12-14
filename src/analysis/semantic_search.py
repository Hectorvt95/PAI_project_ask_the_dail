from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "clean_debates"
INDEX_NAME = "debate_vector_index"
BATCH_SIZE = 500
TOP_K = 5


def embed_chunks(collection, model):
    chunks = list(collection.find({"embedding": {"$exists": False}}, {"title": 1, "text": 1}))
    print(f"{len(chunks)} debate chunks need an embedding")

    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start:start + BATCH_SIZE]

        texts = []
        for chunk in batch:
            texts.append(f"{chunk.get('title', '')}. {chunk.get('text', '')}")

        vectors = model.encode(texts, normalize_embeddings=True, batch_size=64).tolist()

        for i in range(len(batch)):
            collection.update_one({"_id": batch[i]["_id"]}, {"$set": {"embedding": vectors[i]}})

        print(f"Embedded {start + len(batch)} of {len(chunks)} chunks")


def create_vector_index(db):
    collection = db[COLLECTION_NAME]

    names = []
    for index in collection.list_search_indexes():
        names.append(index["name"])

    if INDEX_NAME in names:
        print(f"The vector index {INDEX_NAME} already exists")
        return

    db.command({
        "createSearchIndexes": COLLECTION_NAME,
        "indexes": [{
            "name": INDEX_NAME,
            "type": "vectorSearch",
            "definition": {
                "fields": [{
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": 384,
                    "similarity": "cosine"
                }]
            }
        }]
    })
    print(f"Created the vector index {INDEX_NAME}.")
    print("It can take a minute before searches find results.")


def semantic_search(collection, model, question):
    query_vector = model.encode(question, normalize_embeddings=True).tolist()

    results = collection.aggregate([
        {
            "$vectorSearch": {
                "index": INDEX_NAME,
                "path": "embedding",
                "queryVector": query_vector,
                "numCandidates": 100,
                "limit": TOP_K
            }
        },
        {
            "$project": {
                "_id": 0,
                "title": 1,
                "date": 1,
                "speakers": 1,
                "text": 1,
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ])
    return list(results)


def keyword_search(collection, question):
    results = collection.find(
        {"$text": {"$search": question}},
        {"_id": 0, "title": 1, "date": 1, "speakers": 1, "text": 1, "score": {"$meta": "textScore"}}
    ).sort([("score", {"$meta": "textScore"})]).limit(TOP_K)
    return list(results)


def print_results(heading, results):
    print(f"\n{heading}")
    if len(results) == 0:
        print("  No results found")
        return

    for result in results:
        print(f"  {round(result['score'], 3)} | {result['date']} | {result['title']}")
        print(f"     {result['text'][:150]}...")


def main():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        db = client[DATABASE_NAME]
        collection = db[COLLECTION_NAME]

        model = SentenceTransformer(MODEL_NAME)
        embed_chunks(collection, model)
        create_vector_index(db)

        question = input("\nAsk a question about the debates: ").strip()
        if question == "":
            print("Please type a question.")
            return

        print_results("Semantic search (by meaning)", semantic_search(collection, model, question))
        print_results("Keyword search (by exact words)", keyword_search(collection, question))
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    except errors.OperationFailure as error:
        print(f"Error: MongoDB could not run the search: {error}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
