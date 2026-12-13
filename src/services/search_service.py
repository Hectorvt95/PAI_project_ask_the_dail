from pathlib import Path
from ..utils.validations import validate_query
from sentence_transformers import SentenceTransformer
import chromadb


import sys
from pathlib import Path

sys.path.append(str(Path.cwd().parent))

from src.storage.searchMongo import get_votes_by_id, get_votes_by_section_id, get_debate_section, get_debates_by_id,  get_debates






PATH_DIR= Path(__file__).resolve().parent.parent

# # Load pretrained model and collection
# model = SentenceTransformer(
#     "sentence-transformers/all-MiniLM-L6-v2"
# )
# client = chromadb.PersistentClient(
#     path=str(f"{PATH_DIR}/chroma_db")
# )
# collection = client.get_collection(
#     name="oireachtas_debate"
# )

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
    return []

#     validate_query(query)

#     query_embedding = model.encode(
#         query,
#         normalize_embeddings=True
#     )

#     results = collection.query(
#         query_embeddings=[query_embedding.tolist()],
#         n_results=10,
#         include=["documents", "distances"]
#     )

#     search_results = []

#     for i in range(len(results["ids"][0])):

#         document = results["documents"][0][i]
#         distance = results["distances"][0][i]
#         similarity = 1 - distance

#         search_results.append({
#             "document": document,
#             "distance": round(distance, 4),
#             "similarity": round(similarity, 4)
#         })
#     # print(search_results)
#     return search_results

def enrich_results(query):
    # results = search(query)
    results = [{
                "debate_id": "https://data.oireachtas.ie/akn/ie/debateRecord/dail/2025-02-19/debate/main",
                "section_id": "dbsect_14",
                "document": "text text text text text text text text text text text text text text text text text text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text text",
                "similarity": 0.89,
                },
                {
                "debate_id": "https://data.oireachtas.ie/akn/ie/debateRecord/dail/2024-12-18/debate/main",
                "document": "text text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text texttext text text text text text text text text text text text text text text text",
                "section_id": "dbsect_14",
                "similarity": 0.40,
                },
            ]


    if results:
        includeMembers = True
        includeQuestions = True
        includeVotes = True

        for res in results:
            res["section"] = get_debate_section(res["debate_id"], res["section_id"], includeQuestions, includeMembers, includeVotes)

    return results

