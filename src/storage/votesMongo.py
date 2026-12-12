#Insert all the raw  votes into the database
from pymongo import MongoClient

#mongo dababase connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
raw_votes = db["raw_votes"]
votes = db["votes"]

def truncate_raw_votes():
    print(client.address)
    print(raw_votes.full_name)
    print(votes.full_name)
    result = raw_votes.delete_many({})
    print(f"Deleted raw votes records: {result.deleted_count}")

def truncate_votes():
    result = votes.delete_many({})
    print(f"Deleted votes records: {result.deleted_count}")


def insert_raw_votes(raw_data):

    for raw in raw_data:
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

def insert_votes():

    raw_records = raw_votes.find({})

    for raw in raw_records:

        _id = raw.get("_id")
        division = raw.get("division", {})
        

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

        clean_data = {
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
        }

        # print(clean_data)

        result = votes.update_one(
                    {"_id": _id},
                    {"$set": clean_data},
                    upsert=True
                )

        if result.upserted_id:
            print(f"New record inserted: {_id}")
        elif result.modified_count:
            print(f"Existing record updated: {_id}")
        else:
            print(f"Record already exists without changes: {_id}")


def get_votes():
    return list(votes.find({}))

def get_votes_by_id(id):
    return votes.find_one({"_id": id})







