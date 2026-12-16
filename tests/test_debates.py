from src.preprocessing import clean_debates
from src.preprocessing import transform_debates


# Test 1: duplicate speeches are removed, ignoring case but keeping different speakers
def test_remove_duplicates():
    speeches = [
        {"section_id": "s1", "speaker": "Mary", "text": "Rents are too high"},
        {"section_id": "s1", "speaker": "Mary", "text": "rents are too high"},
        {"section_id": "s1", "speaker": "John", "text": "Rents are too high"}
    ]

    kept, removed = clean_debates.remove_duplicates(speeches)

    assert len(kept) == 2
    assert removed == 1


# Test 2: speeches under 8 words are removed and word counts are added
def test_remove_short_speeches():
    speeches = [
        {"text": "Hear, hear."},
        {"text": "The cost of rent in Dublin has risen again this year"}
    ]

    kept, removed = clean_debates.remove_short_speeches(speeches)

    assert len(kept) == 1
    assert removed == 1
    assert kept[0]["word_count"] == 11


# Helper: builds one fake speech with a given number of words
def make_speech(word_total):
    return {
        "section_id": "s1",
        "date": "2025-01-01",
        "house": "dail",
        "chamber": "Dáil",
        "title": "Housing",
        "speaker": "Mary",
        "text": " ".join(["word"] * word_total)
    }


# Test 3: long text is split into 200-word chunks
def test_chunk_section_splits_long_text():
    chunks = transform_debates.chunk_section([make_speech(250)], "now")

    assert len(chunks) == 2
    assert chunks[0]["word_count"] == 200
    assert chunks[1]["word_count"] == 50


# Test 4: a leftover under 50 words is joined onto the chunk before
def test_chunk_section_merges_tiny_leftover():
    chunks = transform_debates.chunk_section([make_speech(210)], "now")

    assert len(chunks) == 1
    assert chunks[0]["word_count"] == 210
