"""
AI search (my lead role): sentence embeddings + semantic search, and the keyword baseline.

* embed_collection(): turn every document's "title. text" into a 384-number vector with
  all-MiniLM-L6-v2 and store it in `embeddings` (skips documents already embedded).
* semantic_search(): embed the query, rank documents by cosine similarity (NumPy).
* keyword_search(): MongoDB $text search, ranked by text score (the baseline).

Usage (from the repository root):
    python -m src.analysis.semantic_search embed
    python -m src.analysis.semantic_search search "help for people who can't afford rent"
"""
import argparse

import numpy as np

from src.utils import config

MAX_QUERY_CHARS = 500
_model = None


def load_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(config.EMBEDDING_MODEL)
    return _model


def embed_texts(texts):
    return load_model().encode(texts, batch_size=64, convert_to_numpy=True, normalize_embeddings=True)


def validate_query(query, k):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must not be empty")
    if len(query) > MAX_QUERY_CHARS:
        raise ValueError(f"query is too long (maximum {MAX_QUERY_CHARS} characters)")
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive whole number")
    return query.strip()


def embed_collection(db, source="clean_debates", batch=640):
    done = set(db.embeddings.distinct("_id"))
    todo = [d for d in db[source].find({}, {"title": 1, "text": 1, "date": 1}) if d["_id"] not in done]
    for i in range(0, len(todo), batch):
        part = todo[i:i + batch]
        vectors = embed_texts([f"{d.get('title') or ''}. {d.get('text') or ''}" for d in part])
        db.embeddings.insert_many([{"_id": d["_id"], "source": source, "date": d.get("date"),
                                    "vector": v.astype(float).tolist()} for d, v in zip(part, vectors)])
        print(f"{min(i + batch, len(todo))}/{len(todo)} embedded")
    return db.embeddings.count_documents({})


def cosine_top_k(query_vector, matrix, k):
    """Positions and scores of the k rows most similar to the query, best first."""
    q = query_vector / (np.linalg.norm(query_vector) or 1.0)
    norms = np.linalg.norm(matrix, axis=1)
    norms[norms == 0] = 1.0
    scores = (matrix @ q) / norms
    k = min(k, len(scores))
    top = np.argpartition(-scores, k - 1)[:k]
    top = top[np.argsort(-scores[top])]
    return top, scores[top]


def semantic_search(db, query, k=5, source="clean_debates"):
    query = validate_query(query, k)
    items = list(db.embeddings.find({}, {"vector": 1}))
    if not items:
        raise RuntimeError("No embeddings yet: run 'python -m src.analysis.semantic_search embed'")
    matrix = np.array([e["vector"] for e in items], dtype=np.float32)
    rows, scores = cosine_top_k(embed_texts([query])[0], matrix, k)
    ids = [items[r]["_id"] for r in rows]
    found = {d["_id"]: d for d in db[source].find({"_id": {"$in": ids}})}
    return [dict(found.get(i, {"_id": i}), score=round(float(s), 4)) for i, s in zip(ids, scores)]


def keyword_search(db, query, k=5, source="clean_debates"):
    query = validate_query(query, k)
    cursor = (db[source].find({"$text": {"$search": query}}, {"score": {"$meta": "textScore"}})
              .sort([("score", {"$meta": "textScore"})]).limit(k))
    return list(cursor)


def main(argv=None):
    from src.storage.store_debates_mongo import get_db

    parser = argparse.ArgumentParser(description="Embeddings and search over the debates")
    parser.add_argument("action", choices=["embed", "search"])
    parser.add_argument("query", nargs="?")
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args(argv)
    db = get_db()
    if args.action == "embed":
        print("embeddings:", embed_collection(db))
        return
    for name, search in [("semantic", semantic_search), ("keyword", keyword_search)]:
        print(f"\n=== {name} ===")
        for r in search(db, args.query or "", args.k):
            print(f"{r.get('score', 0):.3f} | {r.get('date')} | {r.get('title')} | {(r.get('text') or '')[:120]}")


if __name__ == "__main__":
    main()
