import csv
import json
import os
from datetime import datetime
from pathlib import Path

from pymongo import MongoClient, errors

MONGO_URI = "mongodb://127.0.0.1:27018/?directConnection=true"
DATABASE_NAME = "ask_the_dail"
START_DATE = "2024-12-18"

MIN_WORDS = 8

ROOT_FOLDER = Path(__file__).resolve().parents[2]
SPEECHES_FILE = ROOT_FOLDER / "data" / "processed" / "debates_speeches.json"
QUALITY_FILE = ROOT_FOLDER / "results" / "outputs" / "debates_data_quality.csv"

CHAIR_LABELS = [
    "An Ceann Comhairle",
    "An Leas-Cheann Comhairle",
    "An Cathaoirleach Gníomhach",
    "An Cathaoirleach",
    "An Leas-Chathaoirleach",
    "Acting Chairperson"
]


def read_raw_sections():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        collection = client[DATABASE_NAME]["raw_debates"]
        return list(collection.find({"date": {"$gte": START_DATE}}).sort("date", 1))
    except errors.ServerSelectionTimeoutError:
        print(f"Error: cannot reach MongoDB at {MONGO_URI}. Is the Docker container running?")
        return []
    finally:
        client.close()


def is_valid_date(text):
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def get_speeches(raw):
    speeches = []
    section = raw.get("section", {})
    text_list = section.get("text")
    if text_list is None:
        text_list = []

    for item in text_list:
        if item.get("textType") == "speech":
            speaker = None
            if item.get("speaker") is not None:
                speaker = item["speaker"].get("showAs")
            speeches.append({"speaker": speaker, "text": item.get("text")})

    if len(speeches) == 0:
        speeches = raw.get("xml_speeches", [])
    return speeches


def validate_sections(raw_sections):
    valid = []
    rejected = 0
    for raw in raw_sections:
        if raw.get("_id") is None or not is_valid_date(raw.get("date")):
            rejected += 1
            continue
        if len(get_speeches(raw)) == 0:
            rejected += 1
            continue
        valid.append(raw)
    return valid, rejected


def flatten_speeches(sections):
    speeches = []
    for raw in sections:
        section = raw.get("section", {})
        position = 0
        for speech in get_speeches(raw):
            speeches.append({
                "section_id": raw["_id"],
                "date": raw["date"],
                "house": raw.get("house"),
                "chamber": raw.get("chamber"),
                "title": section.get("showAs"),
                "position": position,
                "speaker": speech.get("speaker"),
                "text": speech.get("text")
            })
            position += 1
    return speeches


def fix_broken_characters(text):
    if "Ã" in text or "â€" in text:
        try:
            text = text.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return text


def remove_speaker_label(text, speaker):
    labels = list(CHAIR_LABELS)
    if speaker:
        labels.append(f"Deputy {speaker}")
        labels.append(f"Senator {speaker}")
        labels.append(speaker)

    for label in labels:
        if text.startswith(label + " "):
            text = text[len(label) + 1:]
            if text.startswith("("):
                end = text.find(")")
                if end != -1:
                    text = text[end + 1:]
            return text.strip()
    return text


def clean_text(text, speaker):
    text = fix_broken_characters(text)
    text = " ".join(text.split())
    text = remove_speaker_label(text, speaker)
    return text


def clean_speeches(speeches):
    cleaned = []
    missing = 0
    changed = 0
    for speech in speeches:
        text = speech.get("text")
        if text is None or text.strip() == "":
            missing += 1
            continue

        new_text = clean_text(text, speech.get("speaker"))
        if new_text != text:
            changed += 1

        speech["text"] = new_text
        cleaned.append(speech)
    return cleaned, missing, changed


def remove_short_speeches(speeches):
    kept = []
    removed = 0
    for speech in speeches:
        word_count = len(speech["text"].split())
        if word_count < MIN_WORDS:
            removed += 1
            continue
        speech["word_count"] = word_count
        kept.append(speech)
    return kept, removed


def remove_duplicates(speeches):
    kept = []
    seen = set()
    removed = 0
    for speech in speeches:
        key = (speech["section_id"], speech["speaker"], speech["text"].lower())
        if key in seen:
            removed += 1
            continue
        seen.add(key)
        kept.append(speech)
    return kept, removed


def save_speeches(speeches):
    os.makedirs(SPEECHES_FILE.parent, exist_ok=True)
    with open(SPEECHES_FILE, "w", encoding="utf-8") as file:
        json.dump(speeches, file, indent=4, ensure_ascii=False)
    print(f"Saved {len(speeches)} clean speeches to {SPEECHES_FILE}")


def save_quality_report(rows):
    os.makedirs(QUALITY_FILE.parent, exist_ok=True)
    with open(QUALITY_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["step", "records_before", "records_after", "note"])
        for row in rows:
            writer.writerow(row)
    print(f"Saved the data-quality table to {QUALITY_FILE}")


def main():
    quality = []

    raw_sections = read_raw_sections()
    if len(raw_sections) == 0:
        print("No raw debate sections found. Run fetch_api_debates.py first.")
        return
    print(f"Retrieved {len(raw_sections)} raw debate sections from MongoDB")

    sections, rejected = validate_sections(raw_sections)
    quality.append(["validate", len(raw_sections), len(sections),
                    f"{rejected} sections with no ID, a bad date or no speech text"])

    speeches = flatten_speeches(sections)
    quality.append(["flatten", len(sections), len(speeches), "one record per speech"])

    before = len(speeches)
    speeches, missing, changed = clean_speeches(speeches)
    quality.append(["clean text", before, len(speeches),
                    f"{missing} speeches with no text; {changed} texts tidied"])

    before = len(speeches)
    speeches, removed = remove_short_speeches(speeches)
    quality.append(["short interjections", before, len(speeches),
                    f"{removed} speeches under {MIN_WORDS} words"])

    before = len(speeches)
    speeches, removed = remove_duplicates(speeches)
    quality.append(["duplicates", before, len(speeches),
                    f"{removed} repeated speeches"])

    print()
    for row in quality:
        print(f"{row[0]}: {row[1]} -> {row[2]} ({row[3]})")
    print()

    save_speeches(speeches)
    save_quality_report(quality)


if __name__ == "__main__":
    main()
