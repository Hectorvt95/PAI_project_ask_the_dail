import pandas as pd
from pymongo import MongoClient
from ..storage.billsMongo import get_bills


def create_df_bills():
    raw_records = get_bills()
    print(f"Total records: {len(raw_records)}")
    df = pd.json_normalize(raw_records, sep="_") #this will flatten the whole nested elements
    return df

