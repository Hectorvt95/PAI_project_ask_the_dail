#Votes
from environment.current_dail import dates
from pathlib import Path
import requests
import json
import time

from src.utils import config
from src.utils.helpers import get_with_retry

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

    while True:
        response = get_with_retry(session, BASE_URL, params=params)
        time.sleep(config.PAUSE_BETWEEN_REQUESTS)
        print(f"Status code: {response.status_code}")
        data = response.json()

        records = data.get("results", [])

        if not records:
            print(f"No records found in range {start_date} to {end_date}")
            break

        print(f"Total {len(records)} records fetched.")
        all_votes.extend(records)

        # Move to the next page
        params["skip"] += len(records)

        # Stop when the last page is reached
        if len(records) < params["limit"]:
            break

def execute_fetch_votes():
    #Clean file
    with open(votes_file, "w") as file:
        json.dump([], file, indent=4)

    #Fetch by date
    with requests.Session() as session:
        for date in dates.dates:
            for start_date, end_date in date:
                fetch_votes(start_date, end_date, session=session)

     #save collected records
    with open(votes_file, "w") as file:
        json.dump(all_votes, file, indent=4)




