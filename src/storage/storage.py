from pathlib import Path
import json
import numpy as np
import os
import pprint
from datetime import datetime, timezone
from pymongo import MongoClient, errors

#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
raw_debates = db["raw_debates"]
raw_bills = db["raw_bills"]
raw_questions = db["raw_questions"]
raw_members = db["raw_members"]
raw_votes = db["raw_votes"]

cleaned_questions = db["questions"]
bills = db["bills"]
members = db["members"]
votes = db["votes"]

## - DEBATES STORAGE -##
debates_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "debates.json"
DEBATES_MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DEBATES_DATABASE = "ask_the_dail"
DEBATES_ROOT_FOLDER = Path(__file__).resolve().parents[2]
DEBATES_CHUNKS_FILE = DEBATES_ROOT_FOLDER / "data" / "processed" / "debates_chunks.json"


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
    client = MongoClient(DEBATES_MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DEBATES_DATABASE]["raw_debates"]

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
        print(f"Error: cannot reach MongoDB at {DEBATES_MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


def storage_raw_debates():
    try:
        with open(debates_raw_json, "r", encoding="utf-8") as file:
            records = json.load(file)
    except FileNotFoundError:
        print(f"Debates file not found at: {debates_raw_json}. Fetch debates first (ingestion)")
        return
    except json.decoder.JSONDecodeError:
        print(f"Raw debates file is not a valid JSON: {debates_raw_json}")
        return

    sections = split_into_sections(records)
    print(f"Split {len(records)} debate days into {len(sections)} debate sections")
    save_sections_to_mongo(sections)


def load_debate_chunks():
    if not os.path.exists(DEBATES_CHUNKS_FILE):
        print(f"Error: {DEBATES_CHUNKS_FILE} not found. Run the debates preprocessing first.")
        return []
    with open(DEBATES_CHUNKS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_debate_chunks(collection, chunks):
    deleted = collection.delete_many({})
    print(f"Removed {deleted.deleted_count} old chunks")

    collection.insert_many(chunks)
    print(f"Inserted {collection.count_documents({})} chunks into clean_debates")


def create_debate_indexes(collection):
    collection.create_index("date")
    collection.create_index("speakers")
    collection.create_index([("title", "text"), ("text", "text")], name="title_text")
    print("Created indexes on date, speakers, and a text index on title + text")


def show_debate_example_queries(collection):
    print("\n1. Number of chunks from 2025 onwards:")
    print(collection.count_documents({"date": {"$gte": "2025-01-01"}}))

    print("\n2. The three most recent chunks (title, date, speakers):")
    results = collection.find(
        {},
        {"_id": 0, "title": 1, "date": 1, "speakers": 1}
    ).sort("date", -1).limit(3)
    for chunk in results:
        pprint.pprint(chunk)

    print("\n3. Debate titles about housing ($regex, ignoring case):")
    titles = collection.distinct("title", {"title": {"$regex": "housing", "$options": "i"}})
    for title in titles[:5]:
        print(" -", title)

    print("\n4. Keyword search for 'mental health services' ($text), best matches first:")
    results = collection.find(
        {"$text": {"$search": "mental health services"}},
        {"_id": 0, "title": 1, "date": 1, "score": {"$meta": "textScore"}}
    ).sort([("score", {"$meta": "textScore"})]).limit(3)
    for chunk in results:
        pprint.pprint(chunk)


def store_clean_debates():
    chunks = load_debate_chunks()
    if len(chunks) == 0:
        return

    client = MongoClient(DEBATES_MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DEBATES_DATABASE]["clean_debates"]
        save_debate_chunks(collection, chunks)
        create_debate_indexes(collection)
        show_debate_example_queries(collection)
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {DEBATES_MONGO_URI}. Is the Docker container running?")
    finally:
        client.close()


## - BILLS STORAGE -##
bills_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "bills.json"
bills_cleaned_json = Path(__file__).resolve().parents[2] / "data" / "processed" / "bills_cleaned.json"

def load_raw_bills():
    print("--------loading bills from json --------")
    try:
        with open(bills_raw_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Bills json file was not found at: {bills_raw_json}. Fetch bills first (ingestion)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Raw bills file is not a valid JSON: {bills_raw_json}")

def load_cleaned_bills():
    print("--------loading cleaned bills from json --------")
    try:
        with open(bills_cleaned_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Cleaned Bills json file was not found at: {bills_cleaned_json}. Preprocess bills first (preprocessing.py)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Cleaned bills file is not a valid JSON: {bills_cleaned_json}")

def truncate_raw_bills():
    print("--------deleting previous raw bills records in Mongo--------")
    result = raw_bills.delete_many({})
    print(f"{result.deleted_count} records were deleted")

def truncate_bills():
    print("--------deleting previous bills records in Mongo--------")
    result = bills.delete_many({})
    print(f"{result.deleted_count} records were deleted")

def storage_raw_bills():
    print("--------saving raw bill records from json to Mongo--------")

    raw_data_records = load_raw_bills()
    print(f"{len(raw_data_records)} records have been collected from json file")

    truncate_raw_bills()

    if len(raw_data_records) > 0:
        result = raw_bills.insert_many(raw_data_records)
        print(f"Summary: {len(result.inserted_ids)} records have been inserted")

    else:
         print(f"No records have been loaded from json file")


def storage_bills():
    print("--------saving  cleaned records from json to Mongo--------")

    cleaned_data_records = load_cleaned_bills()
    print(f"{len(cleaned_data_records)} records have been collected from json file")

    truncate_bills()

    inserted_count = 0
    updated_count = 0
    duplicated_count = 0

    for raw in cleaned_data_records:
        _id = raw.get("_id")
       
        result = bills.update_one(
            {"_id": _id},
            {"$set": raw},
            upsert=True
        )

        if result.upserted_id:
            # print(f"New raw record inserted: {_id}")
            inserted_count = inserted_count + 1
        elif result.modified_count > 0:
            # print(f"Raw record updated: {_id}")
            updated_count = updated_count + 1
        else:
            # print(f"Raw record already exists without changes: {_id}")
            duplicated_count = duplicated_count + 1

    print(f"Summary: {inserted_count} records have been inserted, {updated_count} records have been updated and {duplicated_count} without changes")
        

## - QUESTIONS STORAGE - ##
questions_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "questions.json"
def load_raw_questions():
    try:
        with open(questions_raw_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Questions file not found at: {questions_raw_json}. Fetch questions first")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Raw questions file is not a valid JSON: {questions_raw_json}")

def storage_raw_questions():
    try:
        raw_data_questions = load_raw_questions()
    except (FileNotFoundError, ValueError) as e:
        print("Cannot load the questions.json")
        return

    number_id = 0
    for question in raw_data_questions:
        _id = number_id
        questions = question.get("question",{}) #it gives back all the dictionaries

        date = questions.get("date", None)
        uri_question = questions.get("uri", None)

        debateSection = questions.get("debateSection", {}) #gives dictionary of deb section
        formats = debateSection.get("formats", {})
        pdf = formats.get("pdf", None)
        formats_xml = formats.get("xml",{}).get("uri", None)

        debateSectionId = debateSection.get("debateSectionId", None)
        debateSection_uri = debateSection.get("uri", None)
        debateSection_showAs = debateSection.get("showAs", None)

        to = questions.get("to", {})
        roleType = to.get("roleType", None)
        to_showAs = to.get("showAs", None)
        to_uri = to.get("uri", None)
        roleCode = to.get("roleCode", None)

        questionNumber = questions.get("questionNumber", None)
        question_showAs = questions.get("showAs", None)
        questionType = questions.get("questionType", None)

        house= questions.get("house", {})
        house_uri = house.get("uri", None)
        chamberType = house.get("chamberType", None)
        committeeCode = house.get("committeeCode", None)
        house_showAs = house.get("showAs", None)
        houseNo = house.get("houseNo", None)
        houseCode = house.get("houseCode", None)

        by = questions.get("by", {})
        by_showAs = by.get("showAs", None)
        memberCode = by.get("memberCode", None)
        by_uri = by.get("uri", None)

        #based on the original structure of the retrived API, I designed a blueprint of how the questions looks raw
        question = {
            "_id": _id,
            "date": date,
            "uri": uri_question,
            "debateSection": {
                "debateSectionId" : debateSectionId,
                "showAs": debateSection_showAs,
                "formats":{
                    "pdf" : pdf,
                    "xml" : {
                        "uri": formats_xml
                    }
                },
                "uri": debateSection_uri
            },
            "to": {
                "roleType": roleType,
                "showAs": to_showAs,
                "uri": to_uri,
                "roleCode": roleCode
            },
            "questionNumber": questionNumber,
            "showAs": question_showAs,
            "questionType": questionType,
            "house": {
                "showAs": house_showAs,
                "committeeCode": committeeCode,
                "chamberType":chamberType,
                "houseNo": houseNo,
                "houseCode": houseCode,
                "uri": house_uri
            },
            "by": {
                "showAs": by_showAs,
                "memberCode": memberCode,
                "uri": by_uri
            }
        }

        result = raw_questions.update_one(
            {"_id": _id},
            {"$set": question},
            upsert=True)
        number_id +=1

        if result.upserted_id:
            #print(result.acknowledged)
            print(f"New question inserted, id: {number_id} - {result.acknowledged}" )
        elif result.modified_count:
            print(f"Existing question updated, id: {number_id}")
        else:
            print(f"Question id-{number_id} already exists without changes")

def insert_cleaned_questions_mdb(df):
    for i,record in df.iterrows():
        _id = df.at[i,"_id"]
        date = df.at[i,"date"]
        uri = df.at[i,"uri"]
        debateSectionUri = df.at[i,"debateSectionUri"]
        questionNumber = df.at[i,"questionNumber"]
        dail_number = df.at[i,"dail_number"]
        debateId = df.at[i,"debate_id"]
        topic = df.at[i,"topic"]
        departmentMinister = df.at[i,"department_minister"]
        deputy = df.at[i,"deputy"]
        deputyCode = df.at[i,"deputy_code"]
        house = df.at[i,"house"]
        questionText = df.at[i,"question_text"]
        answerText = df.at[i,"answer_text"]
        answerBy = df.at[i,"answer_by"]

        question = {
            "_id": _id,
            "date": date,
            "uri": uri,
            "debateSectionUri": debateSectionUri,
            "debateId": debateId,
            "questionNumber": questionNumber,
            "dail_number": dail_number,
            "topic": topic,
            "departmentMinister": departmentMinister,
            "deputy": deputy,
            "deputyCode": deputyCode,
            "house": house,
            "questionText": questionText,
            "answerText": answerText,
            "answerBy": answerBy
        }

        #This correct a small error handling numbers, when we transform numbers, they return np.int64 instead
        #of the real value, so we need to return it to a normal numeric value
        question = {
            key: value.item() if isinstance(value, np.generic) else value
            for key, value in question.items()
        }

        result = cleaned_questions.update_one(
            {"_id": question["_id"]},
            {"$set": question}
            , upsert=True)

        if result.upserted_id:
            print(f"New cleaned question inserted, id: {_id} - {result.acknowledged}" )
        elif result.modified_count:
            print(f"Existing cleaned question updated, id: {_id}")
        else:
            print(f"Cleaned question id-{_id} already exists without changes")


## - MEMBERS STORAGE -##
members_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "members.json"
members_cleaned_json = Path(__file__).resolve().parents[2] / "data" / "processed" / "members_cleaned.json"

def load_raw_members():
    print("--------loading raw members from json --------")
    try:
        with open(members_raw_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Raw Members json file was not found at: {members_raw_json}. Fetch members first (ingestion process)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Raw members file is not a valid JSON: {members_raw_json}")

def load_cleaned_members():
    print("--------loading cleaned members from json --------")
    try:
        with open(members_cleaned_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Cleaned Members json file was not found at: {members_cleaned_json}. Preprocess members first (preprocessing.py)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Cleaned Members file is not a valid JSON: {members_cleaned_json}")

def truncate_raw_members():
    print("--------deleting previous raw members records in Mongo--------")
    result = raw_members.delete_many({})
    print(f"{result.deleted_count} records were deleted")

def truncate_members():
    print("--------deleting previous members records in Mongo--------")
    result = members.delete_many({})
    print(f"{result.deleted_count} records were deleted")

def storage_raw_members():
    print("--------saving raw member records from json to Mongo--------")

    raw_data_records = load_raw_members()
    print(f"{len(raw_data_records)} records have been collected from json file")

    truncate_raw_members()

    if len(raw_data_records) > 0:
        result = raw_members.insert_many(raw_data_records)
        print(f"Summary: {len(result.inserted_ids)} records have been inserted")

    else:
         print(f"No records have been loaded from json file")

      
def storage_members():
    print("--------saving  cleaned records from json to Mongo--------")

    cleaned_data_records = load_cleaned_members()
    print(f"{len(cleaned_data_records)} records have been collected from json file")

    truncate_members()

    inserted_count = 0
    updated_count = 0
    duplicated_count = 0

    for raw in cleaned_data_records:
        _id = raw.get("_id")

        result = members.update_one(
            {"_id": _id},
            {"$set": raw},
            upsert=True
        )

        if result.upserted_id:
            # print(f"New raw record inserted: {_id}")
            inserted_count = inserted_count + 1
        elif result.modified_count > 0:
            # print(f"Raw record updated: {_id}")
            inserted_count = updated_count + 1
        else:
            # print(f"Raw record already exists without changes: {_id}")
            duplicated_count = duplicated_count + 1

    print(f"Summary: {inserted_count} records have been inserted, {updated_count} records have been updated and {duplicated_count} without changes")
    

## - VOTES STORAGE -##
votes_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "votes.json"
votes_cleaned_json = Path(__file__).resolve().parents[2] / "data" / "processed" / "votes_cleaned.json"

def load_raw_votes():
    print("--------loading votes from json --------")
    try:
        with open(votes_raw_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Raw Votes json file was not found at: {votes_raw_json}. Fetch votes first (ingestion process)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Raw votes file is not a valid JSON: {votes_raw_json}")

def load_cleaned_votes():
    print("--------loading cleaned votes from json --------")
    try:
        with open(votes_cleaned_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Cleaned Votes json file was not found at: {votes_cleaned_json}. Run preprocessing first")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Cleaned votes file is not a valid JSON: {votes_cleaned_json}")

def truncate_raw_votes():
    print("--------deleting previous raw votes records in Mongo--------")
    result = raw_votes.delete_many({})
    print(f"{result.deleted_count} records were deleted")

def truncate_votes():
    print("--------deleting previous votes records in Mongo--------")
    result = votes.delete_many({})
    print(f"{result.deleted_count} records were deleted")

def storage_raw_votes():
    print("--------saving  raw votes records from json to Mongo--------")

    raw_data_records = load_raw_votes()
    print(f"{len(raw_data_records)} records have been collected from json file")

    truncate_raw_votes()
    
    if len(raw_data_records) > 0:
        result = raw_votes.insert_many(raw_data_records)
        print(f"Summary: {len(result.inserted_ids)} records have been inserted")

    else:
         print(f"No records have been loaded from json file")


def storage_votes():
    print("--------saving  cleaned votes records from json to Mongo--------")

    cleaned_data_records = load_cleaned_votes()
    print(f"{len(cleaned_data_records)} records have been collected from json file")

    truncate_votes()

    inserted_count = 0
    updated_count = 0
    duplicated_count = 0

    for raw in cleaned_data_records:
        _id = raw.get("_id")

        result = votes.update_one(
            {"_id": _id},
            {"$set": raw},
            upsert=True
        )

        if result.upserted_id:
            # print(f"New raw record inserted: {_id}")
            inserted_count = inserted_count + 1
        elif result.modified_count > 0:
            # print(f"Raw record updated: {_id}")
            inserted_count = updated_count + 1
        else:
            # print(f"Raw record already exists without changes: {_id}")
            duplicated_count = duplicated_count + 1

    print(f"Summary: {inserted_count} records have been inserted, {updated_count} records have been updated and {duplicated_count} without changes")
    