
"""Small helpers shared by several scripts."""
from datetime import date
import logging
import time

import requests

from src.utils import config
import re
import html


logger = logging.getLogger(__name__)
RETRY_STATUS = {429, 500, 502, 503, 504}


class ApiError(Exception):
    """Raised when the API still fails after all retries."""


def get_with_retry(session, url, params=None, max_retries=None, timeout=None, pause=1.0):
    """
    GET a URL, retrying on timeouts, lost connections and temporary server errors
    (429/5xx). The wait doubles after each failure. Other 4xx errors fail at once.
    """
    max_retries = config.MAX_RETRIES if max_retries is None else max_retries
    timeout = config.REQUEST_TIMEOUT if timeout is None else timeout
    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            response = session.get(url, params=params, timeout=timeout)
            if response.status_code in RETRY_STATUS:
                last_error = f"HTTP {response.status_code}"
            else:
                response.raise_for_status()
                return response
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_error = repr(exc)
        except requests.HTTPError as exc:
            raise ApiError(f"Request failed for {url}: {exc}") from exc
        wait = pause * (2 ** (attempt - 1))
        logger.warning("Attempt %d/%d failed for %s (%s). Waiting %.1fs", attempt, max_retries, url, last_error, wait)
        time.sleep(wait)
    raise ApiError(f"Giving up on {url} after {max_retries} attempts: {last_error}")


def month_ranges(start, end):
    """[(first_day, last_day), ...] for every calendar month between start and end (YYYY-MM-DD)."""
    y, m = int(start[:4]), int(start[5:7])
    out = []
    while (y, m) <= (int(end[:4]), int(end[5:7])):
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        last = date.fromordinal(date(ny, nm, 1).toordinal() - 1).isoformat()
        out.append((max(f"{y:04d}-{m:02d}-01", start), min(last, end)))
        y, m = ny, nm
    return out


def is_missing(value):
    """True if a text value is missing, not text, or only whitespace."""
    return not isinstance(value, str) or not value.strip()


def remove_html(text):
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = " ".join(text.split())

    return text