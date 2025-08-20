import os
import pickle
import logging
from typing import Dict, Tuple, Union, Any

CacheType = Dict[Tuple[int, int, int], Union[Dict[str, Any], str]]

CACHE_FILE = "cache.pkl"

def load_cache() -> CacheType:
    try:
        if os.path.exists(CACHE_FILE) and os.path.getsize(CACHE_FILE) > 0:
            with open(CACHE_FILE, 'rb') as f:
                return pickle.load(f)
        else:
            logging.info("Cache file is empty or does not exist. Starting with a new cache.")
    except (EOFError, pickle.PickleError) as e:
        logging.error(f"Cache file is corrupted. Starting with a new cache. Error: {e}")
    except Exception as e:
        logging.error(f"An error occurred while loading the cache: {e}")
    return {}

def save_cache(cache: CacheType) -> None:
    temp_file = CACHE_FILE + ".tmp"
    try:
        with open(temp_file, 'wb') as f:
            pickle.dump(cache, f)
        os.replace(temp_file, CACHE_FILE)
    except Exception as e:
        logging.error(f"Failed to save cache: {e}")
        if os.path.exists(temp_file):
            os.remove(temp_file)
