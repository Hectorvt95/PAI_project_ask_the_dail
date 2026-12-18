from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer
from pathlib import Path
from src.utils.validations import validate_query
from src.storage import searchMongo
import re
import sys

sys.path.append(str(Path.cwd().parent))
PATH_DIR= Path(__file__).resolve().parent.parent
TOP_K = 10

client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
COLLECTION_NAME = "ask_the_dail"
COLLECTION = db[COLLECTION_NAME]
INDEX_NAME = "ask_the_dail_vector_index"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Load pretrained model and collection
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

def keyword_search(collection, query):
    results = collection.find(
        {"$text": {"$search": query}},
        {"_id": 0, "title": 1, "text": 1, "score": {"$meta": "textScore"}}
    ).sort([("score", {"$meta": "textScore"})]).limit(TOP_K)
    return list(results)


def semantic_search(query):

    validate_query(query)

    query_embedding = model.encode(
                        query,
                        normalize_embeddings=True
                        ).tolist()

    results = COLLECTION.aggregate([
            {
                "$vectorSearch": {
                    "index": INDEX_NAME,
                    "path": "embedding",
                    "queryVector": query_embedding,
                    "numCandidates": 100,
                    "limit": TOP_K
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "title": 1,
                    "text": 1,                   
                    "score": {"$meta": "vectorSearchScore"}
                }
            }
        ])
    
    return list(results)


def get_collection_name_by_uri(_id):
    collection_patterns = {
        "bills": r"/oireachtas/bill/\d{4}/\d+$",
        "questions": r"/oireachtas/question/\d{4}-\d{2}-\d{2}/pq_\d+$",
        "debates": r"/debateRecord/(dail|seanad)/\d{4}-\d{2}-\d{2}/debate/"
    }

    for collection, pattern in collection_patterns.items():
        if re.search(pattern, _id):
            return collection

    return None


def enrich_results(query):
    results = semantic_search(query)

    if results:

        for res in results:
            _id = res.get("_id")
            uri = res.get("uri")
            collection = get_collection_name_by_uri(_id)
            data = {}

            if collection == "bills":
                data = searchMongo.get_bill_by_id(_id)
            elif collection == "questions":
                data = searchMongo.get_question_by_uri(_id, includeMembers=True, includeVotes=True)
            elif collection == "debates":
                data = searchMongo.get_debate_section_by_debate_id(_id, includeMembers=True, includeVotes=True)

            res["data_type"] = collection
            res["data"] = data

        # print(f"results: {results}")

    return results

