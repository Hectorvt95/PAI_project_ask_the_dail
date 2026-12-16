from pymongo import MongoClient
import pandas as pd

#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
questions = db["questions"]
bills = db["bills"]
debates = db["debates"]
merged = db["ask_the_dail"]


## - DEBATES STORAGE - ##
def storage_debates_unified_collection():
    print("--------saving debate chunks to unified collection in Mongo--------")

    clean_debates = db["clean_debates"]
    chunks = clean_debates.find({})
    print(f"{clean_debates.count_documents({})} chunks have been collected from MongoDB")

    inserted_count = 0
    updated_count = 0
    unchanged_count = 0

    for chunk in chunks:
        merged_record = {
            "title": chunk.get("title"),
            "type": "Debate",
            "text": chunk.get("text"),
            "embedding": chunk.get("embedding")
        }

        result = merged.update_one(
            {"_id": chunk["_id"]},
            {"$set": merged_record},
            upsert=True
        )

        if result.upserted_id:
            inserted_count = inserted_count + 1
        elif result.modified_count > 0:
            updated_count = updated_count + 1
        else:
            unchanged_count = unchanged_count + 1

    print(f"Summary: {inserted_count} debate chunks inserted, "
          f"{updated_count} updated and {unchanged_count} without changes")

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
            text = text + " debates: " + ", ".join(
                [debate.get("title") for debate in debates])  ##TODO: check if this is not redundant

        merged_record = {
            "_id": _id,
            "title": record.get("title"),
            "type": "Bill",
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

    print(
        f"Summary: {inserted_count} bills records have been inserted in merged collection, {updated_count} records have been updated and {duplicated_count} without changes")

## - QUESTION STORAGE - ##
def storage_questions_unified_collection():
    records_questions = list(questions.find({}, {}))
    records_questions_df = pd.DataFrame(records_questions)

    count = 0
    for i, record in records_questions_df.iterrows():
        uri = records_questions_df.at[i, "uri"]
        title = records_questions_df.at[i, "topic"]
        question_text = records_questions_df.at[i, "question_text"]
        answer_text = records_questions_df.at[i, "answer_text"]

        question = {
            "_id": uri,
            "title": title,
            "type": "Q/A",
            "text": question_text + "\n\nAnswer: " + answer_text
        }

        result = merged.update_one(
            {"_id": uri},
            {"$set": question},
            upsert=True
        )
        count += 1

        if result.upserted_id:
            print(f"New question/answer inserted, id {uri[-15:]}, count: {count} - {result.acknowledged}")
        elif result.modified_count:
            print(f"Existing question/answer updated, id: ..{uri[-15:]}")
        else:
            print(f"Question/answer id- ..{uri[-15:]} already exists without changes")


