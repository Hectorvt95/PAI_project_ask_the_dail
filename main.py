from sentence_transformers import SentenceTransformer
from pymongo import MongoClient

from analysis import debates_exploratory

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def main():
    query = input("Ask a question: ")
    query_vector = model.encode(
        query,
        normalize_embeddings=True,
    ).tolist()

    client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true")
    try:
        #this just selects where the target is
        db = client["ask_the_dail"]["ask_the_dail"]

        results = db.aggregate([

            {
                "$vectorSearch": {
                    "index": "ask_the_dail_vector_index",
                    "path": "embedding",
                    "queryVector": query_vector,
                    "numCandidates": 100,
                    "limit": 10,
                }
            },
            {
                "$project": {    #here we could also take dates, who responded, etc
                    "type": 1,
                    "title": 1,
                    "text": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            }
        ])

        #results its a PyMongo CommandCursor object, however we can iterate them as well
        if not results:
            print("No matches found")
        for result in results:
            print(result["score"], result.get("type", ""))
            print(result.get("title", ""))
            print(result.get("text", "") + "\n\n")


    finally:
        client.close()


if __name__ == "__main__":
    main()

