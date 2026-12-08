"""
Merge: map the clean debates to the team's common schema, so they can be combined
with the other members' datasets in one `documents` collection:

    doc_id, source, title, text, date, member, url   (+ a few useful extras)
"""
COMMON_FIELDS = ["doc_id", "source", "title", "text", "date", "member", "url"]
EXTRA_FIELDS = ["house", "chunk_no", "parent_title"]


def to_common_schema(record):
    doc = {"_id": record["_id"], "doc_id": record["_id"], "source": record.get("source", "debates"),
           "title": record.get("title") or "", "text": record.get("text") or "",
           "date": record.get("date"), "member": record.get("member") or "", "url": record.get("url")}
    for field in EXTRA_FIELDS:
        if record.get(field) is not None:
            doc[field] = record[field]
    return doc


def merge_into_documents(db, sources=("clean_debates",)):
    """Add the listed clean collections to `documents` (upsert, so re-running is safe)."""
    total = 0
    for name in sources:
        for record in db[name].find():
            doc = to_common_schema(record)
            db.documents.replace_one({"_id": doc["_id"]}, doc, upsert=True)
            total += 1
    db.documents.create_index("doc_id", unique=True)
    db.documents.create_index("source")
    db.documents.create_index("date")
    return total
