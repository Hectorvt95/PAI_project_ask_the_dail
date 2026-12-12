from environment.current_dail import dates
from src.ingestion import fetch_votes
from src.preprocessing import framing_votes
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError
import json
from pathlib import Path
from src.storage.votesMongo import insert_raw_votes, truncate_raw_votes, insert_votes, truncate_votes
#=========================================================
#Fetching all the votes from the API to JSON file
#=========================================================

path_file = Path(__file__).resolve().parents[0]/ "data" / "raw" / "votes.json"

def fetch_records():
    fetch_votes.execute_fetch_votes()

def load_records_from_json():
    with open(path_file, "r", encoding="utf-8") as file:
        return json.load(file)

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
        print("--------fetching votes from API --------")
        # fetch_records()

        print("--------loading votes from json --------")
        raw_data_records = load_records_from_json()
        print("Total records collected:", len(raw_data_records))

        print("------saving records from json to Mongo--------")
        # # Check if MongoDB is running in Docker.
        connection_check_mongo()

        print("------deleting previous records in Mongo--------")
        # # truncate previous records into MongoDB
        # truncate_raw_votes()
        truncate_votes()

        # Insert all records into MongoDB
        # insert_raw_votes(raw_data_records)
        insert_votes()

        print("------df from clean data --------")
        df = framing_votes.create_df_votes()
        print(df.shape)
        print(df.columns.tolist())
        print(df.head(2))
    except Exception as err:
        print(err)

main()