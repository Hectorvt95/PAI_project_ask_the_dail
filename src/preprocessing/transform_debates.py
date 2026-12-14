import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

CHUNK_WORDS = 200
MIN_WORDS = 50

ROOT_FOLDER = Path(__file__).resolve().parents[2]
SPEECHES_FILE = ROOT_FOLDER / "data" / "processed" / "debates_speeches.json"
CHUNKS_FILE = ROOT_FOLDER / "data" / "processed" / "debates_chunks.json"
QUALITY_FILE = ROOT_FOLDER / "results" / "outputs" / "debates_data_quality.csv"


def load_speeches():
    if not os.path.exists(SPEECHES_FILE):
        print(f"Error: {SPEECHES_FILE} not found. Run clean_debates.py first.")
        return []
    with open(SPEECHES_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def group_by_section(speeches):
    sections = {}
    for speech in speeches:
        section_id = speech["section_id"]
        if section_id not in sections:
            sections[section_id] = []
        sections[section_id].append(speech)
    return sections


def build_chunk(first_speech, words, speakers, chunk_no, cleaned_at):
    return {
        "_id": f"{first_speech['section_id']}#{chunk_no}",
        "section_id": first_speech["section_id"],
        "date": first_speech["date"],
        "house": first_speech["house"],
        "chamber": first_speech["chamber"],
        "title": first_speech["title"],
        "speakers": "; ".join(speakers),
        "text": " ".join(words),
        "chunk_no": chunk_no,
        "word_count": len(words),
        "cleaned_at": cleaned_at
    }


def chunk_section(section_speeches, cleaned_at):
    chunks = []
    words = []
    speakers = []
    first_speech = section_speeches[0]

    for speech in section_speeches:
        for word in speech["text"].split():
            words.append(word)
            if speech["speaker"] and speech["speaker"] not in speakers:
                speakers.append(speech["speaker"])

            if len(words) == CHUNK_WORDS:
                chunk_no = len(chunks) + 1
                chunks.append(build_chunk(first_speech, words, speakers, chunk_no, cleaned_at))
                words = []
                speakers = []

    if len(words) > 0:
        if len(words) < MIN_WORDS and len(chunks) > 0:
            last_chunk = chunks[-1]
            last_chunk["text"] = last_chunk["text"] + " " + " ".join(words)
            last_chunk["word_count"] = last_chunk["word_count"] + len(words)
        else:
            new_chunk = build_chunk(first_speech, words, speakers, len(chunks) + 1, cleaned_at)
            chunks.append(new_chunk)
    return chunks


def make_chunks(speeches):
    cleaned_at = datetime.now(timezone.utc).isoformat()
    sections = group_by_section(speeches)

    all_chunks = []
    for section_id in sections:
        all_chunks.extend(chunk_section(sections[section_id], cleaned_at))
    return all_chunks


def save_chunks(chunks):
    os.makedirs(CHUNKS_FILE.parent, exist_ok=True)
    with open(CHUNKS_FILE, "w", encoding="utf-8") as file:
        json.dump(chunks, file, indent=4, ensure_ascii=False)
    print(f"Saved {len(chunks)} chunks to {CHUNKS_FILE}")


def add_to_quality_report(speech_count, chunk_count):
    os.makedirs(QUALITY_FILE.parent, exist_ok=True)
    with open(QUALITY_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        row = ["chunking", speech_count, chunk_count, f"chunks of up to {CHUNK_WORDS} words"]
        writer.writerow(row)


def main():
    speeches = load_speeches()
    if len(speeches) == 0:
        return
    print(f"Loaded {len(speeches)} clean speeches")

    chunks = make_chunks(speeches)
    print(f"{len(speeches)} speeches -> {len(chunks)} chunks of up to {CHUNK_WORDS} words")

    save_chunks(chunks)
    add_to_quality_report(len(speeches), len(chunks))


if __name__ == "__main__":
    main()
