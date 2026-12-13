from sentence_transformers import SentenceTransformer
from pymongo import MongoClient

from analysis import debates_exploratory

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def main():
    query = input("Ask a question: ")
    query_vector = model.encode(
        query,
        normalize_embeddings=True,
    ).tolist()

    client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true")
    try:
        #this just selects where the target is
        questions = client["ask_the_dail"]["questions"]
        #debates = client["asl_the_dail"]["debates"]
        #votes = client["ask_the_dail]["votes"]

        #this is mainly why the MongoDB deployed was changed to one that supports $vectorSearch as the one
        # we been working for 8.3 didnt support this configuration and would require to load the whole records
        # for each query

        #this is how we query mongo by sending these two documents
        #first we need MongoDB aggregation stages, here we write them in python and through pymongo this is going to be sent to MongoDB

        #https://www.mongodb.com/docs/vector-search/indexes/vector-search-type/?deployment-type=atlas&embedding=auto&interface=driver&language=python
        #result_debate = debates.aggregate([
            # {
            #     "$vectorSearch": {
            #         "index": debate_vector_index",
            #         "path": "embedding",
            #         "queryVector": query_vector,
            #         "numCandidates": 100,
            #         "limit": 10,
            #     }
            # },
            # {
            #     "$project": {
                    #here whatever we want to get from each document
            #         "debateText": 1,
            #         "answerText": 1,
            #         "score": {"$meta": "vectorSearchScore"},
            #     }
            # }
        # ])

        #result_votes = votes.aggregate([
        #
        # ])



        results = questions.aggregate([
            #This first part does the filter, which looks after the search index called question_vector_index
            # then the path is where the field that we are looking for is which is embedding, where we have allocated the vectorised version of the question and answer
            # The number of candidates is the initial batch of for the search of embeddings that are similar to que embeded question
            # and at the end with limit it returns the most similar candidates from numCandidates

            #then the project part returns the fields that we want which is the question, answer and its mongodb similarity score for each match.
            #this score is calculated by the search itself and we defined it in the vectorise_question as similarity: cosine
            {
                "$vectorSearch": {
                    "index": "question_vector_index",
                    "path": "embedding",
                    "queryVector": query_vector,
                    "numCandidates": 100,
                    "limit": 10,
                }
            },
            {
                "$project": {    #here we could also take dates, who responded, etc
                    "questionText": 1,
                    "answerText": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            }
        ])

        #results its a PyMongo CommandCursor object, however we can iterate them as well
        if not results:
            print("No matches found")
        for result in results:
            print(result["score"], result.get("questionText", ""))
            print(result.get("answerText", ""), "\n")

    finally:
        client.close()


if __name__ == "__main__":
    main()

