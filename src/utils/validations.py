from ..utils.exceptions import QueryValidationError
import re 

def validate_query(query):

    if not isinstance(query, str):
        raise QueryValidationError("Please enter a question.")

    query = query.strip()

    patternAlphanumeric = r"[\w ¿?¡!.,'’-]+"
    patternOnlyNumbers = r"\d+"

    if not query:
        raise QueryValidationError("Please enter a question.")

    if len(query) < 5 or len(query) > 100:
        raise QueryValidationError("Please enter a question between 5 and 100 characters.")

    if not re.fullmatch(patternAlphanumeric, query):
        raise QueryValidationError("Some characters in your question are not supported. Please try rephrasing it.")

    if re.fullmatch(patternOnlyNumbers, query):
        raise QueryValidationError("Your question contains only numbers. Please add some words to help us understand your search.")
  