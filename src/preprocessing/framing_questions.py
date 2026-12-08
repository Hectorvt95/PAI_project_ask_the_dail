#cleaning and adding the xml with the answer
import pandas as pd
from pymongo import MongoClient

def create_df_questions():
    client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
    db = client["ask_the_dail"]
    raw_questions = db["raw_questions"]

    raw_records_questions = list(raw_questions.find({}, {})) #to get all the records inside a list from the first record, no filters and no exclusions
    len(raw_records_questions) #this is a list of dictionaries with all the raw questions

    df = pd.json_normalize(raw_records_questions, sep="_") #this will flatten the whole nested elements
    df = df.iloc[-2000:].copy()
    df["showAs"] = df["showAs"].str.strip() #to remove the extra spaces before and after the

    #selection of the columns we want to drop as we dont need them to be in the database
    cols_drop = ["uri", "questionType","debateSection_formats_pdf","debateSection_uri", "to_roleType", "to_uri","to_roleCode", "house_showAs", "house_committeeCode", "house_chamberType",  "house_uri","by_uri"]
    df = df.drop(columns=cols_drop)

    #re ordering of all the cols to have a better structure
    cols_order = ["_id","date", "questionNumber","house_houseNo","debateSection_debateSectionId","debateSection_showAs","to_showAs","by_showAs","by_memberCode","house_houseCode","showAs","debateSection_formats_xml_uri"]
    df = df[cols_order]

    #re naming the cols to better understand what they contain
    df = df.rename(columns={
        "house_houseNo" : "dail_number",
        "debateSection_debateSectionId": "debate_id",
        "debateSection_showAs": "topic",
        "to_showAs": "department_minister",
        "by_showAs": "deputy",
        "by_memberCode": "deputy_code",
        "house_houseCode": "house",
        "showAs": "question_text",
        "debateSection_formats_xml_uri" : "answer_xml_url"
    })

    # print(df.shape)
    # print(df.columns.tolist())
    # print(df.head(2))
    print("A subset of the last 2000 last questions has been created")
    return df




