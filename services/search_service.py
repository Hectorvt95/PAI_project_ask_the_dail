from pathlib import Path
import utils.validations as validations
from sentence_transformers import SentenceTransformer
import chromadb

PATH_DIR= Path(__file__).resolve().parent.parent

# Load pretrained model and collection
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)
client = chromadb.PersistentClient(
    path=str(f"{PATH_DIR}/chroma_db")
)
collection = client.get_collection(
    name="oireachtas_debate"
)

# print(f"Collection: {collection.name}")
# print(f"Stored documents: {collection.count()}")
# print(f"Database path: {PATH_DIR / 'chroma_db'}")
# document = collection.get(
#     limit=1,
#     include=["documents", "metadatas", "embeddings"]
# )

# print("Embedding dimensions:", len(document["embeddings"][0]))
# print("Doc:", document)


def search(query):

    validations.validate_query(query)

    query_embedding = model.encode(
        query,
        normalize_embeddings=True
    )

    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=10,
        include=["documents", "distances"]
    )

    search_results = []

    for i in range(len(results["ids"][0])):

        document = results["documents"][0][i]
        distance = results["distances"][0][i]
        similarity = 1 - distance

        search_results.append({
            "document": document,
            "distance": round(distance, 4),
            "similarity": round(similarity, 4)
        })
    # print(search_results)
    return search_results