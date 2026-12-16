from src.services import ai_component

collection = ai_component.COLLECTION

for doc_type in ["Debate", "Q/A", "Bill"]:
    total = collection.count_documents({"type": doc_type})
    embedded = collection.count_documents({"type": doc_type, "embedding": {"$exists": True}})
    print(doc_type, "- records:", total, "embedded:", embedded)

    doc = collection.find_one({"type": doc_type, "embedding": {"$exists": True}})
    if doc is None:
        print("   no embedded record found")
    else:
        first = doc["embedding"][0]
        print("   first item is a", type(first).__name__, "- length:", len(doc["embedding"]))
