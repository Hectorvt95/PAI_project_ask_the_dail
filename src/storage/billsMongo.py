#Insert all the raw  Legislation (bills) into the database
from pymongo import MongoClient

#mongo dababase connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
raw_bills = db["raw_bills"]
bills = db["bills"]

def truncate_raw_bills():
    print(client.address)
    print(raw_bills.full_name)
    print(bills.full_name)
    result = raw_bills.delete_many({})
    print(f"Deleted raw records: {result.deleted_count}")

def truncate_bills():
    result = bills.delete_many({})
    print(f"Deleted records: {result.deleted_count}")


def insert_raw_bills(raw_data):

    for raw in raw_data:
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

def insert_bills():

    raw_records = raw_bills.find({})

    for raw in raw_records:

        _id= raw.get("_id")

        bill= raw.get("bill", {})
        bill_number= bill.get("billNo","")
        year= bill.get("billYear","")
        type= bill.get("billType","")
        type_id= bill.get("billTypeURI","")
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


        clean_data = {
            "bill_number": bill_number,
            "year": year,
            "type": type,
            # "type_id": type_id,
            "title": title,
            "primary_sponsor": primary_sponsor,
            "sponsors": sponsors,
            "debates": debates
        }
        # print(f"clean_data: {clean_data}")


        result = bills.update_one(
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


def get_bills():
    return list(bills.find({}))

def get_bills_by_id(id):
    return bills.find_one({"_id": id})







