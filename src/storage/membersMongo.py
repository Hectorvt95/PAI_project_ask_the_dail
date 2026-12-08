#Insert all the raw  questions into the database
from pymongo import MongoClient

#mongo dababase connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
raw_members = db["raw_members"]
members = db["members"]

def truncate_raw_members():
    print(client.address)
    print(raw_members.full_name)
    print(members.full_name)
    result = raw_members.delete_many({})
    print(f"Deleted raw members: {result.deleted_count}")

def truncate_members():
    result = members.delete_many({})
    print(f"Deleted members: {result.deleted_count}")


def insert_raw_members(raw_data_members):

    for member in raw_data_members:

        member_code = member.get("member").get("memberCode")
        
        result = raw_members.update_one(
            {"memberCode": member_code},
            {"$set": member},
            upsert=True
        )

        if result.upserted_id:
            print(f"New raw member inserted: {member_code}")
        elif result.modified_count:
            print(f"Raw member updated: {member_code}")
        else:
            print(f"Raw member already exists: {member_code}")

def insert_members():

    raw_data_members = raw_members.find({})

    for raw_member in raw_data_members:

        _id = raw_member.get("_id")
        raw_member_data = raw_member.get("member")

        memberships = raw_member_data.get("memberships", [])
        membership = memberships[-1].get("membership") if memberships else {}

        house = membership.get("house", {})
        date_range = membership.get("dateRange", {})

        parties = membership.get("parties", [])
        party = parties[-1].get("party") if parties else {}

        represents = membership.get("represents", [])
        represent = represents[-1].get("represent") if represents else {}

        clean_member = {
            "_id": _id,
            "memberCode": raw_member_data.get("memberCode"),
            "full_name": raw_member_data.get("fullName"),
            "current_membership": {
                "house": house.get("houseCode"),
                "house_number": house.get("houseNo"),
                "start_date": date_range.get("start"),
                "end_date": date_range.get("end"),
                "party": party.get("showAs"),
                "constituency": represent.get("showAs")
            }
        }

        result = members.update_one(
                    {"_id": _id},
                    {"$set": clean_member},
                    upsert=True
                )

        if result.upserted_id:
            print(f"New member inserted: {_id}")
        elif result.modified_count:
            print(f"Existing member updated: {_id}")
        else:
            print(f"Member already exists without changes: {_id}")


def get_members():
    return list(members.find({}))

def get_member_by_code(member_code):
    return members.find_one({"memberCode": member_code})

def get_member_by_id(id):
    return members.find_one({"_id": id})







