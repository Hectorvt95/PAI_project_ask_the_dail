import csv
import matplotlib.pyplot as plt
from pathlib import Path

RESULTS_FOLDER = Path(__file__).resolve().parents[2] / "results" / "outputs"
JUDGING_FILE = RESULTS_FOLDER / "evaluation_judging.csv"
SCORES_FILE = RESULTS_FOLDER / "evaluation_scores.csv"
CHART_FILE = RESULTS_FOLDER / "evaluation_precision_chart.png"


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


def main():
    rows = load_judging_sheet()
    scores = score_all(rows)
    print_scores(scores)
    save_scores(scores)
    draw_chart(scores)


if __name__ == "__main__":
    main()