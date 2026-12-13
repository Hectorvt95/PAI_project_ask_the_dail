from src.storage.storage import insert_cleaned_questions_mdb, storage_bills, storage_members, storage_votes
from pathlib import Path
from pymongo import MongoClient
import requests
import pandas as pd
import xml.etree.ElementTree as ET
import json
from src.preprocessing import clean_debates, transform_debates
from src.storage import store_debates_mongo
from src.utils.helpers import remove_html


#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
raw_debates = db["raw_debates"]
raw_bills = db["raw_bills"]
raw_questions = db["raw_questions"]

raw_members = db["raw_members"]
raw_votes = db["raw_votes"]

## - DEBATES PRE PROCESSING -##
def process_debates():
    clean_debates.main()
    transform_debates.main()

def store_processed_debates():
    store_debates_mongo.main()


## - BILLS PRE PROCESSING -##
def save_cleaned_bills_json():
    cleaned_file = Path(__file__).resolve().parents[2] / "data" / "processed" / "bills_cleaned.json"
    raw_records = raw_bills.find({})
    cleaned_records = []
    for raw in raw_records:

        bill= raw.get("bill", {})

        _id= bill.get("uri")
        bill_number= bill.get("billNo","")
        year= bill.get("billYear","")
        type= bill.get("billType","")
        title= bill.get("longTitleEn","")
    
        _sponsors = bill.get("sponsors") or []
    
        primary_sponsor = {}
        sponsors = []
    
        #=== get sponsors (members)
        for sponsor in _sponsors:
            sponsorData = sponsor.get("sponsor")
            if sponsorData.get("isPrimary", False)  == True:
                primary_sponsor = {
                    "member_code": sponsorData.get("by", {}).get("uri") or ""
                }
            else:
                sponsors.append({
                    "member_code": sponsorData.get("by", {}).get("uri") or ""
                })
    
        #=== get debate sections
        _debates = bill.get("debates") or []
        debates = []
        for debate in _debates:
            debates.append({
                "debate_id":  debate.get("uri", ""),
                "section_id": debate.get("debateSectionId", ""),
                "title": debate.get("showAs", "")
            })
    
        cleaned_records.append({
            "_id": _id,
            "bill_number": bill_number,
            "year": year,
            "type": type,
            "title": remove_html(title),
            "primary_sponsor": primary_sponsor,
            "sponsors": sponsors,
            "debates": debates
        })    
        
    with open(cleaned_file, "w") as file:
        json.dump(cleaned_records, file, indent=4, default=str)

    print(f"{len(cleaned_records)} bills have been saved at {cleaned_file}")
    
def store_processed_bills():
    save_cleaned_bills_json()
    storage_bills()


## - QUESTIONS PRE PROCESSING - ##
def retrieve_preprocessed_questions():

    raw_records_questions = list(raw_questions.find({}, {})) #to get all the records inside a list from the first record, no filters and no exclusions
    #len(raw_records_questions) #this is a list of dictionaries with all the raw questions

    df = pd.json_normalize(raw_records_questions, sep="_") #this will flatten the whole nested elements
    df = df.sample(n=min(2000, len(df)), random_state=42).copy() #reproducibly select up to 2000 random questions
    df["showAs"] = df["showAs"].str.strip() #to remove the extra spaces before and after the

    #selection of the columns we want to drop as we dont need them to be in the database
    cols_drop = ["questionType", "to_roleType", "to_uri","to_roleCode", "house_showAs", "house_committeeCode", "house_chamberType",  "house_uri","by_uri"]
    df_selected = df.drop(columns=cols_drop).copy()

    #re ordering of all the cols to have a better structure
    cols_order = ["_id","date", "uri", "debateSection_uri","questionNumber",
                  "house_houseNo","debateSection_debateSectionId","debateSection_showAs",
                  "to_showAs","by_showAs","by_memberCode","house_houseCode","showAs",
                  "debateSection_formats_xml_uri"]
    df_selected = df_selected[cols_order]

    #re naming the cols to better understand what they contain
    df_selected = df_selected.rename(columns={
        "house_houseNo" : "dail_number",
        "uri" : "uri",
        "debateSection_uri" : "debateSectionUri",
        "debateSection_debateSectionId": "debate_id",
        "debateSection_showAs": "topic",
        "to_showAs": "department_minister",
        "by_showAs": "deputy",
        "by_memberCode": "deputy_code",
        "house_houseCode": "house",
        "showAs": "question_text",
        "debateSection_formats_xml_uri" : "answer_xml_url"
    })

    #fast checkup if there is any duplicated item
    duplicated = df_selected["uri"].duplicated().sum()
    if duplicated > 0:
        print(f"A count of {duplicated} duplicates were extracted from the cleaned questions")
        df_selected = df_selected.drop_duplicates(subset="uri")

    print(f"A random subset of {len(df_selected)} questions has been created")
    return df_selected

def extract_answers(df_selected):
    count = 0
    for i,record in df_selected.iterrows():
        url = record["answer_xml_url"]
        if not url:continue

        try:
            xml_response = requests.get(url)
            root = ET.fromstring(xml_response.content)
            # namespaces is a identifier that tells which vocab an xml element belongs to.
            # It helps distinguish elements that share the same name for elements,
            # like here <section><title> can be use as well in a webpage
            namespace = {"akn": "http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD13"}

            speeches = root.findall(".//akn:speech",namespace) #this will return a list
            speeches_text = ""

            question_by = root.find(".//akn:question",namespace).get("by")
            responders = []
            speech_by = ""

            for speech in speeches:
                responder = speech.get("by")
                if question_by != responder and responder is not None:
                    responder = responder.lstrip("#")
                    if responder not in responders:
                        responders.append(responder)
                        speech_by += responder + " "
                    for paragraph in speech.findall("akn:p", namespace):
                        if isinstance(paragraph.text,str):
                            speeches_text += paragraph.text

            df_selected.at[i, "answer_text"] = speeches_text
            df_selected.at[i, "answer_by"] = speech_by
            count +=1
        except requests.exceptions.RequestException as e:
            print(f"Something went wrong -->: {e}")

    print(f"A total of {count} answers were extracted from their question-xml relation")
    return df_selected

def clean_answers(df):
    # now for each question they ask, there is a number linked, lets remove that number with a regex
    # https://docs.python.org/3/library/re.html
    df["question_text"] = df["question_text"].str.replace(r"^\s*\d{1,3}\.\s*", "", regex=True) #from the start lets remove numbers with 1 or 3 digits and the dot that comes after
    print("QUESTIONS CLEANING -> The new question_text col has been cleaned from the numeric question at the start. i.e. -> 1. The question..")

    #There are some weird results inside the answers such as  \n\t\t\t\t\t\t  and this is because it registers the line brakes inside the xml, we need to get rid of these
    df["answer_text"] = df["answer_text"].fillna("").apply(lambda x: " ".join(str(x).split())) #this will change all the spaces and indentations for a single space.
    print("QUESTIONS CLEANING -> The new answer_text column has been cleaned fom the line brakes such as /n/t ")

    #The question col might have the same problem, so we will have to apply the same cleaning technique as before
    df["question_text"] = df["question_text"].fillna("").apply(lambda x: " ".join(str(x).split()))
    print("QUESTIONS CLEANING -> The new question_text column has been cleaned fom the line brakes such as /n/t ")

    #there is a document Trailing id that we need to remove for each answer text as this is numeric and will add noise only.
    df["question_text"] = df["question_text"].str.replace(r"\s*\[\d+/\d+\]\s*$", "", regex=True)
    print("QUESTIONS CLEANING -> the new question_text column has been cleaned from the document trailing id as it is numerical and could add noise. i.e. -> [1234/12]")

    # this will replace every single empty space " " with a Null (None) value
    df = df.replace(r"^\s*$", None, regex=True)
    len_before = len(df)

    df = df.dropna().copy()
    print("QUESTIONS CLEANING -> Empty strings replaced with NULL (None)")
    print("QUESTIONS CLEANING -> NULL cols dropped")
    print(f"Length before: {len_before}, Length after: {len(df)}")

    print("QUESTIONS CLEANING -> Process finished")
    return df

def save_cleaned_questions_json(df):
    cleaned_questions = []
    for i, record in df.iterrows():
        _id = df.at[i, "_id"]
        date = df.at[i, "date"]
        uri = df.at[i, "uri"]
        debateSectionUri = df.at[i, "debateSectionUri"]
        debateId = df.at[i, "debate_id"]
        questionNumber = df.at[i, "questionNumber"]
        dail_number = df.at[i, "dail_number"]
        topic = df.at[i, "topic"]
        departmentMinister = df.at[i, "department_minister"]
        deputy = df.at[i, "deputy"]
        deputyCode = df.at[i, "deputy_code"]
        house = df.at[i, "house"]
        questionText = df.at[i, "question_text"]
        answerText = df.at[i, "answer_text"]
        answerBy = df.at[i, "answer_by"]

        question = {
            "_id": int(_id),
            "date": date,
            "uri": uri,
            "debateSectionUri": debateSectionUri,
            "questionNumber": questionNumber,
            "debateId": debateId,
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
        cleaned_questions.append(question)
    questions_cleaned_file = Path(__file__).resolve().parents[2] / "data" / "processed" / "questions_cleaned.json"
    with open(questions_cleaned_file, "w") as file:
        json.dump(cleaned_questions, file, indent=4, default=str)

    print("Total questions in questions_cleaned.json : ", len(cleaned_questions))

def process_questions():
    questions_process_retrieved_df = retrieve_preprocessed_questions()
    questions_process_answer_df = extract_answers(questions_process_retrieved_df)
    questions_process_cleaned_df = clean_answers(questions_process_answer_df)
    return questions_process_cleaned_df

def store_processed_questions(df):
    save_cleaned_questions_json(df)
    insert_cleaned_questions_mdb(df)

## - MEMBERS PRE PROCESSING -##
def save_cleaned_members_json():
    cleaned_file = Path(__file__).resolve().parents[2] / "data" / "processed" / "members_cleaned.json"
    raw_records = raw_members.find({})
    cleaned_records = []
    
    for raw_member in raw_records:
    
        raw_member_data = raw_member.get("member") or {}
        _id = raw_member_data.get("memberCode")

        #===== Extracting only current membership data =========

        memberships = raw_member_data.get("memberships", [])
        membership = memberships[-1].get("membership") if memberships else {}

        house = membership.get("house", {})
        date_range = membership.get("dateRange", {})

        parties = membership.get("parties", [])
        party = parties[-1].get("party") if parties else {}

        represents = membership.get("represents", [])
        represent = represents[-1].get("represent") if represents else {}

        cleaned_records.append({
                "_id": _id,
                "full_name": raw_member_data.get("fullName"),
                "house": house.get("houseCode"),
                "house_number": house.get("houseNo"),
                "start_date": date_range.get("start"),
                "end_date": date_range.get("end"),
                "party": party.get("showAs"),
                "constituency": represent.get("showAs")            
            })    
        
    with open(cleaned_file, "w") as file:
        json.dump(cleaned_records, file, indent=4, default=str)

    print(f"{len(cleaned_records)} members have been saved at {cleaned_file}")
    
def store_processed_members():
    save_cleaned_members_json()
    storage_members()


## - VOTES PRE PROCESSING -##
def save_cleaned_votes_json():
    cleaned_file = Path(__file__).resolve().parents[2] / "data" / "processed" / "votes_cleaned.json"
    
    raw_records = raw_votes.find({})
    cleaned_records = []

    for raw in raw_records:
    
        division = raw.get("division") or {}
        _id = division.get("uri")


        #===== Extracting data from division =========
        house = division.get("house") or {}
        subject = division.get("subject") or {}
        debate = division.get("debate" ) or {}
        tallies = division.get("tallies" ) or {}

        votes_yes = tallies.get("taVotes" ) or {}
        votes_no = tallies.get("nilVotes") or {}
        votes_abstain = tallies.get("staonVotes" ) or {}

        all_votes = []

        #=== get members with votes = Yes
        for member in votes_yes.get("members") or []:
            memberCode = member.get("member", {}).get("memberCode")

            all_votes.append({
                "member_code": memberCode,
                "vote": "Yes"
            })
        
        #=== get members with votes = No
        for member in votes_no.get("members") or []:
            memberCode = member.get("member", {}).get("memberCode")

            all_votes.append({
                "member_code": memberCode,
                "vote": "No"
            })

        #=== get members with votes = Abstain
        for member in votes_abstain.get("members") or []:
            memberCode = member.get("member", {}).get("memberCode")

            all_votes.append({
                "member_code": memberCode,
                "vote": "Abstain"
            })

        cleaned_records.append({
                "_id": _id,
                "vote_id": division.get("voteId"),
                "isBill": division.get("isBill"),
                "uri": division.get("uri"),
                "date": division.get("date"),
                "house": house.get("houseCode"),
                "house_number": house.get("houseNo"),
                "subject": subject.get("showAs", "").strip(),
                "outcome": division.get("outcome"),
                "debate_id": debate.get("uri"),
                "debate_section": debate.get("debateSection"),
                "debate_title": debate.get("showAs"),
                "tallies_count": len(tallies),
                "vote_count_yes": votes_yes.get("tally", 0),
                "vote_count_no": votes_no.get("tally", 0),
                "vote_count_abstain": votes_abstain.get("tally", 0),
                "votes": all_votes
            })    
    
    with open(cleaned_file, "w") as file:
        json.dump(cleaned_records, file, indent=4, default=str)

    print(f"{len(cleaned_records)} votes have been saved at {cleaned_file}")
    
def store_processed_votes():
    save_cleaned_votes_json()
    storage_votes()