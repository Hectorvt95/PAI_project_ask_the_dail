from src.ingestion import fetch_api_raw_questions
from src.preprocessing import framing_questions, fetch_xml_answers
from src.storage import insert_raw_questionsMongo, insert_cleaned_questionsMongo
from src.ingestion import clean_answers_to_json
from pymongo import MongoClient
import pandas as pd
import json

#Fetching all the questions from the API, this will save then into a JSON file and store them as a list of dictionaries in all_raw_questions

def json_questions():
    fetch_api_raw_questions.execute_fetch_questions()

def load_raw_questions():
    with open("data/raw/questions.json", "r", encoding="utf-8") as file:
        return json.load(file)

def load_clean_questions():
    with open("data/processed/questions_cleaned.json", "r", encoding="utf-8") as file:
        return json.load(file)

def connection_check_mongo():
    client = MongoClient(
        "mongodb://127.0.0.1:27018/?directConnection=true",
        serverSelectionTimeoutMS=5000)
    try:
        # Ping the server to confirm the connection.
        print("MongoDB ping:", client.admin.command("ping"))

    finally:
        client.close()

def main():
    #Fetch from API and save the response as a JSON
    #json_questions()

    #Load questions.json
    #raw_data_questions = load_raw_questions()
    #print("Total questions collected:", len(raw_data_questions))

    #Check if MongoDB is running in Docker.
    #connection_check_mongo()

    #Insert questions into MongoDB
    #insert_raw_questionsMongo.insert_questionsmongo(raw_data_questions)

    #now we will select the information we need from each question element
    #first this following .py will create a dataframe out of the db, which will select specific cols from the entire
    #db object, re organize them and re name them.*#Here we frame the information we want to work with for each record
    preprocessed_df = framing_questions.create_df_questions()
    print(preprocessed_df.shape)
    print(preprocessed_df.columns.tolist())

    #now we will extract each answer from their corresponding cleaned question, this extraction will be from an xml
    #this to enrich our db by extracting the corresponding answer
    print("Extracting answers for each question")
    df_raw_answer = fetch_xml_answers.extract_answer(preprocessed_df)

    #for the answers we need to perform some cleaning such as:
    # remove the first numbers from the answer as the answer is linked to a question for example it might start as "1. the ..." or "67. It was .."
    # remove the line brakes \n \t out of both text, answers and questions
    # remove the training document id that its contained in the question text.
    print("Formating and cleaning answer records")
    df_answer_cleaned_cols = fetch_xml_answers.clean_answers(df_raw_answer)

    #proceeding with general cleaning procedure for cols such as:
    # fill empty strings with None type so its read as Null
    # date col type to int
    # int to int
    print("General cleaning for cleaned question/answer records before BD injection")
    df_cleaned = fetch_xml_answers.general_cleaning(df_answer_cleaned_cols)

    #save the clean question-answer dataframe into a cleaned json
    clean_answers_to_json.fetch_cleaned_questions(df_cleaned)
    print("The cleaned questions were saved as a JSON at data/processed/questions_cleaned.json")

    #load the cleaned question-anaswers from the json
    cleaned_questions = load_clean_questions()
    df_cleaned = pd.DataFrame(cleaned_questions)

    #load the cleaned questions into the DB
    insert_cleaned_questionsMongo.insert_cleaned_questions(df_cleaned)

    print("The cleaned questions were inserted into MongoDB")

    #the next step is the vectorisation of the questions and answers, next is vectorise_questions.py


if __name__ == "__main__":
    main()