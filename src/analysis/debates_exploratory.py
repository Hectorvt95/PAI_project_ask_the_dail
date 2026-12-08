"""
Exploratory summary of the clean debates (from MongoDB).

Usage (from the repository root):
    python -m src.analysis.debates_exploratory
"""
import pandas as pd


def summary(chunks):
    """Key figures about the clean debate chunks (a DataFrame)."""
    return {
        "chunks": len(chunks),
        "sections": chunks["section_uri"].nunique(),
        "sitting_days": chunks["date"].nunique(),
        "first_date": chunks["date"].min(),
        "last_date": chunks["date"].max(),
        "chunks_per_house": chunks["house"].value_counts().to_dict(),
        "mean_words_per_chunk": round(chunks["words"].mean(), 1) if "words" in chunks else None,
    }


def main():
    from src.storage.store_debates_mongo import get_db
    chunks = pd.DataFrame(list(get_db().clean_debates.find({}, {"text": 0})))
    for key, value in summary(chunks).items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
