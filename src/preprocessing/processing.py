from pathlib import Path
from pymongo import MongoClient
from src.ingestion import fetch_api_debates

#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]


questions = db["clean_questions"]
bills = db["bills"]
members = db["members"]
votes = db["votes"]
merged = db["ask_the_dail"]




## - DEBATES STORAGE - ##


## - BILLS STORAGE - ##


def storage_bills_unified_collection():
    print("--------saving  cleaned bill records to unified collection in Mongo--------")

    bill_records = bills.find({})
    print(f"{bills.count_documents({})} records have been collected from MongoDB")

    inserted_count = 0
    updated_count = 0
    duplicated_count = 0

    for record in bill_records:
        _id = record.get("_id")

        debates = record.get("debates") or []
        sponsors = record.get("sponsors") or []
        primary_sponsor = record.get("primary_sponsor") or {}

        text = "primary sponsor: " + primary_sponsor.get("member_code") or ""

        if len(sponsors) > 0:
            text = text + " sponsors: " + ", ".join([sponsor.get("member_code") for sponsor in sponsors])

        if len(sponsors) > 0:
            text = text + " debates: " + ", ".join([debate.get("title") for debate in debates]) ##TODO: check if this is not redundant

        merged_record = {
            "title": record.get("title"),
            "text": text
        }
       
        result = merged.update_one(
            {"_id": _id},
            {"$set": merged_record},
            upsert=True
        )

        if result.upserted_id:
            inserted_count = inserted_count + 1
        elif result.modified_count > 0:
            updated_count = updated_count + 1
        else:
            duplicated_count = duplicated_count + 1

    print(f"Summary: {inserted_count} bills records have been inserted in merged collection, {updated_count} records have been updated and {duplicated_count} without changes")
        

## - QUESTION STORAGE - ##



