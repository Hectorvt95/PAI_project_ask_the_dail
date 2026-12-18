from pymongo import MongoClient, errors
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

    #we have to extract the text for each record
    text = []

    for record in records:
        _id = record.get("_id")
        text = []
        text.append(
            f"text: {record.get('text', '')}  \n"
            f"title: {record.get('title', '')}"
        )

        vectors = model.encode(
                            text,
                            normalize_embeddings=True,
                            batch_size=64).tolist()

        result = COLLECTION.update_one(
            {"_id": _id},
            {"$set": {"embedding": vectors[0]}},
            upsert=True)

        if result.upserted_id:
            print(f"Record with id {_id} saved as vector")
        elif result.modified_count:
            print(f"Record with id {_id} updated with embedding vectors")
        else:
            print(f"Record with id {_id} already exists without changes")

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