import json
import os
from pathlib import Path
import time #This is to pause between requests for dates, requests for the API, and MongoClient for the database.
from datetime import datetime, timezone

import requests 
from pymongo import MongoClient, errors

API_URL = "https://api.oireachtas.ie/v1/debates"

START_DATE = "2024-12-18"
END_DATE = datetime.now().strftime("%Y-%m-%d")

PAGE_SIZE = 500

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"

RAW_FILE = Path(__file__).resolve().parents[2] / "data" / "raw" / "debates.json"

def fetch_page(skip):
    params = {
        "chamber_type": "house",
        "date_start": START_DATE,
        "date_end": END_DATE,
        "limit": PAGE_SIZE,
        "skip": skip
    }

    for attempt in range(2):
        try:
            response = requests.get(API_URL, params=params, timeout=30)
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
        data = fetch_page(skip)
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
        skip = skip + PAGE_SIZE
        time.sleep(0.5)

    return all_records

def save_raw_file(records):
    with open(RAW_FILE, "w", encoding= "utf-8") as file:
        json.dump(records, file, indent=4, ensure_ascii=False)
    print(f"Saved {len(records)} debate days to {RAW_FILE}")

def split_into_sections(records):
    sections = []
    fetched_at = datetime.now(timezone.utc).isoformat() 

    for record in records:
        xml = record.get("formats", {}).get("xml")
        xml_uri = None
        if xml is not None:
            xml_uri = xml.get("uri")  

        for item in record.get("debateSections", []):
            section = item.get("debateSection")
            if section is None or section.get("uri") is None:
                continue 

            sections.append({ 
                "_id": section.get("uri"),
                "date": record.get("date"),
                "house": record.get("house", {}).get("showAs"),
                "chamber": record.get("chamber", {}).get("showAs"),
                "day_uri": record.get("uri"),
                "xml_uri": xml_uri,
                "section": section,
                "source": "oireachtas_api",
                "fetched_at": fetched_at
            })

    return sections

def save_sections_to_mongo(sections):
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DATABASE_NAME]["raw_debates"]

        new_count = 0
        updated_count = 0
        for section in sections:
            fields = dict(section)
            del fields["_id"]

            result = collection.update_one({"_id": section["_id"]}, {"$set": fields}, upsert=True)
            if result.upserted_id is not None:
                new_count += 1
            else:
                updated_count += 1

        print(f"raw_debates: {new_count} new sections, {updated_count} updated")
        print(f"raw_debates now holds {collection.count_documents({})} sections")
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()

def main():
    records = fetch_all_debates()
    if len(records) == 0:
        print("No debate records were downloaded, so nothing was saved.")
        return

    os.makedirs(RAW_FILE.parent, exist_ok=True)
    save_raw_file(records)

    sections = split_into_sections(records)
    print(f"Split {len(records)} debate days into {len(sections)} debate sections")
    save_sections_to_mongo(sections)

if __name__ == "__main__":
    main()
