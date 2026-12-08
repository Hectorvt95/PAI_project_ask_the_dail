"""
Transform the nested debate records into flat tables.

* text_source():      where a day's speech text comes from (API JSON, XML or none)
* flatten_speeches(): sitting days -> one row per speech
* chunk_sections():   speeches -> ~200-word chunks per debate section
"""
import re

import pandas as pd

from src.utils import config


def text_source(doc):
    sections = doc["record"].get("debateSections") or []
    if any((s.get("debateSection") or {}).get("text") for s in sections):
        return "API JSON"
    if doc.get("xml_sections"):
        return "XML"
    return "no text"


def sections_of(doc):
    """The day's sections with speeches: from the API record, else from the XML."""
    sections = doc["record"].get("debateSections") or []
    if any((s.get("debateSection") or {}).get("text") for s in sections):
        return sections
    return doc.get("xml_sections") or []


def days_table(raw_days):
    """One row per sitting day: id, date, House, number of sections, text source."""
    days = pd.DataFrame([{
        "day_id": d["_id"],
        "date": d["record"].get("date"),
        "house": (d["record"].get("chamber") or {}).get("showAs")
                 or (d["record"].get("house") or {}).get("showAs"),
        "sections_listed": len(d["record"].get("debateSections") or []),
        "text_source": text_source(d),
    } for d in raw_days])
    days["month"] = days["date"].str[:7]
    return days


def flatten_speeches(raw_days):
    """
    Sitting days -> one row per speech. Headings and summaries in a section's
    text list are not speeches and are left out. Returns (DataFrame, number left out).
    """
    rows, non_speech = [], 0
    for doc in raw_days:
        day = doc["record"]
        house = (day.get("chamber") or {}).get("showAs") or (day.get("house") or {}).get("showAs")
        source = text_source(doc)
        for item in sections_of(doc):
            sec = item.get("debateSection") or {}
            parent = (sec.get("parentDebateSection") or {}).get("showAs")
            for position, t in enumerate(sec.get("text") or []):
                if t.get("textType") != "speech":
                    non_speech += 1
                    continue
                speaker = t.get("speaker") or {}
                rows.append({
                    "day_id": doc["_id"], "date": day.get("date"), "house": house,
                    "text_source": source, "section_uri": sec.get("uri"),
                    "section_title": sec.get("showAs"), "parent_title": parent,
                    "position": position, "speaker": speaker.get("showAs"),
                    "member_code": speaker.get("memberCode"), "text": t.get("text"),
                })
    return pd.DataFrame(rows), non_speech


def chunk_words(sentences, max_words):
    """Group sentences into lists of at most max_words words (a too-long sentence is cut)."""
    chunks, current = [], []
    for sentence in sentences:
        words = sentence.split()
        while len(words) > max_words:
            if current:
                chunks.append(current)
                current = []
            chunks.append(words[:max_words])
            words = words[max_words:]
        if len(current) + len(words) > max_words:
            chunks.append(current)
            current = []
        current.extend(words)
    if current:
        chunks.append(current)
    return chunks


def chunk_sections(speeches, max_words=None):
    """
    Join each section's speeches in order and split them into chunks of at most
    max_words words. Each chunk names only the speakers who speak in it.
    """
    max_words = max_words or config.CHUNK_WORDS
    records = []
    for section_uri, group in speeches.sort_values("position").groupby("section_uri", sort=False):
        spans, position, sentences = [], 0, []
        for row in group.itertuples():
            n = len(row.text.split())
            spans.append((position, position + n, row.speaker))
            position += n
            sentences += re.split(r"(?<=[.!?])\s+", row.text)
        first, start = group.iloc[0], 0
        for n, words in enumerate(chunk_words(sentences, max_words), start=1):
            end = start + len(words)
            speakers = list(dict.fromkeys(s for a, b, s in spans if s and a < end and b > start))
            records.append({
                "_id": f"{section_uri}#chunk{n}", "source": "debates", "date": first["date"],
                "house": first["house"], "title": first["section_title"],
                "parent_title": first["parent_title"], "member": "; ".join(speakers),
                "text": " ".join(words), "words": len(words), "chunk_no": n,
                "section_uri": section_uri, "url": section_uri, "text_source": first["text_source"],
            })
            start = end
    return pd.DataFrame(records)
