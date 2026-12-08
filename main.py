from sentence_transformers import SentenceTransformer
from pymongo import MongoClient

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def main():
    query = input("Ask a question: ")
    query_vector = model.encode(
        query,
        normalize_embeddings=True,
    ).tolist()

    client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true")
    try:
        questions = client["ask_the_dail"]["questions"]
        results = questions.aggregate([
            {
                "$vectorSearch": {
                    "index": "question_vector_index",
                    "path": "embedding",
                    "queryVector": query_vector,
                    "numCandidates": 100,
                    "limit": 10,
                }
            },
            {
                "$project": {
                    "questionText": 1,
                    "answerText": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            },
        ])

        if not results:
            print("No matches found")
        for result in results:
            print(result["score"], result.get("questionText", ""))
            print(result.get("answerText", ""), "\n")

    finally:
        client.close()


if __name__ == "__main__":
    main()

