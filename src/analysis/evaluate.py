import csv
import os
import time
from pathlib import Path

from pymongo import MongoClient, errors
from sentence_transformers import SentenceTransformer

from combined_search import combined_search, MONGO_URI, DATABASE_NAME, MODEL_NAME

RESULTS_FOLDER = Path(__file__).resolve().parents[2] / "results" / "outputs"
JUDGING_FILE = RESULTS_FOLDER / "evaluation_judging.csv"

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

def main():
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


if __name__ == "__main__":
    main()
    