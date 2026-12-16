import pandas as pd

from src.preprocessing import preprocessing
from src.utils.helpers import remove_html


# Test 10: question cleaning removes numbers, trailing ids and line breaks, and drops empty answers
def test_clean_answers():
    df = pd.DataFrame({
        "question_text": ["1. What is the plan for housing? [1234/25]", "2. Another question"],
        "answer_text": ["The plan\n\t\tis ready.", "   "]
    })

    cleaned = preprocessing.clean_answers(df)

    assert len(cleaned) == 1
    assert cleaned.iloc[0]["question_text"] == "What is the plan for housing?"
    assert cleaned.iloc[0]["answer_text"] == "The plan is ready."


# Test 11: bill titles are cleaned of HTML tags and codes
def test_remove_html():
    title = "<p>Rent &amp; Housing   Bill</p>"

    assert remove_html(title) == "Rent & Housing Bill"
