import pandas as pd
from pymongo import MongoClient
from src.storage.votesMongo import get_votes


def create_df_votes():
    raw_records = get_votes()
    print(f"Total records: {len(raw_records)}")
    df = pd.json_normalize(raw_records, sep="_") #this will flatten the whole nested elements
    return df

