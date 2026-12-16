import csv
import json
import os
import pprint
import time
from pathlib import Path

import matplotlib.pyplot as plt
from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
DEBATES_COLLECTION = "clean_debates"
DEBATES_INDEX = "debate_vector_index"
BATCH_SIZE = 500
TOP_K = 5
RESULTS_FOLDER = Path(__file__).resolve().parents[2] / "results" / "outputs"
JUDGING_FILE = RESULTS_FOLDER / "evaluation_judging.csv"
SCORES_FILE = RESULTS_FOLDER / "evaluation_scores.csv"
CHART_FILE = RESULTS_FOLDER / "evaluation_precision_chart.png"
ROOT_FOLDER = Path(__file__).resolve().parents[2]
QUALITY_FILE = ROOT_FOLDER / "results" / "outputs" / "debates_data_quality.csv"
CHUNKS_FILE = ROOT_FOLDER / "data" / "processed" / "debates_chunks.json"
FIGURES_FOLDER = ROOT_FOLDER / "results" / "figures"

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

QUERIES = [
    {"id": "Q01", "type": "exact", "question": "rent pressure zones"},
    {"id": "Q02", "type": "paraphrase", "question": "help for people who cannot afford their rent"},
    {"id": "Q03", "type": "exact", "question": "mental health services"},
    {"id": "Q04", "type": "paraphrase", "question": "support for people struggling with depression and anxiety"},
    {"id": "Q05", "type": "exact", "question": "hospital waiting lists"},
    {"id": "Q06", "type": "paraphrase", "question": "patients waiting too long to see a consultant"},
    {"id": "Q07", "type": "exact", "question": "cost of childcare"},
    {"id": "Q08", "type": "paraphrase", "question": "parents who cannot afford creche fees"},
    {"id": "Q09", "type": "exact", "question": "Defence Forces recruitment"},
    {"id": "Q10", "type": "paraphrase", "question": "the army and navy do not have enough staff"},
    {"id": "Q11", "type": "exact", "question": "climate action plan"},
    {"id": "Q12", "type": "paraphrase", "question": "cutting the country's carbon emissions"},
    {"id": "Q13", "type": "exact", "question": "energy prices"},
    {"id": "Q14", "type": "paraphrase", "question": "households struggling to pay electricity and gas bills"},
    {"id": "Q15", "type": "exact", "question": "international protection accommodation"},
    {"id": "Q16", "type": "paraphrase", "question": "where asylum seekers are housed"},
    {"id": "Q17", "type": "exact", "question": "special education places"},
    {"id": "Q18", "type": "paraphrase", "question": "children with autism who cannot get a school place"},
    {"id": "Q19", "type": "exact", "question": "disability services"},
    {"id": "Q20", "type": "paraphrase", "question": "support for wheelchair users and their carers"},
]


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
    collection = db[DEBATES_COLLECTION]

    names = []
    for index in collection.list_search_indexes():
        names.append(index["name"])

    if DEBATES_INDEX in names:
        print(f"The vector index {DEBATES_INDEX} already exists")
        return

    db.command({
        "createSearchIndexes": DEBATES_COLLECTION,
        "indexes": [{
            "name": DEBATES_INDEX,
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
    print(f"Created the vector index {DEBATES_INDEX}.")
    print("It can take a minute before searches find results.")


def semantic_search(collection, model, question):
    query_vector = model.encode(question, normalize_embeddings=True).tolist()

    results = collection.aggregate([
        {
            "$vectorSearch": {
                "index": DEBATES_INDEX,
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


def print_debate_results(heading, results):
    print(f"\n{heading}")
    if len(results) == 0:
        print("  No results found")
        return

    for result in results:
        print(f"  {round(result['score'], 3)} | {result['date']} | {result['title']}")
        print(f"     {result['text'][:150]}...")


def search_debates():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        db = client[DATABASE_NAME]
        collection = db[DEBATES_COLLECTION]

        model = SentenceTransformer(MODEL_NAME)
        embed_chunks(collection, model)
        create_vector_index(db)

        question = input("\nAsk a question about the debates: ").strip()
        if question == "":
            print("Please type a question.")
            return

        print_debate_results("Semantic search (by meaning)", semantic_search(collection, model, question))
        print_debate_results("Keyword search (by exact words)", keyword_search(collection, question))
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    except errors.OperationFailure as error:
        print(f"Error: MongoDB could not run the search: {error}")
    finally:
        client.close()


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


def print_combined_results(heading, results):
    print(f"\n{heading}")
    if len(results) == 0:
        print("  No results found")
        return

    for result in results:
        print(f"  {result['score']} | {result['source']} | {result['date']} | {result['title']}")
        print(f"     by {result['member']}")
        print(f"     {result['text'][:150]}...")


def search_all_sources():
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

        print_combined_results("Semantic search (by meaning)", semantic_results)
        print_combined_results("Keyword search (by exact words)", keyword_results)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


def run_searches(db, model):
    rows = []
    for query in QUERIES:
        for method in ["semantic", "keyword"]:
            start = time.time()
            results = combined_search(db, model, query["question"], method)
            seconds = round(time.time() - start, 3)
            print(f"{query['id']} {method}: {len(results)} results in {seconds} seconds")

            rank = 1
            for result in results:
                rows.append({
                    "query_id": query["id"],
                    "type": query["type"],
                    "method": method,
                    "rank": rank,
                    "seconds": seconds,
                    "title": result["title"],
                    "text": result["text"][:300],
                    "relevant": ""
                })
                rank += 1
    return rows


def save_judging_sheet(rows):
    os.makedirs(RESULTS_FOLDER, exist_ok=True)

    if os.path.exists(JUDGING_FILE):
        print("The judging sheet already exists, so it was not overwritten.")
        return

    with open(JUDGING_FILE, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    print(f"Saved {len(rows)} results to judge in {JUDGING_FILE}")


def create_judging_sheet():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        db = client[DATABASE_NAME]
        model = SentenceTransformer(MODEL_NAME)

        rows = run_searches(db, model)
        save_judging_sheet(rows)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is Docker running?")
    finally:
        client.close()


def load_judging_sheet():
    rows = []
    with open(JUDGING_FILE, "r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row in reader:
            row["rank"] = int(row["rank"])
            row["seconds"] = float(row["seconds"])
            row["relevant"] = int(row["relevant"])
            rows.append(row)
    return rows


def precision_at_5(marks):
    return sum(marks) / 5


def reciprocal_rank(marks):
 # Score how high up the first relevant result is: 1st = 1, 2nd = 1/2, 3rd = 1/3
    position = 1
    for mark in marks:
        if mark == 1:
            return 1 / position
        position += 1
    return 0


def get_marks(rows, query_id, method):
        # Collect the 1s and 0s for one question and one method, in rank order
    marks = []
    for row in rows:
        if row["query_id"] == query_id and row["method"] == method:
            marks.append(row["relevant"])
    return marks


def score_group(rows, method, query_type):
     # Find the questions in this group and each question's search time
    query_ids = []
    seconds = []
    for row in rows:
        if row["method"] == method and row["type"] == query_type:
            if row["query_id"] not in query_ids:
                query_ids.append(row["query_id"])
            if row["rank"] == 1:
                seconds.append(row["seconds"])
    # Score every question in the group
    precisions = []
    reciprocal_ranks = []
    for query_id in query_ids:
        marks = get_marks(rows, query_id, method)
        precisions.append(precision_at_5(marks))
        reciprocal_ranks.append(reciprocal_rank(marks))
    
    # Average the scores to get one result row for this group
    return {
        "method": method,
        "type": query_type,
        "precision_at_5": round(sum(precisions) / len(precisions), 2),
        "mrr": round(sum(reciprocal_ranks) / len(reciprocal_ranks), 2),
        "avg_seconds": round(sum(seconds) / len(seconds), 3)
    }


def score_all(rows):
 # Score all four groups: each method with each question type
    scores = []
    for method in ["semantic", "keyword"]:
        for query_type in ["exact", "paraphrase"]:
            scores.append(score_group(rows, method, query_type))
    return scores


def save_scores(scores):
     # Save the four result rows as a CSV table for the report
    with open(SCORES_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(scores[0].keys()))
        writer.writeheader()
        for score in scores:
            writer.writerow(score)
    print(f"Saved scores to {SCORES_FILE}")


def print_scores(scores):
      # Print the results as a lined-up table in the terminal
    print("method     type        P@5    MRR    seconds")
    for score in scores:
        print(f"{score['method']:<10} {score['type']:<11} "
              f"{score['precision_at_5']:<6} {score['mrr']:<6} "
              f"{score['avg_seconds']}")


def draw_chart(scores):
    # Bar chart of precision@5: semantic vs keyword, for exact and paraphrased questions
    types = ["exact", "paraphrase"]
    semantic = []
    keyword = []
    for query_type in types:
        for score in scores:
            if score["type"] == query_type and score["method"] == "semantic":
                semantic.append(score["precision_at_5"])
            if score["type"] == query_type and score["method"] == "keyword":
                keyword.append(score["precision_at_5"])

    # Put the two bars for each type side by side
    positions = [0, 1]
    left = [p - 0.2 for p in positions]
    right = [p + 0.2 for p in positions]

    plt.figure(figsize=(6, 4))
    plt.bar(left, semantic, width=0.4, label="Semantic")
    plt.bar(right, keyword, width=0.4, label="Keyword")
    plt.xticks(positions, ["Exact wording", "Paraphrased"])
    plt.ylim(0, 1)
    plt.ylabel("Precision@5")
    plt.title("Search relevance by question type")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CHART_FILE)
    plt.close()
    print(f"Saved chart to {CHART_FILE}")


def score_evaluation():
    rows = load_judging_sheet()
    scores = score_all(rows)
    print_scores(scores)
    save_scores(scores)
    draw_chart(scores)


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


def debates_summary():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DATABASE_NAME]["clean_debates"]
        print_summary(collection)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


def records_per_step():
    steps = []
    counts = []
    with open(QUALITY_FILE, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            steps.append(row["step"])
            counts.append(int(row["records_after"]))

    plt.figure(figsize=(9, 4))
    plt.barh(steps, counts, color="steelblue")
    plt.gca().invert_yaxis()
    plt.title("Records after each cleaning step")
    plt.xlabel("records")
    plt.tight_layout()
    plt.savefig(f"{FIGURES_FOLDER}/debates_records_per_step.png")
    plt.close()
    print("Saved debates_records_per_step.png")


def chunks_per_month(chunks):
    months = {}
    for chunk in chunks:
        month = chunk["date"][:7]
        if month not in months:
            months[month] = 0
        months[month] += 1

    labels = sorted(months)
    values = []
    for month in labels:
        values.append(months[month])

    plt.figure(figsize=(10, 4))
    plt.bar(labels, values, color="steelblue")
    plt.title("Clean debate chunks per month")
    plt.ylabel("chunks")
    plt.xticks(rotation=90)
    plt.tight_layout()
    plt.savefig(f"{FIGURES_FOLDER}/debates_chunks_per_month.png")
    plt.close()
    print("Saved debates_chunks_per_month.png")


def words_per_chunk(chunks):
    word_counts = []
    for chunk in chunks:
        word_counts.append(chunk["word_count"])

    plt.figure(figsize=(9, 4))
    plt.hist(word_counts, bins=40, color="steelblue")
    plt.title("Words per chunk (maximum 200)")
    plt.xlabel("words")
    plt.ylabel("chunks")
    plt.tight_layout()
    plt.savefig(f"{FIGURES_FOLDER}/debates_words_per_chunk.png")
    plt.close()
    print("Saved debates_words_per_chunk.png")


def debates_charts():
    if not os.path.exists(QUALITY_FILE) or not os.path.exists(CHUNKS_FILE):
        print("Error: run clean_debates.py and transform_debates.py first.")
        return

    os.makedirs(FIGURES_FOLDER, exist_ok=True)

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    records_per_step()
    chunks_per_month(chunks)
    words_per_chunk(chunks)


def main():
    print("1. Search the debates (semantic vs keyword)")
    print("2. Search all sources (combined search)")
    print("3. Create the judging sheet for the evaluation")
    print("4. Score the evaluation (precision@5, MRR, speed)")
    print("5. Debates summary")
    print("6. Debates charts")

    choice = input("Choose an option (1-6): ").strip()

    if choice == "1":
        search_debates()
    elif choice == "2":
        search_all_sources()
    elif choice == "3":
        create_judging_sheet()
    elif choice == "4":
        score_evaluation()
    elif choice == "5":
        debates_summary()
    elif choice == "6":
        debates_charts()
    else:
        print("Please choose a number from 1 to 6.")


if __name__ == "__main__":
    main()
