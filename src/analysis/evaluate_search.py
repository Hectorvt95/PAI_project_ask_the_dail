from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 5



SOURCES = [
    {
        "name": "ask_the_dail",
        "collection": "ask_the_dail",
        "vector_index": "ask_the_dail_vector_index",
        "title": "title",
        "text": ["text"]
    }
]

TESTS = {
    "Test 1 | Exact words": {
        "query": "Act to prohibit the ownership of veterinary practices by persons",
        "expected_id": "https://data.oireachtas.ie/ie/oireachtas/bill/2025/69"
    },
    "Test 2 | Paraphrased query": {
        "query": "how local authorities can support artists access with more low-cost spaces",
        "expected_id": "https://data.oireachtas.ie/ie/oireachtas/bill/2024/101"
    },
    "Test 3 | Parliamentary question": {
        "query": "When does the Irish government plan to introduce a law restricting trade with Israeli settlements in accordance with the International Court of Justice rulings?",
        "expected_id": "https://data.oireachtas.ie/ie/oireachtas/question/2025-01-22/pq_205"
    }
}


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
        "_id": str(record["_id"]),
        "source": source["name"],
        "title": record.get(source["title"]),
        "text": " ".join(parts),
        "score": round(score, 3)
    }


def fields_to_return(source):
    fields = {
        "_id": 1,
        source["title"]: 1
    }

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
        found.append(
            to_common_format(record, source, record["score"])
        )

    return found


def keyword_search_source(db, source, question):
    fields = fields_to_return(source)
    fields["score"] = {"$meta": "textScore"}

    results = db[source["collection"]].find(
        {"$text": {"$search": question}},
        fields
    ).sort([
        ("score", {"$meta": "textScore"})
    ]).limit(TOP_K)

    found = []

    for record in results:
        found.append(
            to_common_format(record, source, record["score"])
        )

    return found


def get_score(result):
    return result["score"]


def combined_search(db, model, question, method):

    if method == "semantic":
        query_vector = model.encode(
            question,
            normalize_embeddings=True
        ).tolist()

    all_results = []

    for source in SOURCES:
        try:
            if method == "semantic":
                all_results.extend(
                    semantic_search_source(db, source, query_vector)
                )
            else:
                all_results.extend(
                    keyword_search_source(db, source, question)
                )

        except errors.OperationFailure as error:
            print(f"  Skipped {source['name']}: {error}")

    all_results.sort(key=get_score, reverse=True)

    return all_results[:TOP_K]


def print_results(heading, results, expected_id):
    print(f"\n{heading}")
    print("-" * 80)

    found = False

    if len(results) == 0:
        print("  No results found")

    for i, result in enumerate(results, start=1):

        print(
            f"  {i}. {result['score']} | "
            f"{result['source']} | "
            f"{result['title']} | "
        )

        print(f"     ID: {result['_id']}")
        print(f"     {result['text'][:150]}...")

        if result["_id"] == str(expected_id):
            found = True
            print(f"     >>> Expected document found at position {i}")

    print(f"\nExpected ID: {expected_id}")
    print(f"Test result: {'SUCCESS' if found else 'FAIL'}")

    return found


def main():
    client = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000
    )




    try:
        client.admin.command("ping")

        db = client[DATABASE_NAME]
        # db[DATABASE_NAME].create_index([
        #     ("title", "text"),
        #     ("text", "text")
        # ])

        model = SentenceTransformer(MODEL_NAME)

        semantic_success = 0
        keyword_success = 0

        for test_name, test in TESTS.items():

            question = test["query"]
            expected_id = test["expected_id"]

            print("\n" + "=" * 80)
            print(f"TEST: {test_name}")
            print(f"Query: {question}")
            print(f"Expected ID: {expected_id}")
            print("=" * 80)

            # Semantic search
            semantic_results = combined_search(
                db, model, question, "semantic"
            )

            if print_results(
                "Semantic search",
                semantic_results,
                expected_id
            ):
                semantic_success += 1

            # Keyword search
            keyword_results = combined_search(
                db, model, question, "keyword"
            )

            if print_results(
                "Keyword search",
                keyword_results,
                expected_id
            ):
                keyword_success += 1

        # Evaluation summary
        total_tests = len(TESTS)

        print("\n" + "=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)

        print(f"Total tests: {total_tests}")
        print(f"Top K: {TOP_K}")

        print("\nSemantic search")
        print(f"Success: {semantic_success}")
        print(f"Fail: {total_tests - semantic_success}")
        print(f"Hit Rate@{TOP_K}: {semantic_success / total_tests:.2%}")

        print("\nKeyword search")
        print(f"Success: {keyword_success}")
        print(f"Fail: {total_tests - keyword_success}")
        print(f"Hit Rate@{TOP_K}: {keyword_success / total_tests:.2%}")

        print("=" * 80)

    except errors.ServerSelectionTimeoutError:
        print(
            f"Error: cannot reach MongoDB at {MONGO_URI}. "
            "Is the Docker container running?"
        )

    finally:
        client.close()


if __name__ == "__main__":
    main()