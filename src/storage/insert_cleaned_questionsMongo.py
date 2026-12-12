#put correct cleaned data into the DB
from pymongo import MongoClient
import numpy as np

client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
cleaned_questions = db["questions"]

def insert_cleaned_questions(df):

    for i,record in df.iterrows():

        _id = df.at[i,"_id"]
        date = df.at[i,"date"]
        uri = df.at[i,"uri"]
        debateSectionUri = df.at[i,"debateSectionUri"]
        questionNumber = df.at[i,"questionNumber"]
        dail_number = df.at[i,"dail_number"]
        debateId = df.at[i,"debateId"]
        topic = df.at[i,"topic"]
        departmentMinister = df.at[i,"departmentMinister"]
        deputy = df.at[i,"deputy"]
        deputyCode = df.at[i,"deputyCode"]
        house = df.at[i,"house"]
        questionText = df.at[i,"questionText"]
        answerText = df.at[i,"answerText"]
        answerBy = df.at[i,"answerBy"]


        question = {
            "_id": _id,
            "date": date,
            "uri": uri,
            "debateSectionUri": debateSectionUri,
            "debateId": debateId,
            "questionNumber": questionNumber,
            "dail_number": dail_number,
            "topic": topic,
            "departmentMinister": departmentMinister,
            "deputy": deputy,
            "deputyCode": deputyCode,
            "house": house,
            "questionText": questionText,
            "answerText": answerText,
            "answerBy": answerBy
        }

        #This correct a small error handling numbers, when we transform numbers, they return np.int64 instead
        #of the real value, so we need to return it to a normal numeric value
        question = {
            key: value.item() if isinstance(value, np.generic) else value
            for key, value in question.items()
        }

        result = cleaned_questions.update_one(
            {"_id": question["_id"]},
            {"$set": question}
            , upsert=True)

        if result.upserted_id:
            print(f"New cleaned question inserted, id: {_id} - {result.acknowledged}" )
        elif result.modified_count:
            print(f"Existing cleaned question updated, id: {_id}")
        else:
            print(f"Cleaned question id-{_id} already exists without changes")

