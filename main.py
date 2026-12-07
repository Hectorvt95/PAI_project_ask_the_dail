from environment.current_dail import dates
from src.ingestion import fetch_questions


for date in dates.dates:
    for start_date, end_date in date:
        fetch_questions.fetch_questions(start_date, end_date)