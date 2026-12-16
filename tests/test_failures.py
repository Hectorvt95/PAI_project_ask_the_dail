import pytest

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
