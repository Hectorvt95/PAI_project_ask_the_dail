from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 5

SOURCES = [
    {
        "name": "debate",
        "collection": "clean_debates",
        "vector_index": "debate_vector_index",
        "title": "title",
        "date": "date",
        "member": "speakers",
        "text": ["text"]
    },
    {
        "name": "question",
        "collection": "clean_questions",
        "vector_index": "question_vector_index",
        "title": "topic",
        "date": "date",
        "member": "deputy",
        "text": ["questionText", "answerText"]
    }
    # Third dataset: add its entry here when it is ready, for example:
    # {
    #     "name": "bill",
    #     "collection": "clean_bills",
    #     "vector_index": "bill_vector_index",
    #     "title": "title",
    #     "date": "date",
    #     "member": "sponsor",
    #     "text": ["text"]
    # }
]


def as_date(value):
    text = str(value)
    if len(text) == 8 and text.isdigit():
        return f"{text[:4]}-{text[4:6]}-{text[6:]}"
    return text


def to_common_format(record, source, score):
    parts = []
    for field in source["text"]:
        value = record.get(field)
        if isinstance(value, str):
            parts.append(value)

    return {
        "source": source["name"],
        "title": record.get(source["title"]),
        "date": as_date(record.get(source["date"])),
        "member": record.get(source["member"]),
        "text": " ".join(parts),
        "score": round(score, 3)
    }


def fields_to_return(source):
    fields = {"_id": 0, source["title"]: 1, source["date"]: 1, source["member"]: 1}
    for field in source["text"]:
        fields[field] = 1
    return fields


def semantic_search_source(db, source, query_vector):
    fields = fields_to_return(source)
    fields["score"] = {"$meta": "vectorSearchScore"}

    results = db[source["collection"]].aggregate([
        {
            "$vectorSearch": {
                "index": source["vector_index"],
                "path": "embedding",
                "queryVector": query_vector,
                "numCandidates": 100,
                "limit": TOP_K
            }
        },
        {"$project": fields}
    ])

    found = []
    for record in results:
        found.append(to_common_format(record, source, record["score"]))
    return found


def keyword_search_source(db, source, question):
    fields = fields_to_return(source)
    fields["score"] = {"$meta": "textScore"}

    results = db[source["collection"]].find(
        {"$text": {"$search": question}},
        fields
    ).sort([("score", {"$meta": "textScore"})]).limit(TOP_K)

    found = []
    for record in results:
        found.append(to_common_format(record, source, record["score"]))
    return found


def get_score(result):
    return result["score"]


def combined_search(db, model, question, method):
    query_vector = None
    if method == "semantic":
        query_vector = model.encode(question, normalize_embeddings=True).tolist()

    all_results = []
    for source in SOURCES:
        try:
            if method == "semantic":
                all_results.extend(semantic_search_source(db, source, query_vector))
            else:
                all_results.extend(keyword_search_source(db, source, question))
        except errors.OperationFailure as error:
            print(f"  Skipped {source['name']}: {error.details.get('errmsg', error)}")

    all_results.sort(key=get_score, reverse=True)
    return all_results[:TOP_K]


def print_results(heading, results):
    print(f"\n{heading}")
    if len(results) == 0:
        print("  No results found")
        return

    for result in results:
        print(f"  {result['score']} | {result['source']} | {result['date']} | {result['title']}")
        print(f"     by {result['member']}")
        print(f"     {result['text'][:150]}...")


def main():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        db = client[DATABASE_NAME]
        model = SentenceTransformer(MODEL_NAME)

        question = input("Ask a question: ").strip()
        if question == "":
            print("Please type a question.")
            return

        semantic_results = combined_search(db, model, question, "semantic")
        keyword_results = combined_search(db, model, question, "keyword")

        print_results("Semantic search (by meaning)", semantic_results)
        print_results("Keyword search (by exact words)", keyword_results)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


if __name__ == "__main__":
    main()
