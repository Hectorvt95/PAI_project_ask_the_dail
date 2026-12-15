from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer

#mongo database connection
MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
merged_collection = db["ask_the_dail"]

# Load pretrained model and collection
model_name = "sentence-transformers/all-MiniLM-L6-v2"
index_name = "ask_the_dail_vector_index"
model = SentenceTransformer(model_name)

# Testing parameters
TOP_K = 5

#TODO update/add cases by document type
TESTS_CASES = {
    "Test 1 | Exact words": {
        "query": "Act to prohibit the ownership of veterinary practices by persons",
        "expected_id": "https://data.oireachtas.ie/ie/oireachtas/bill/2021/21"
    },
    "Test 2 | Paraphrased query": {
        "query": "how local authorities can support artists access with more low-cost spaces",
        "expected_id": "https://data.oireachtas.ie/ie/oireachtas/bill/2024/101"
    },
    "Test 3 | Parliamentary question": {
        "query": "When does the Irish government plan to introduce a law restricting trade with Israeli settlements in accordance with the International Court of Justice rulings?",
        "expected_id": "https://data.oireachtas.ie/ie/oireachtas/question/2026-07-28/pq_69"
    }
}

def semantic_search(query_vector):
    results = merged_collection.aggregate([
        {
            "$vectorSearch": {
                "index": index_name,
                "path": "embedding",
                "queryVector": query_vector,
                "numCandidates": 100,
                "limit": TOP_K
            }
        },
        {"$project": {
                "_id": 1,
                "title": 1,
                "text": 1,
                "score": {"$meta": "vectorSearchScore"}
            }}
    ])

    found = []

    for record in results:
        found.append({
           "_id": record["_id"],
            "title": record.get("title",""),
            "text": record.get("text",""),
            "score": round(record.get("score",0), 3)
        })

    return found


def keyword_search(query):
    results = merged_collection.find(
        {"$text": {"$search": query}},
        {
            "_id": 1,
            "title": 1,
            "text": 1,
            "score": {"$meta": "textScore"}
        }
    ).sort([
        ("score", {"$meta": "textScore"})
    ]).limit(TOP_K)

    found = []

    for record in results:
        found.append({
            "_id": record["_id"],
            "title": record.get("title",""),
            "text": record.get("text",""),
            "score": round(record.get("score",0), 3)
        })

    return found


def get_score(result):
    return result["score"]


def combined_search(query, method):
    all_results = []

    try:
        if method == "semantic":
            query_vector = model.encode(
                        query,
                        normalize_embeddings=True
                    ).tolist()
            
            all_results.extend(
                semantic_search(query_vector)
            )
        else:
            all_results.extend(
                keyword_search(query)
            )

    except errors.OperationFailure as error:
        print(f"An unexpected error occurred in {method}: {error}")

    all_results.sort(key=get_score, reverse=True)

    return all_results[:TOP_K]


def print_results(heading, results, expected_id):
    print(f"\n{heading}")
    print("-" * 80)

    found = False
    found_index = -1

    if len(results) == 0:
        print("  No results found")

    for i, result in enumerate(results, start=1):

        print(f"  {i}. Score: {result['score']} | Title: {result['title'][:100]}... ")
        print(f"     ID: {result['_id']}")
        print(f"     Content: {result['text'][:100]}...")

        if result["_id"] == str(expected_id):
            found= True
            found_index= i
        
        print(f"\n")

    print(f"Expected ID: {expected_id}")
    print(f"Test result: {'SUCCESS' if found else 'FAIL'}")

    if found_index >= 0:
        print(f"Expected document found at position: {found_index}")

    return found

def create_keyword_index():
    try:
        if "keyword_search_index" not in merged_collection.index_information():
            merged_collection.create_index([
                ("title", "text"),
                ("text", "text")
            ], name="keyword_search_index")

            print("Keyword search index created successfully.")
        else:
            print("Keyword search index already exists.")

    except errors.OperationFailure as error:
        print(f"An unexpected error occurred while trying to create the keyword search index: {error}")


def main():
    
    try:
        client.admin.command("ping")

        create_keyword_index()

        semantic_success = 0
        keyword_success = 0

        for test_name, test in TESTS_CASES.items():

            query = test["query"]
            expected_id = test["expected_id"]

            print("\n" + "=" * 80)
            print(f"TEST: {test_name}")
            print(f"Query: {query}")
            print(f"Expected ID: {expected_id}")
            print("=" * 80)

            # Semantic search
            semantic_results = combined_search(query, "semantic")

            if print_results("[Semantic search]", semantic_results, expected_id):
                semantic_success += 1

            # Keyword search
            keyword_results = combined_search(query, "keyword")

            if print_results("[Keyword search]", keyword_results, expected_id):
                keyword_success += 1

        # Evaluation summary
        total_tests = len(TESTS_CASES)

        print("\n")
        print("=" * 80)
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