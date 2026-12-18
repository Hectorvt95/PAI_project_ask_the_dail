from pymongo import MongoClient, errors, UpdateOne
from sentence_transformers import SentenceTransformer


client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
COLLECTION_NAME = "ask_the_dail"
COLLECTION = db[COLLECTION_NAME]
INDEX_NAME = "ask_the_dail_vector_index"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def vectorise():
    #model to use from hugging face
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    #this will include merged collections from mongo db - this part filters the embedding col and it retrieves then text and title
    records = list(COLLECTION.find({"embedding":{"$exists":False}}, {"text":1,"title":1}))
    print(f"{len(records)} records without an embedding")

    #records are encoded in batches, which is much faster than one record at a time
    BATCH = 500
    for start in range(0, len(records), BATCH):
        batch = records[start:start + BATCH]

        texts = []
        for record in batch:
            texts.append(f"text: {record.get('text', '')}  \ntitle: {record.get('title', '')}")

        vectors = model.encode(
                            texts,
                            normalize_embeddings=True,
                            batch_size=64).tolist()

        updates = []
        for record, vector in zip(batch, vectors):
            updates.append(UpdateOne({"_id": record["_id"]}, {"$set": {"embedding": vector}}))

        result = COLLECTION.bulk_write(updates)
        print(f"Embedded {start + len(batch)} of {len(records)} records ({result.modified_count} updated)")

    #client.close()



def create_vector_index():

    names = []
    for index in COLLECTION.list_search_indexes():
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
    print(f"Created the vector index {INDEX_NAME}. It can take a minute before searches find results.")


def prepare_vector_search():
    vectorise()
    create_vector_index()