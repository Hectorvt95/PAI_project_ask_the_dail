from pathlib import Path
import json
import pandas as pd

cleaned_questions=[]
questions_file = Path(__file__).resolve().parents[2]/ "data" / "processed" / "questions_cleaned.json"

def fetch_cleaned_questions(df):
    for i,record in df.iterrows():

            _id = df.at[i,"_id"]
            date = df.at[i,"date"]
            questionNumber = df.at[i,"questionNumber"]
            dail_number = df.at[i,"dail_number"]
            debateId = df.at[i,"debate_id"]
            topic = df.at[i,"topic"]
            departmentMinister = df.at[i,"department_minister"]
            deputy = df.at[i,"deputy"]
            deputyCode = df.at[i,"deputy_code"]
            house = df.at[i,"house"]
            questionText = df.at[i,"question_text"]
            answerText = df.at[i,"answer_text"]
            answerBy = df.at[i,"answer_by"]

            question = {
                "_id": int(_id),
                "date": int(date),
                "questionNumber": questionNumber,
                "dail_number": dail_number,
                "debateId": debateId,
                "topic": topic,
                "departmentMinister": departmentMinister,
                "deputy": deputy,
                "deputyCode": deputyCode,
                "house": house,
                "questionText": questionText,
                "answerText": answerText,
                "answerBy": answerBy
            }

            cleaned_questions.append(question)

    with open(questions_file, "w") as file:
        json.dump(cleaned_questions, file, indent=4, default=str)

    print("Total questions in questions_cleaned.json : ", len(cleaned_questions))