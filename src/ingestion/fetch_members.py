#Members
from environment.current_dail import dates
from pathlib import Path
import requests
import json

members_file = Path(__file__).resolve().parents[2]/ "data" / "raw" / "members.json"
all_members = []

def fetch_members(start_date, end_date):
    BASE_URL = "https://api.oireachtas.ie/v1/members"

    params = {
        "date_start": start_date,
        "date_end": end_date,
        "limit": 500,
        "skip": 0
    }

    while True:

        try:
            response = requests.get(BASE_URL,params=params,timeout=60)
            response.raise_for_status()
            data = response.json()

            records = data.get("results", [])

            if not records:
                print(f"No records found in range {start_date}-{end_date}")
                break

            print(f"Total {len(records)} records fetched.")
            all_members.extend(records)
            
            # Move to the next page
            params["skip"] += len(records)

            # Stop when the last page is reached
            if len(records) < params["limit"]:
                break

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

def execute_fetch_members():
    #Clean file
    with open(members_file, "w") as file:
        json.dump([], file, indent=4)

    #Fetch by date
    for date in dates.dates:
        for start_date, end_date in date:
            fetch_members(start_date, end_date)

     #save collected records
    with open(members_file, "w") as file:
        json.dump(all_members, file, indent=4)




