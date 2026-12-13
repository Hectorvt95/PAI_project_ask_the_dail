from environment.current_dail import dates
from pathlib import Path
import random
import requests
import json
import time

from src.utils import config
from src.utils.helpers import get_with_retry
from src.ingestion import fetch_api_debates, fetch_xml_debates

## - DEBATES INGESTION -##
def execute_ingestion_debates():
    records = fetch_api_debates.fetch_all_debates()
    if len(records) == 0:
        print("No debate records were downloaded")
        return
    fetch_api_debates.save_raw_file(records)

def execute_ingestion_debates_xml():
    fetch_xml_debates.main()


## - BILLS INGESTION -##
bills_json_file = Path(__file__).resolve().parents[2]/ "data" / "raw" / "bills.json"
bills_all_records = []

def fetch_bills(start_date, end_date, session=None):
    if session is None:
        with requests.Session() as new_session:
            _fetch_bills(new_session, start_date, end_date)
        return

    _fetch_bills(start_date, end_date, session)


def _fetch_bills(start_date, end_date, session):
    BASE_URL = f"{config.API_BASE}/legislation"
    session.headers.update({"user": "AskTheDail"})

    params = {
        "date_start": start_date,
        "date_end": end_date,
        "limit": 500,
        "skip": 0
    }

    page = 1

    while True:
        response = get_with_retry(session, BASE_URL, params=params)
        time.sleep(config.PAUSE_BETWEEN_REQUESTS)
        print(f"Status code: {response.status_code}")
        data = response.json()

        records = data.get("results", [])

        if not records:
            print(f"No records found in range {start_date} to {end_date}")
            break

        print(f"Total {len(records)} records fetched in range {start_date} to {end_date} (Page: {page}).")
        bills_all_records.extend(records)

        # Move to the next page
        params["skip"] += len(records)

        # Stop when the last page is reached
        if len(records) < params["limit"]:
            break

        page = page + 1

def execute_ingestion_bills():
    bills_all_records.clear()

    #Clean file
    with open(bills_json_file, "w") as file:
        json.dump([], file, indent=4)

    #Fetch by date
    with requests.Session() as session:
        for date in dates.dates:
            for start_date, end_date in date:
                fetch_bills(start_date, end_date, session=session)

    print(f"Total {len(bills_all_records)} bills collected")

    #save collected records
    with open(bills_json_file, "w") as file:
        json.dump(bills_all_records, file, indent=4)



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


# members (extra)
members_file = Path(__file__).resolve().parents[2]/ "data" / "raw" / "members.json"
all_members = []

def fetch_members(start_date, end_date, session=None):
    if session is None:
        with requests.Session() as new_session:
            _fetch_members(new_session, start_date, end_date)
        return

    _fetch_members(start_date, end_date, session)

def _fetch_members(start_date, end_date, session):
    BASE_URL = f"{config.API_BASE}/members"
    session.headers.update({"user": "AskTheDail"})

    params = {
            "date_start": start_date,
            "date_end": end_date,
            "limit": 500,
            "skip": 0
    }

    page = 1

    while True:
        response = get_with_retry(session, BASE_URL, params=params)
        time.sleep(config.PAUSE_BETWEEN_REQUESTS)
        print(f"Status code: {response.status_code}")
        data = response.json()
        
        records = data.get("results", [])

        if not records:
            print(f"No records found in range {start_date} to {end_date} (Page: {page})")
            break

        print(f"Total {len(records)} records fetched.")
        all_members.extend(records)
        
        # Move to the next page
        params["skip"] += len(records)

        # Stop when the last page is reached
        if len(records) < params["limit"]:
            break

        page = page + 1

       

def execute_ingestion_members():
    all_members.clear()

    #Clean file
    with open(members_file, "w") as file:
        json.dump([], file, indent=4)

    #Fetch by date
    with requests.Session() as session:
        for date in dates.dates:
            for start_date, end_date in date:
                fetch_members(start_date, end_date, session=session)

    print(f"Total {len(all_members)} members collected")

     #save collected records
    with open(members_file, "w") as file:
        json.dump(all_members, file, indent=4)



#votes (extra)
votes_file = Path(__file__).resolve().parents[2]/ "data" / "raw" / "votes.json"
all_votes = []


def fetch_votes(start_date, end_date, session=None):
    if session is None:
        with requests.Session() as new_session:
            _fetch_votes(new_session, start_date, end_date)
        return

    _fetch_votes(start_date, end_date, session)


def _fetch_votes(start_date, end_date, session):
    BASE_URL = f"{config.API_BASE}/votes"
    session.headers.update({"user": "AskTheDail"})

    params = {
        "date_start": start_date,
        "date_end": end_date,
        "limit": 100,
        "skip": 0
    }

    page = 1

    while True:
        response = get_with_retry(session, BASE_URL, params=params)
        time.sleep(config.PAUSE_BETWEEN_REQUESTS)
        print(f"Status code: {response.status_code}")
        data = response.json()

        records = data.get("results", [])

        if not records:
            print(f"No records found in range {start_date} to {end_date} ")
            break

        print(f"Total {len(records)} records fetched in range {start_date} to {end_date} (Page: {page}).")
        all_votes.extend(records)

        # Move to the next page
        params["skip"] += len(records)

        # Stop when the last page is reached
        if len(records) < params["limit"]:
            break
        
        page = page + 1

def execute_ingestion_votes():
    all_votes.clear()

    #Clean file
    with open(votes_file, "w") as file:
        json.dump([], file, indent=4)

    #Fetch by date
    with requests.Session() as session:
        for date in dates.dates:
            for start_date, end_date in date:
                fetch_votes(start_date, end_date, session=session)

    print(f"Total {len(all_votes)} votes collected")

     #save collected records
    with open(votes_file, "w") as file:
        json.dump(all_votes, file, indent=4)



















