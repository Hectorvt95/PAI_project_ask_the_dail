from environment.current_dail import dates
from src.ingestion import fetch_members
from src.preprocessing import framing_members
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError
import json
from pathlib import Path
from src.storage.membersMongo import insert_raw_members, truncate_raw_members, insert_members, truncate_members
#=========================================================
#Fetching all the members from the API, this will save then into a JSON file and store them as a list of dictionaries in all_raw_memebers
#=========================================================

members_file = Path(__file__).resolve().parents[0]/ "data" / "raw" / "members.json"

def json_members():
    fetch_members.execute_fetch_members()

def load_members():
    with open(members_file, "r", encoding="utf-8") as file:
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



def connection_check_mongo():
    client = MongoClient(
        "mongodb://127.0.0.1:27018/?directConnection=true",
        serverSelectionTimeoutMS=5000
    )

    try:
        # Ping the server to confirm the connection.
        print("MongoDB ping:", client.admin.command("ping"))

    except ServerSelectionTimeoutError as e:
        raise ConnectionError("MongoDB is not available.") from e

    finally:
        client.close()

def main():
    try:
        #Fetch from API and save the response as a JSON
        print("--------fetching members from API --------")
        json_members()

        print("--------loading members from json --------")
        #Load questions.json
        raw_data_members = load_members()
        print("Total members collected:", len(raw_data_members))

        print("------saving members from json to Mongo--------")
        #Check if MongoDB is running in Docker.
        connection_check_mongo()

        print("------deleting previous members in Mongo--------")
        #truncate previous members into MongoDB
        truncate_raw_members()
        truncate_members()

        #Insert all memebers into MongoDB
        insert_raw_members(raw_data_members)
        insert_members()

        print("------df from clean data --------")
        df = framing_members.create_df_members()
        print(df.shape)
        print(df.columns.tolist())
        print(df.head(2))
    except Exception as err:
        print(err)

main()