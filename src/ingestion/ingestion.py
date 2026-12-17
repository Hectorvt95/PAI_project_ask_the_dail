from environment.current_dail import dates
from pathlib import Path
import random
import requests
import json
import time

from src.utils import config
from src.utils.helpers import get_with_retry, ApiError
import os
from datetime import datetime, timezone
import xml.etree.ElementTree as ET
from pymongo import MongoClient, errors



## - DEBATES INGESTION -##
DEBATES_API_URL = "https://api.oireachtas.ie/v1/debates"
DEBATES_START_DATE = "2024-12-18"
DEBATES_END_DATE = datetime.now().strftime("%Y-%m-%d")
DEBATES_PAGE_SIZE = 500
DEBATES_MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DEBATES_DATABASE = "ask_the_dail"
DEBATES_RAW_FILE = Path(__file__).resolve().parents[2] / "data" / "raw" / "debates.json"
DEBATES_NS = {"akn": "http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD13"}


def fetch_debates_page(skip):
    params = {
        "chamber_type": "house",
        "date_start": DEBATES_START_DATE,
        "date_end": DEBATES_END_DATE,
        "limit": DEBATES_PAGE_SIZE,
        "skip": skip
    }

    for attempt in range(2):
        try:
            response = requests.get(DEBATES_API_URL, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as error:
            print(f"Error: the request failed (attempt {attempt + 1}): {error}")
            time.sleep(5)

    return None


def fetch_all_debates():
    all_records = []
    skip = 0

    while True:
        data = fetch_debates_page(skip)
        if data is None:
            print("Stopping: a page could not be downloaded.")
            break

        results = data.get("results", [])
        if len(results) == 0:
            break

        for item in results:
            record = item.get("debateRecord")
            if record is not None:
                all_records.append(record)

        print(f"Downloaded {len(all_records)} debate days so far")
        skip = skip + DEBATES_PAGE_SIZE
        time.sleep(0.5)

    return all_records


def save_raw_debates_file(records):
    with open(DEBATES_RAW_FILE, "w", encoding= "utf-8") as file:
        json.dump(records, file, indent=4, ensure_ascii=False)
    print(f"Saved {len(records)} debate days to {DEBATES_RAW_FILE}")


def execute_ingestion_debates():
    records = fetch_all_debates()
    if len(records) == 0:
        print("No debate records were downloaded")
        return

    os.makedirs(DEBATES_RAW_FILE.parent, exist_ok=True)
    save_raw_debates_file(records)


def download_xml(url):
    for attempt in range(2):
        try:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            return response.content
        except requests.exceptions.RequestException as error:
            print(f"Error: could not download {url} (attempt {attempt + 1}): {error}")
            time.sleep(5)
    return None


def read_speaker_names(root):
    names = {}
    for person in root.findall(".//akn:TLCPerson", DEBATES_NS):
        names[person.get("eId")] = person.get("showAs")
    return names


def parse_day_xml(xml_content):
    root = ET.fromstring(xml_content)
    names = read_speaker_names(root)

    speeches_by_section = {}
    for section in root.findall(".//akn:debateSection", DEBATES_NS):
        section_id = section.get("eId")
        speeches = []

        for speech in section.findall("akn:speech", DEBATES_NS):
            speaker_id = speech.get("by", "").replace("#", "")
            speaker = names.get(speaker_id)
            if speaker is None:
                speaker = speech.findtext("akn:from", default="", namespaces=DEBATES_NS).strip()

            paragraphs = []
            for paragraph in speech.findall("akn:p", DEBATES_NS):
                paragraphs.append("".join(paragraph.itertext()))
            text = " ".join(paragraphs).strip()

            if text != "":
                speeches.append({"speaker": speaker, "text": text})

        if len(speeches) > 0:
            speeches_by_section[section_id] = speeches

    return speeches_by_section


def find_sections_without_text(collection):
    query = {
        "date": {"$gte": DEBATES_START_DATE},
        "section.text.0": {"$exists": False},
        "xml_speeches": {"$exists": False}
    }
    fields = {"_id": 1, "date": 1, "xml_uri": 1, "section.debateSectionId": 1}
    return list(collection.find(query, fields))


def group_by_day(sections):
    days = {}
    for section in sections:
        xml_uri = section.get("xml_uri")
        if xml_uri is None:
            continue
        if xml_uri not in days:
            days[xml_uri] = []
        days[xml_uri].append(section)
    return days


def fill_from_xml(collection):
    sections = find_sections_without_text(collection)
    print(f"{len(sections)} debate sections have no speech text in the API record")

    days = group_by_day(sections)
    print(f"Their text is in {len(days)} sitting-day XML files")

    filled = 0
    not_in_xml = 0
    failed_days = 0
    fetched_at = datetime.now(timezone.utc).isoformat()

    for xml_uri in days:
        content = download_xml(xml_uri)
        if content is None:
            failed_days += 1
            continue

        try:
            speeches_by_section = parse_day_xml(content)
        except ET.ParseError as error:
            print(f"Error: could not read the XML from {xml_uri}: {error}")
            failed_days += 1
            continue

        for section in days[xml_uri]:
            section_id = section.get("section", {}).get("debateSectionId")
            speeches = speeches_by_section.get(section_id, [])

            collection.update_one(
                {"_id": section["_id"]},
                {"$set": {"xml_speeches": speeches, "xml_fetched_at": fetched_at}}
            )
            if len(speeches) > 0:
                filled += 1
            else:
                not_in_xml += 1

        time.sleep(0.5)

    print(f"Filled {filled} sections from XML")
    print(f"{not_in_xml} sections had no speeches in the XML either")
    print(f"{failed_days} days could not be downloaded or read")


def execute_ingestion_debates_xml():
    client = MongoClient(DEBATES_MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DEBATES_DATABASE]["raw_debates"]
        fill_from_xml(collection)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {DEBATES_MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()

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
                try:
                    fetch_bills(start_date, end_date, session=session)
                except requests.exceptions.ConnectionError as e:
                    print(f"No connection with api.oireachtas.ie; stopping fetch: {e}")
                    return
                except ApiError as e:
                    print(f"No connection with api.oireachtas.ie; stopping fetch: {e}")
                    return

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
                try:
                    fetch_members(start_date, end_date, session=session)
                except requests.exceptions.ConnectionError as e:
                    print(f"No connection with api.oireachtas.ie; stopping fetch: {e}")
                    return
                except ApiError as e:
                    print(f"No connection with api.oireachtas.ie; stopping fetch: {e}")
                    return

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
                try:
                    fetch_votes(start_date, end_date, session=session)
                except requests.exceptions.ConnectionError as e:
                    print(f"No connection with api.oireachtas.ie; stopping fetch: {e}")
                    return
                except ApiError as e:
                    print(f"No connection with api.oireachtas.ie; stopping fetch: {e}")
                    return

    print(f"Total {len(all_votes)} votes collected")

     #save collected records
    with open(votes_file, "w") as file:
        json.dump(all_votes, file, indent=4)



















