from pathlib import Path
import json
from pymongo import MongoClient

#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
raw_debates = db["raw_debates"]
raw_bills = db["raw_bills"]
raw_questions = db["raw_questions"]

## - DEBATES INGESTION -##



## - BILLS INGESTION -##



## - QUESTIONS INGESTION - ##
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