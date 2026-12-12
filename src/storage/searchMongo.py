#Insert all the raw  votes into the database
from pymongo import MongoClient

#mongo dababase connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]

raw_votes = db["raw_votes"]
votes = db["votes"]

raw_questions= db["raw_questions"]
questions= db["raw_questions"]

members = db["members"]
raw_members = db["raw_members"]

debates = db["raw_debates"]
raw_debates = db["raw_debates"]


def get_votes():
    return list(votes.find({}))

def get_votes_by_id(id):
    return votes.find_one({"_id": id})

def get_votes_by_section_id(debate_id, section_id, includeMembers=False):

    records = list(votes.find({
        "debate_id": debate_id,
        "debate_section": section_id
    }))

    print(f'records: {records}')

    if includeMembers:
        for record in records:
            for v in record.get("votes") or []:
                member_code = v.get("member_code")

                if member_code:
                    v["member"] = get_member_by_id(member_code)

    return records




def get_members():
    return list(members.find({}))

def get_member_by_code(member_code):
    return members.find_one({"memberCode": member_code})

def get_member_by_id(id):
    return members.find_one({"_id": id})


def get_debates():
    return list(debates.find({}))

def get_debates_by_id(id):
    return debates.find_one({"_id": id})

def get_debate_section(debate_id, section_id, includeQuestions=False, includeMembers=False, includeVotes=False):

    records = list(debates.aggregate([
        {
            "$match": {
                "_id": debate_id,
                "record.debateSections.debateSection.debateSectionId": section_id
            }
        },
        {
            "$set": {
                "record.debateSections": {
                    "$filter": {
                        "input": "$record.debateSections",
                        "as": "section",
                        "cond": {
                            "$eq": [
                                "$$section.debateSection.debateSectionId",
                                section_id
                            ]
                        }
                    }
                }
            }
        }
    ]))

    if not records:
        return None

    debate = records[0]
    section = debate["record"]["debateSections"][0]["debateSection"]

    #============================================
    #===== Getting related questions ============
    #============================================
    if includeQuestions:
        sectionType = section.get("debateType")

        if sectionType == "questions":
            section["questions"] = list(questions.find({
                "debate_id": debate_id,
                "debate_section": section_id
            }))

    #============================================
    #===== Getting related Votes ================
    #============================================
    if includeVotes:
        section["votes"] = get_votes_by_section_id(
            debate_id,
            section_id,
            includeMembers
        )

    return section



