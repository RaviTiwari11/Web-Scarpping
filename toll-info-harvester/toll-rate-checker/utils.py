import random
import re
import time
from functools import wraps

from gspread.exceptions import APIError

from src.loggers import get_logger

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
logger = get_logger()


def clean_s3_key(s3_key):
    if not s3_key:
        return None

    pattern = r"^\(|\)$"

    # Remove the start and end brackets (if present)
    # cleaned_string = re.sub(pattern, "", s3_key)

    # Remove any non-alphanumeric characters
    cleaned_string = re.sub(r"[^a-zA-Z0-9 ]", " ", s3_key)

    # Replace multiple spaces with a single space
    cleaned_string = re.sub("\s+", " ", cleaned_string).strip()

    cleaned_string = re.sub("\s", "_", cleaned_string)
    cleaned_string = re.sub("-", "_", cleaned_string)

    return cleaned_string.lower()


def with_exponential_backoff(max_retries=5, base_delay=1):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except APIError as e:
                    last_exception = e
                    if e.response.status_code not in RETRYABLE_STATUS_CODES:
                        logger.error(f"Non-retryable APIError: {e}")
                        raise
                except Exception as e:
                    last_exception = e

                if attempt == max_retries - 1:
                    logger.error(f"Max retries exceeded: {last_exception}")
                    raise RuntimeError(
                        f"Max retries exceeded: {last_exception}"
                    ) from last_exception

                sleep_time = base_delay * (2**attempt) + random.uniform(0, 1)
                logger.warning(
                    f"Retrying in {sleep_time:.2f}s (attempt {attempt + 1}/{max_retries}) due to error: {last_exception}"
                )
                time.sleep(sleep_time)

        return wrapper

    return decorator
