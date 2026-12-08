"""
Ingest the debates from the Oireachtas API (JSON) into MongoDB (raw_debates).

* Scope: Dáil and Seanad sitting days (chamber_type=house) from config.WINDOW_START
  (first sitting of the 34th Dáil) to the run date.
* Month by month, because one API query returns at most 10,000 results.
* Page by page (limit/skip), with retries for network and server errors.
* Each sitting day is stored once: _id = its Oireachtas URI (upsert), with
  `source` and `fetched_at` added and the API record kept unchanged in `record`.

Usage (from the repository root):
    python -m src.ingestion.fetch_api_debates
"""
import argparse
import time

import requests

from src.storage.store_debates_mongo import get_db, upsert_raw
from src.utils import config
from src.utils.helpers import get_with_retry, month_ranges

URL = f"{config.API_BASE}/debates"


def validate_date(text):
    from datetime import datetime
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid date '{text}': use YYYY-MM-DD") from exc
    return text


def fetch_month(session, first, last):
    """Yield every debate record (one per sitting day) between first and last."""
    skip = 0
    while True:
        params = {"chamber_type": "house", "date_start": first, "date_end": last,
                  "limit": config.PAGE_SIZE, "skip": skip}
        results = get_with_retry(session, URL, params=params).json().get("results") or []
        if not results:                      # an empty page means there is nothing left
            return
        for item in results:
            record = item.get("debateRecord")
            if record:
                yield record
        skip += len(results)
        time.sleep(config.PAUSE_BETWEEN_REQUESTS)


def ingest_debates(db, start=None, end=None, session=None):
    start = validate_date(start or config.WINDOW_START)
    end = validate_date(end or config.window_end())
    if start > end:
        raise ValueError("start date must not be after end date")
    session = session or requests.Session()
    session.headers.update({"User-Agent": "AskTheDail-student-project (NCI H9PAI)"})

    counts = {"received": 0, "inserted": 0, "updated": 0, "missing_id": 0}
    for first, last in month_ranges(start, end):
        for record in fetch_month(session, first, last):
            counts["received"] += 1
            if not record.get("uri"):
                counts["missing_id"] += 1
                continue
            new = upsert_raw(db.raw_debates, record["uri"], record, "debates")
            counts["inserted" if new else "updated"] += 1
        print(f"{first[:7]}: {counts['received']} sitting days received so far")
    db.raw_debates.create_index("record.date")
    counts["total_in_collection"] = db.raw_debates.count_documents({})
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description="Download the debates into raw_debates")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    args = parser.parse_args(argv)
    print("Finished:", ingest_debates(get_db(), args.start, args.end))


if __name__ == "__main__":
    main()
