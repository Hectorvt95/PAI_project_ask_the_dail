from environment.current_dail import dates
from pathlib import Path
import random
import requests
import json


## - DEBATES INGESTION -##

## - BILLS INGESTION -##

## - QUESTIONS INGESTION - ##
all_questions = []
questions_file = Path(__file__).resolve().parents[2]/ "data" / "raw" / "questions.json"
rng = random.Random(42) #this is to address reproducibility
    #fetch api raw questions
def fetch_questions(start_date, end_date):
    BASE_URL = "https://api.oireachtas.ie/v1/questions"
    params = {
        "date_start": start_date,
        "date_end": end_date,
        "limit": 100,
        "skip": 0 }
    try:
        response = requests.get(BASE_URL,params=params,timeout=60)
        response.raise_for_status()
        data = response.json()
        records = data.get("results", [])
        if not records:
            print(f"No records found in range {start_date}-{end_date}")

        else:
            #here we select 100 random questions per range of months, it collects all the responses from the
            #selected range of days lets say 01-01 to 31-0
            records = rng.sample(records, k=min(100, len(records)))
            all_questions.extend(records)
            print(f"Records added: {len(records)} for {start_date}. Total of {len(all_questions)} records fetched.")

            # save collected records
            with open(questions_file, "w") as file:
                json.dump(all_questions, file, indent=4)

    #The request exceeds the specified timeout.
    except requests.exceptions.Timeout as e:
        print(f"Timeout: {e}")
        raise

    #Oireachtas returns an unsuccessful HTTP response (e.g., 401, 429, or 500).
    except requests.HTTPError as error:
        print(f"Oireachtas endpoint returned HTTP {error}.")
        raise

    #The server returns a response that cannot be decoded as valid JSON.
    except requests.exceptions.JSONDecodeError as e: #response isnt valid json
        print(f"The response is not a valid JSON: {e}")
        raise

    #A connection failure or another request-related error occurs
    except requests.exceptions.RequestException as e:
        print(f"Something went wrong -->: {e}")
        raise

def execute_ingestion_questions():
    for date in dates.dates:
        for start_date, end_date in date:
            try:
                fetch_questions(start_date, end_date)
            except requests.exceptions.ConnectionError as e:
                print(f"No connection with api.oireachtas.ie; stopping fetch: {e}")
                return
    print("Total questions collected:", len(all_questions))
























