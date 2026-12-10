import time
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

import requests
from pymongo import MongoClient, errors

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"
START_DATE = "2024-12-18"

NS = {"akn": "http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD13"}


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
    for person in root.findall(".//akn:TLCPerson", NS):
        names[person.get("eId")] = person.get("showAs")
    return names


def parse_day_xml(xml_content):
    root = ET.fromstring(xml_content)
    names = read_speaker_names(root)

    speeches_by_section = {}
    for section in root.findall(".//akn:debateSection", NS):
        section_id = section.get("eId")
        speeches = []

        for speech in section.findall("akn:speech", NS):
            speaker_id = speech.get("by", "").replace("#", "")
            speaker = names.get(speaker_id)
            if speaker is None:
                speaker = speech.findtext("akn:from", default="", namespaces=NS).strip()

            paragraphs = []
            for paragraph in speech.findall("akn:p", NS):
                paragraphs.append("".join(paragraph.itertext()))
            text = " ".join(paragraphs).strip()

            if text != "":
                speeches.append({"speaker": speaker, "text": text})

        if len(speeches) > 0:
            speeches_by_section[section_id] = speeches

    return speeches_by_section


def find_sections_without_text(collection):
    query = {
        "date": {"$gte": START_DATE},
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


def main():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DATABASE_NAME]["raw_debates"]
        fill_from_xml(collection)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


if __name__ == "__main__":
    main()
