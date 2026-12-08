"""
Ingest from XML: fill in the speech text for debate days whose API record has none.

For about a third of the sitting days in the window, the debates API lists the
sections and speakers but no speech text. The full text is always in the day's
Akoma Ntoso XML file (record.formats.xml.uri). This script downloads that XML
for those days only, and stores the speeches in the SAME shape as the API's
debateSections, in a field `xml_sections` of the raw_debates document, so the
cleaning step can treat both sources alike.

Re-running is safe: days that already have text (from the API or the XML)
are skipped.

Usage (from the repository root):
    python -m src.ingestion.fetch_xml_debates
"""
import argparse
from datetime import date, datetime, timezone
import re
import time
import xml.etree.ElementTree as ET

import requests

from src.utils import config
from src.utils.helpers import ApiError, get_with_retry

SPACE_RE = re.compile(r"\s+")
HAS_API_TEXT = "record.debateSections.debateSection.text.0"


def _local(tag):
    return tag.split("}")[-1]


def _text(element):
    return SPACE_RE.sub(" ", "".join(element.itertext())).strip()


def parse_day_xml(xml_text, day_uri):
    """
    One debate day's XML -> a list shaped like the API's debateSections:
    [{"debateSection": {"uri", "showAs", "debateSectionId", "parentDebateSection",
                        "text": [{"textType": "speech", "text", "speaker": {...}}]}}]
    Only sections with at least one speech are returned.
    """
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    persons = {}
    for el in root.iter():
        if _local(el.tag) == "TLCPerson":
            href = el.get("href") or ""
            persons[el.get("eId")] = {
                "showAs": el.get("showAs") or "",
                "memberCode": href.rstrip("/").split("/")[-1] if "/member/id/" in href else None,
            }

    parent_of = {child: parent for parent in root.iter() for child in parent}
    base = day_uri.rsplit("/", 1)[0] if day_uri else ""          # .../debate/main -> .../debate
    sections = []
    for sec in root.iter():
        if _local(sec.tag) != "debateSection":
            continue
        heading = next((_text(c) for c in sec if _local(c.tag) == "heading"), "")
        parent = parent_of.get(sec)
        parent_heading = ""
        if parent is not None and _local(parent.tag) == "debateSection":
            parent_heading = next((_text(c) for c in parent if _local(c.tag) == "heading"), "")

        speeches = []
        for sp in sec:                                            # direct children only
            if _local(sp.tag) != "speech":
                continue
            ref = (sp.get("by") or "").lstrip("#")
            person = persons.get(ref, {})
            from_text = next((_text(c) for c in sp if _local(c.tag) == "from"), "")
            words = " ".join(_text(c) for c in sp if _local(c.tag) == "p").strip()
            if not words:
                continue
            speeches.append({
                "textType": "speech",
                "text": words,
                "speaker": {"showAs": person.get("showAs") or from_text,
                            "memberCode": person.get("memberCode"),
                            "role": (sp.get("as") or "").lstrip("#").replace("_", " ") or None},
            })
        if speeches:
            eid = sec.get("eId")
            sections.append({"debateSection": {
                "uri": f"{base}/{eid}" if base and eid else None,
                "debateSectionId": eid,
                "showAs": heading,
                "parentDebateSection": {"showAs": parent_heading} if parent_heading else None,
                "text": speeches,
            }})
    return sections


def fill_missing_text(db, start=None, end=None, session=None):
    start = start or config.WINDOW_START
    end = end or config.window_end()
    session = session or requests.Session()
    session.headers.update({"User-Agent": "AskTheDail-student-project (NCI H9PAI)"})

    query = {"record.date": {"$gte": start, "$lte": end},
             HAS_API_TEXT: {"$exists": False}, "xml_sections": {"$exists": False}}
    todo = list(db.raw_debates.find(query, {"record.uri": 1, "record.formats": 1, "record.date": 1}))
    counts = {"days_to_fill": len(todo), "filled": 0, "no_xml_link": 0, "no_speeches_in_xml": 0,
              "failed": 0}
    print(f"{len(todo)} debate days in {start}..{end} have no speech text in the API record")

    for i, doc in enumerate(todo, start=1):
        record = doc.get("record") or {}
        uri = ((record.get("formats") or {}).get("xml") or {}).get("uri")
        if not uri:
            counts["no_xml_link"] += 1
            continue
        try:
            response = get_with_retry(session, uri)
            response.encoding = "utf-8"
            sections = parse_day_xml(response.text, record.get("uri"))
        except (ApiError, ET.ParseError) as exc:
            print(f"  failed {record.get('date')}: {exc}")
            counts["failed"] += 1
            continue
        if not sections:
            counts["no_speeches_in_xml"] += 1
        db.raw_debates.update_one({"_id": doc["_id"]}, {"$set": {
            "xml_sections": sections, "xml_uri": uri,
            "xml_fetched_at": datetime.now(timezone.utc)}})
        counts["filled"] += 1
        if i % 10 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)} days processed")
        time.sleep(config.PAUSE_BETWEEN_REQUESTS)
    return counts


def main(argv=None):
    from src.storage.store_debates_mongo import get_db

    parser = argparse.ArgumentParser(description="Fill missing debate text from the day XML")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    args = parser.parse_args(argv)
    print("Finished:", fill_missing_text(get_db(), args.start, args.end))


if __name__ == "__main__":
    main()
