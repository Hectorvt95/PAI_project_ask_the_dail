"""
Cleaning steps for the debates. Each step takes the speeches table and returns
(cleaned table, number of rows affected), so the notebook can show every step.

Run the whole cleaning without the notebook:
    python -m src.preprocessing.clean_debates
"""
import html
import re
import unicodedata

import pandas as pd

from src.utils import config
from src.utils.helpers import is_missing

TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")
CHAIR_LABELS = ["An Ceann Comhairle", "An Leas-Cheann Comhairle", "An Cathaoirleach",
                "An Leas-Chathaoirleach", "An Cathaoirleach Gníomhach", "Acting Chairperson"]


def normalise_text(text):
    """Repair wrong encoding (DÃ¡il -> Dáil), remove HTML, use NFC and tidy spaces. Case is kept."""
    if is_missing(text):
        return ""
    if "Ã" in text or "â€" in text:          # typical signs of UTF-8 read as Windows-1252
        try:
            text = text.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    text = html.unescape(TAG_RE.sub(" ", text))
    text = unicodedata.normalize("NFC", text).replace(" ", " ").replace("​", "")
    return SPACE_RE.sub(" ", text).strip()


def strip_speaker_label(text, speaker):
    """Remove a speaker label at the start ("Deputy X ...", "An Cathaoirleach ...")."""
    labels = list(CHAIR_LABELS)
    if speaker:
        labels += [f"Deputy {speaker}", f"Senator {speaker}", speaker]
    for label in sorted(labels, key=len, reverse=True):     # longest first
        if text.startswith(label + " "):
            return text[len(label) + 1:].lstrip(" :.-")
    return text


def remove_missing_text(speeches):
    missing = speeches["text"].map(is_missing)
    return speeches[~missing].copy(), int(missing.sum())


def normalise_speeches(speeches):
    original = speeches["text"].copy()
    out = speeches.copy()
    out["text"] = [strip_speaker_label(normalise_text(t), s) for t, s in zip(out["text"], out["speaker"])]
    return out, int((original != out["text"]).sum())


def remove_short_speeches(speeches, min_words=None):
    min_words = min_words or config.MIN_WORDS
    out = speeches.copy()
    out["words"] = out["text"].str.split().str.len()
    short = out["words"] < min_words
    return out[~short].copy(), int(short.sum())


def standardise_dates(speeches, start=None, end=None):
    """Dates to YYYY-MM-DD; drop rows whose date is invalid or outside the window."""
    start, end = start or config.WINDOW_START, end or config.window_end()
    parsed = pd.to_datetime(speeches["date"], errors="coerce")
    bad = parsed.isna() | (parsed < pd.Timestamp(start)) | (parsed > pd.Timestamp(end))
    out = speeches.copy()
    out["date"] = parsed.dt.strftime("%Y-%m-%d")
    return out[~bad].copy(), int(bad.sum())


def remove_duplicate_speeches(speeches):
    key = (speeches["section_uri"].astype(str) + "|" + speeches["speaker"].astype(str)
           + "|" + speeches["text"].str.lower())
    dupes = key.duplicated()
    return speeches[~dupes].copy(), int(dupes.sum())


def run_cleaning(raw_days):
    """All steps in order. Returns (clean chunks DataFrame, data-quality rows)."""
    from src.preprocessing.transform_debates import chunk_sections, flatten_speeches

    quality = []
    speeches, _ = flatten_speeches(raw_days)
    quality.append(("flatten", len(raw_days), len(speeches), "sitting days -> one row per speech"))
    for name, step, reason in [
        ("missing text", remove_missing_text, "no text to search"),
        ("normalise text", normalise_speeches, "texts tidied (count unchanged)"),
        ("short interjections", remove_short_speeches, f"fewer than {config.MIN_WORDS} words"),
        ("dates", standardise_dates, "invalid or outside the window"),
        ("duplicates", remove_duplicate_speeches, "same speaker, section and text"),
    ]:
        before = len(speeches)
        speeches, affected = step(speeches)
        quality.append((name, before, len(speeches), f"{affected:,} {reason}"))
    chunks = chunk_sections(speeches)
    quality.append(("chunking", len(speeches), len(chunks), f"chunks of up to {config.CHUNK_WORDS} words"))
    report = pd.DataFrame(quality, columns=["step", "records_before", "records_after", "reason"])
    return chunks, report


def main():
    from src.storage.store_debates_mongo import get_db, save_clean_debates

    db = get_db()
    raw_days = list(db.raw_debates.find(
        {"record.date": {"$gte": config.WINDOW_START, "$lte": config.window_end()}},
        {"record": 1, "xml_sections": 1}))
    chunks, report = run_cleaning(raw_days)
    config.OUTPUTS.mkdir(parents=True, exist_ok=True)
    report.to_csv(config.OUTPUTS / "debates_data_quality.csv", index=False)
    print(report.to_string(index=False))
    print("clean_debates saved:", save_clean_debates(db, chunks.drop(columns=["words"]).to_dict("records")))


if __name__ == "__main__":
    main()
