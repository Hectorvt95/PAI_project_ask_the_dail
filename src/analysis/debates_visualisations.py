import csv
import json
import os
from pathlib import Path

import matplotlib.pyplot as plt

QUALITY_FILE = Path(__file__).resolve().parents[2] / "results" / "outputs" / "debates_data_quality.csv"
CHUNKS_FILE = Path(__file__).resolve().parents[2] / "data" / "processed" / "debates_chunks.json"
FIGURES_FOLDER = Path(__file__).resolve().parents[2] / "results" / "figures"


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


def main():
    if not os.path.exists(QUALITY_FILE) or not os.path.exists(CHUNKS_FILE):
        print("Error: run clean_debates.py and transform_debates.py first.")
        return

    os.makedirs(FIGURES_FOLDER, exist_ok=True)

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    records_per_step()
    chunks_per_month(chunks)
    words_per_chunk(chunks)


if __name__ == "__main__":
    main()
