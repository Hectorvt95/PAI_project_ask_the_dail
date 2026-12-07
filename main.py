from environment.current_dail import dates
from src.ingestion import fetch_questions
from preprocessing import framing_questions
from pymongo import MongoClient
import json

from storage.insert_questionsMongo import insert_questionsmongo

#Fetching all the questions from the API, this will save then into a JSON file and store them as a list of dictionaries in all_raw_questions

def json_questions():
    fetch_questions.execute_fetch_questions()

def load_questions():
    with open("data/raw/questions.json", "r", encoding="utf-8") as file:
        return json.load(file)

def connection_check_mongo():
    client = MongoClient(
        "mongodb://127.0.0.1:27018",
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
    #raw_data_questions = load_questions()
    #print("Total questions collected:", len(raw_data_questions))

    #Check if MongoDB is running in Docker.
    #connection_check_mongo()

    #Insert questions into MongoDB
    #insert_questionsmongo(raw_data_questions)

    #now we will select the information we need from each question element
    #first this following .py will create a dataframe, which will select specific cols from the entire
    #db object, re organize them and re name them
    df = framing_questions.create_df_questions()
    print(df.shape)
    print(df.columns.tolist())

if __name__ == "__main__":
    main()