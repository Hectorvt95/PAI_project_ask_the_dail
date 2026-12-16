import pytest
import requests

from src.ingestion import ingestion
from src.preprocessing import preprocessing
from src.utils.exceptions import QueryValidationError
from src.utils.validations import validate_query


# Test 5: an empty search query gives a clear validation error
def test_empty_query_is_rejected():
    with pytest.raises(QueryValidationError):
        validate_query("   ")


# Test 6: bad dates are rejected and good dates pass
def test_is_valid_date():
    assert preprocessing.is_valid_date("2025-01-31") == True
    assert preprocessing.is_valid_date("2025-13-45") == False
    assert preprocessing.is_valid_date(None) == False


# Test 12: if MongoDB cannot be reached, a clear error is printed instead of a crash
def test_database_unavailable(monkeypatch, capsys):
    monkeypatch.setattr(preprocessing, "DEBATES_MONGO_URI", "mongodb://127.0.0.1:1/")

    sections = preprocessing.read_raw_sections()

    assert sections == []
    assert "cannot reach MongoDB" in capsys.readouterr().out


# Test 13: if the API request fails, it is tried again and then reported
def test_api_request_fails(monkeypatch, capsys):
    def broken_request(*args, **kwargs):
        raise requests.exceptions.ConnectionError("no connection")

    monkeypatch.setattr(ingestion.requests, "get", broken_request)
    monkeypatch.setattr(ingestion.time, "sleep", lambda seconds: None)

    data = ingestion.fetch_debates_page(0)

    assert data is None
    assert "attempt 2" in capsys.readouterr().out
