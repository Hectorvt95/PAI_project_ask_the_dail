from pathlib import Path
from pymongo import MongoClient
from src.ingestion import fetch_api_debates

#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]
questions = db["questions"]
bills = db["bills"]
debates = db["debates"]
merged = db["ask_the_dail"]


## - DEBATES STORAGE - ##


## - BILLS STORAGE - ##


## - QUESTION STORAGE - ##



