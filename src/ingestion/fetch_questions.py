#Questions

import requests
import json

all_questions = []

def fetch_questions(start_date, end_date):
    BASE_URL = "https://api.oireachtas.ie/v1/questions"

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

            all_questions.extend(records)

            print(f"Total {len(all_questions)} records.")

            # Move to the next page
            params["skip"] += len(records)

            # Stop when the last page is reached
            if len(records) < params["limit"]:
                with open("data/raw_data/questions.json", "w") as file:
                    json.dump(all_questions, file, indent=4)
                print("Total questions collected:", len(all_questions))
                break

        # 2. The request exceeds the specified timeout.
        except requests.exceptions.Timeout as e:
            print(f"Timeout: {e}")

        # 3. Oireachtas returns an unsuccessful HTTP response (e.g., 401, 429, or 500).
        except requests.HTTPError as error:
            print(f"Oireachtas endpoint returned HTTP {error}.")

        # 4. A connection failure or another request-related error occurs
        except requests.exceptions.RequestException as e:
            print(f"Something went wrong -->: {e}")

        # 5. The server returns a response that cannot be decoded as valid JSON.
        except requests.exceptions.JSONDecodeError as e: #response isnt valid json
            print(f"The response is not a valid JSON: {e}")

        return None

    return all_questions
