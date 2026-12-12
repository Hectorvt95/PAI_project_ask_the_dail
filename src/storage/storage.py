from pathlib import Path
import json
from pymongo import MongoClient

#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
raw_debates = db["raw_debates"]
raw_bills = db["raw_bills"]
raw_questions = db["raw_questions"]
raw_members = db["raw_members"]
raw_votes = db["raw_votes"]

cleaned_questions = db["clean_questions"]


## - DEBATES STORAGE -##



## - BILLS STORAGE -##
bills_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "bills.json"
def load_raw_bills():
    print("--------loading bills from json --------")
    try:
        with open(bills_raw_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Bills file was not found at: {bills_raw_json}. Fetch bills first (ingestion)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Raw bills file is not a valid JSON: {bills_raw_json}")

def truncate_raw_bills():
    print("------deleting previous raw bills records in Mongo--------")
    result = raw_bills.delete_many({})
    print(f"{result.deleted_count} records were deleted")

def storage_raw_bills():
    print("------saving records from json to Mongo--------")

    raw_data_records = load_raw_bills()
    print(f"{len(raw_data_records)} records has been collected from json file")

    truncate_raw_bills()

    for raw in raw_data_records:
        _id = raw.get("bill", {}).get("uri")

        result = raw_bills.update_one(
            {"_id": _id},
            {"$set": raw},
            upsert=True
        )

        if result.upserted_id:
            print(f"New raw record inserted: {_id}")
        elif result.modified_count:
            print(f"Raw record updated: {_id}")
        else:
            print(f"Raw record already exists: {_id}")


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
        debateId = df.at[i,"debateId"]
        topic = df.at[i,"topic"]
        departmentMinister = df.at[i,"departmentMinister"]
        deputy = df.at[i,"deputy"]
        deputyCode = df.at[i,"deputyCode"]
        house = df.at[i,"house"]
        questionText = df.at[i,"questionText"]
        answerText = df.at[i,"answerText"]
        answerBy = df.at[i,"answerBy"]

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


## - MEMBERS INGESTION -##
members_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "members.json"
def load_raw_members():
    print("--------loading members from json --------")
    try:
        with open(members_raw_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Members file was not found at: {members_raw_json}. Fetch members first (ingestion process)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Raw members file is not a valid JSON: {members_raw_json}")

def truncate_raw_members():
    print("------deleting previous raw members records in Mongo--------")
    result = raw_members.delete_many({})
    print(f"{result.deleted_count} records were deleted")


def storage_raw_members():
    print("------saving members records from json to Mongo--------")

    raw_data_records = load_raw_members()
    print(f"{len(raw_data_records)} records has been collected from json file")

    truncate_raw_members()

    for member in raw_data_records:
    
        member_code = member.get("member").get("memberCode")
        
        result = raw_members.update_one(
            {"_id": member_code},
            {"$set": member},
            upsert=True
        )

        if result.upserted_id:
            print(f"New raw member inserted: {member_code}")
        elif result.modified_count:
            print(f"Raw member updated: {member_code}")
        else:
            print(f"Raw member already exists: {member_code}")

## - VOTES INGESTION -##
votes_raw_json = Path(__file__).resolve().parents[2] / "data" / "raw" / "votes.json"
def load_raw_votes():
    print("--------loading votes from json --------")
    try:
        with open(votes_raw_json, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Votes file was not found at: {votes_raw_json}. Fetch votes first (ingestion process)")
    except json.decoder.JSONDecodeError as e:#
        raise ValueError(f"Raw votes file is not a valid JSON: {votes_raw_json}")

def truncate_raw_votes():
    print("------deleting previous raw votes records in Mongo--------")
    result = raw_votes.delete_many({})
    print(f"{result.deleted_count} records were deleted")


def storage_raw_votes():
    print("------saving votes records from json to Mongo--------")

    raw_data_records = load_raw_votes()
    print(f"{len(raw_data_records)} records has been collected from json file")

    truncate_raw_votes()
    
    for raw in raw_data_records:
        _id = raw.get("division", {}).get("uri")

        result = raw_votes.update_one(
            {"_id": _id},
            {"$set": raw},
            upsert=True
        )

        if result.upserted_id:
            print(f"New raw record inserted: {_id}")
        elif result.modified_count:
            print(f"Raw record updated: {_id}")
        else:
            print(f"Raw record already exists: {_id}")

