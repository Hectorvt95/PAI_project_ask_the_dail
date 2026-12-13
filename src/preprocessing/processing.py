from pathlib import Path
from pymongo import MongoClient
from src.ingestion import fetch_api_debates

#mongo database connection
client = MongoClient("mongodb://127.0.0.1:27018/?directConnection=true",serverSelectionTimeoutMS=5000)
db = client["ask_the_dail"]


questions = db["clean_questions"]
bills = db["bills"]
members = db["members"]
votes = db["votes"]