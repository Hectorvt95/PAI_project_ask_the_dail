#Insert all the raw  votes into the database
from pymongo import MongoClient

#mongo dababase connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]

votes = db["votes"]
questions= db["questions"]
members = db["members"]
debates = db["clean_debates"] 
bills = db["bills"] 

def get_bills():
    return list(bills.find({}))

def get_bill_by_id(id):
    record = bills.find_one({"_id": id})

    if not record:
        return None

    primary_sponsor = record.get("primary_sponsor") or {}

    if primary_sponsor:
        member_code = primary_sponsor.get("member_code")
        if member_code:
            primary_sponsor["member"] = get_member_by_id(member_code) or {}

    for s in record.get("sponsors") or []:
        member_code = s.get("member_code")
        if member_code:
            s["member"] = get_member_by_id(member_code) or {}

    return record

def get_questions():
    return list(questions.find({}))

def get_question_by_id(id):
    return questions.find_one({"_id": id})

def get_question_by_uri(uri, includeMembers=False, includeVotes=False):
    question = questions.find_one({"uri": uri})

    if includeVotes and question:
        question["votes"] = get_votes_by_date(question.get('date', ''), question.get('debate_id', ''), includeMembers)

    return question

def get_votes():
    return list(votes.find({}))

def get_vote_by_id(id):
    return votes.find_one({"_id": id})
    

def get_votes_by_date(date, section_id, includeMembers=False):
    # votes are stored one record per member vote (flattened);
    # group them back into one record per division
    rows = list(votes.find({
        "date": date,
        "debate_section": section_id
    }))

    divisions = {}
    for row in rows:
        vote_id = row.get("vote_id")
        if vote_id not in divisions:
            divisions[vote_id] = {
                "vote_id": vote_id,
                "date": row.get("date"),
                "subject": row.get("subject"),
                "outcome": row.get("outcome"),
                "vote_count_yes": row.get("vote_count_yes"),
                "vote_count_no": row.get("vote_count_no"),
                "vote_count_abstain": row.get("vote_count_abstain"),
                "votes": []
            }

        vote = {
            "member_code": row.get("member_code"),
            "member_name": row.get("member_name"),
            "vote": row.get("vote")
        }
        if includeMembers:
            vote["member"] = get_member_by_id(row.get("member_code"))

        divisions[vote_id]["votes"].append(vote)

    return list(divisions.values())


def get_votes_by_section_id(debate_id, section_id, includeMembers=False):
    # votes are stored one record per member vote (flattened);
    # group them back into one record per division
    rows = list(votes.find({
        "debate_id": debate_id,
        "debate_section": section_id
    }))

    divisions = {}
    for row in rows:
        vote_id = row.get("vote_id")
        if vote_id not in divisions:
            divisions[vote_id] = {
                "vote_id": vote_id,
                "date": row.get("date"),
                "subject": row.get("subject"),
                "outcome": row.get("outcome"),
                "vote_count_yes": row.get("vote_count_yes"),
                "vote_count_no": row.get("vote_count_no"),
                "vote_count_abstain": row.get("vote_count_abstain"),
                "votes": []
            }

        vote = {
            "member_code": row.get("member_code"),
            "member_name": row.get("member_name"),
            "vote": row.get("vote")
        }
        if includeMembers:
            vote["member"] = get_member_by_id(row.get("member_code"))

        divisions[vote_id]["votes"].append(vote)

    return list(divisions.values())

def get_members():
    return list(members.find({}))

def get_member_by_code(member_code):
    return members.find_one({"memberCode": member_code})

def get_member_by_id(id):
    return members.find_one({"_id": id})

def get_debates():
    return list(debates.find({}))

def get_debate_by_id(id):
    return debates.find_one({"_id": id})

def get_debate_section_by_debate_id(id, includeMembers=False, includeVotes=False):
    debate = debates.find_one({"_id": id})

    if debate:          
        #============================================
        #===== Getting related Votes ================
        #============================================
        if includeVotes:
            debate["votes"] = get_votes_by_date(
                debate.get("date"),
                debate.get("section_id").split("/")[-1],
                includeMembers
            )

    
    return debate
                                    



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
        section["votes"] = get_votes_by_date(
            debate_id,
            section_id,
            includeMembers
        )

    return section



