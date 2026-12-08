import pandas as pd
from pymongo import MongoClient
from src.storage.membersMongo import get_members


def create_df_members():
    raw_records = get_members()
    print(f"Total members: {len(raw_records)}")
    df = pd.json_normalize(raw_records, sep="_") #this will flatten the whole nested elements
    return df

