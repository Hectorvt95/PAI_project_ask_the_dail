from pymongo import MongoClient
from sentence_transformers import SentenceTransformer
import pandas as pd

#this will create the vectors and will return the model to the main
def vectorise():
    #model to use from hugging face
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    #this to get the cleaned questions from the db
    client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true", serverSelectionTimeoutMS=5000)
    db = client["ask_the_dail"]
    questions = db["questions"]

    #this will include questions and answers fieds from the mongo db
    questions_records = list(questions.find({}, {"questionText":1,"answerText":1}))

    #we have to extract the text for each question retrieved
    text = []

    #This will ensure that if a question has a None, it doesnt brake/cause noise, but
    #will manage by inserting a ""
    for question in questions_records:
        question_text = question.get("questionText")
        answer_text = question.get("answerText")

        if pd.isna(question_text):
            question_text = ""
        if pd.isna(answer_text):
            answer_text = ""

        text.append("Question: " + question_text + "\n" +
                      "Answer: " + answer_text)

    #vectors will be a list of encoded tuples of questions and answers
    vectors = model.encode(
        text,
        normalize_embeddings=True,
        batch_size=64).tolist()

    #zip will take each question and vector as pairs
    for question, vector in zip(questions_records, vectors):

        result = questions.update_one(
            {"_id": question["_id"]},
            {"$set": {"embedding": vector}},
            upsert=True)

        if result.upserted_id:
            print(f"Question/Answer with id {question["_id"]} saved as vector")
        elif result.modified_count:
            print(f"Question/Answer with id {question["_id"]} updated with embedding vectors")
        else:
            print(f"Question id-{question["_id"]} already exists without changes")

    client.close()


#https://www.mongodb.com/docs/vector-search/indexes/vector-search-type/?deployment-type=atlas&embedding=auto&interface=driver&language=python
def create_vector_index():
    client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true", serverSelectionTimeoutMS=5000)
    db = client["ask_the_dail"]
    questions = db["questions"]

    existing_indexes = {
        index["name"] for index in questions.list_search_indexes()
    }

    if "question_vector_indexes" in existing_indexes:
        print(f"Index question_vector_indexes already exists")
    else:
        result = db.command({
            "createSearchIndexes": "questions",
            "indexes": [{
                "name": "question_vector_index",
                "type": "vectorSearch",
                "definition": {
                    "fields": [{                     #this is the filter for the index
                        "type": "vector",
                        "path": "embedding",
                        "numDimensions": 384,
                        "similarity": "cosine",
                    }]
                },
            }],
        })
        print("Index creation succesful:", result)

    client.close()


if __name__ == "__main__":
    vectorise()
    create_vector_index()




















