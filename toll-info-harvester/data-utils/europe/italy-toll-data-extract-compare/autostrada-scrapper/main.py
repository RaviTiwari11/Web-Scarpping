'''
Script is used from extracting toll plaza rates from Italy official calculator.
'''

import aiohttp
import asyncio
import json
import pandas as pd
import os
import logging
from typing import List, Tuple, Dict, Any
from tqdm.asyncio import tqdm
from cache_utils import load_cache, save_cache
from data_utils import save_incremental_result, save_incremental_error, prepare_combinations, prepare_combinations_with_997
from datetime import datetime

# Configuration Constants
CSV_FILE_PATH = "toll_plazas/caselli.csv"
BASE_URL = "https://q2ntznmgzf.execute-api.eu-central-1.amazonaws.com/tolling"
HEADERS = {'Content-Type': 'application/json'}
OUTPUT_BASE_DIR = "data"
MAX_CONCURRENT_REQUESTS = 1000
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
TODAY_DATE = datetime.today().strftime('%Y-%m-%d')

# free proxies for Italy country added from webshare.io

PROXIES = [  
    'http://sxwggdro:i10ha7kybljt@188.74.210.21:6100',
    'http://sxwggdro:i10ha7kybljt@188.74.183.10:8279',
    'http://sxwggdro:i10ha7kybljt@188.74.210.207:6286'
]

# Option to use proxy or not
USE_PROXY = True

# Hardcoded c_ret: plaza count values are [35:9, 1:452, 9:7, 5:2, 34:4, 36:1, 25:2, 8:7, 12:5, 15:10, 6:15, 24:2, 30:8, 28:14]
# C_RET_VALUES = [35, 9, 5, 34, 36, 25, 8, 12, 15, 6, 24, 30, 28]
C_RET_VALUES = [1]

# Logging Configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("debug.log"),
        logging.StreamHandler()
    ]
)

async def fetch(session: aiohttp.ClientSession, proxy: str, payload: str, c_stz_ini: int, c_stz_fin: int, c_ret: int,
                cache: Dict[Tuple[int, int, int], Any], semaphore: asyncio.Semaphore, output_file: str, error_file: str,
                result_headers: List[str], error_headers: List[str], request_count: List[int]) -> None:
    key = (c_stz_ini, c_stz_fin, c_ret)
    if key in cache:
        return

    retries = 0
    while retries < MAX_RETRIES:
        async with semaphore:
            try:
                async with session.post(BASE_URL, data=payload, headers=HEADERS, timeout=REQUEST_TIMEOUT, proxy=proxy) as response:
                    request_count[0] += 1
                    if request_count[0] % 1000 == 0:
                        logging.info(f"Sleeping for 60 seconds after {request_count[0]} requests.")
                        await asyncio.sleep(60)
                    if response.status == 200:
                        response_data = await response.json()
                        cache[key] = response_data
                        save_cache(cache)
                        result_entry = {"start_c_stz": c_stz_ini, "end_c_stz": c_stz_fin}
                        for header in result_headers[2:]:
                            result_entry[header] = None
                        if response_data.get("results"):
                            for result in response_data["results"]:
                                for cost in result.get("costiPedaggio", []):
                                    result_entry[f"{cost['tDesCla']}_euro"] = cost["euro"]
                                    result_entry[f"{cost['tDesCla']}_km"] = cost["km"]
                        save_incremental_result(result_entry, output_file, result_headers)
                        return
                    else:
                        error_entry = {
                            "start_c_stz": c_stz_ini,
                            "end_c_stz": c_stz_fin,
                            "status_code": response.status,
                            "response_text": await response.text()
                        }
                        save_incremental_error(error_entry, error_file, error_headers)
                        return
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                retries += 1
                await asyncio.sleep(min(2 ** retries, 60))  # Exponential backoff up to 1 minute
                logging.warning(f"Request failed for {c_stz_ini}-{c_stz_fin}. Retrying {retries}/{MAX_RETRIES}...")

    error_entry = {
        "start_c_stz": c_stz_ini,
        "end_c_stz": c_stz_fin,
        "status_code": "TimeoutError",
        "response_text": "Request timed out after retries"
    }
    save_incremental_error(error_entry, error_file, error_headers)

async def process_combinations(all_combinations: List[Tuple[int, int]], c_ret: int, cache: Dict[Tuple[int, int, int], Any],
                               semaphore: asyncio.Semaphore, output_file: str, error_file: str,
                               result_headers: List[str], error_headers: List[str], description: str) -> None:
    request_count = [0]  # List to hold the count of requests
    if USE_PROXY:
        proxy_index = 0
        while proxy_index < len(PROXIES):
            proxy = PROXIES[proxy_index]
            async with aiohttp.ClientSession() as session:
                tasks = [
                    fetch(
                        session,
                        proxy,
                        json.dumps({"cStzIni": int(c_stz_ini), "cStzFin": int(c_stz_fin), "cRet": int(c_ret)}),
                        c_stz_ini,
                        c_stz_fin,
                        c_ret,
                        cache,
                        semaphore,
                        output_file,
                        error_file,
                        result_headers,
                        error_headers,
                        request_count
                    ) for c_stz_ini, c_stz_fin in all_combinations
                ]
                try:
                    await tqdm.gather(*tasks, desc=f"Processing c_ret={c_ret} {description} with proxy {proxy}")
                    break  # Exit loop if successful
                except aiohttp.ClientError as e:
                    logging.error(f"Proxy {proxy} failed. Error: {e}")
                    proxy_index += 1
                    if proxy_index >= len(PROXIES):
                        logging.error("All proxies failed. Exiting.")
                        break
                    await asyncio.sleep(5)  # Small delay before switching proxy
    else:
        async with aiohttp.ClientSession() as session:
            tasks = [
                fetch(
                    session,
                    None,
                    json.dumps({"cStzIni": int(c_stz_ini), "cStzFin": int(c_stz_fin), "cRet": int(c_ret)}),
                    c_stz_ini,
                    c_stz_fin,
                    c_ret,
                    cache,
                    semaphore,
                    output_file,
                    error_file,
                    result_headers,
                    error_headers,
                    request_count
                ) for c_stz_ini, c_stz_fin in all_combinations
            ]
            await tqdm.gather(*tasks, desc=f"Processing c_ret={c_ret} {description} without proxy")

def process_c_ret_value(c_ret: int, data: pd.DataFrame, cache: Dict[Tuple[int, int, int], Any]) -> None:
    logging.info(f"Processing c_ret: {c_ret}")
    filtered_data = data[data['c_ret'] == c_ret]
    c_stz_values = filtered_data['c_stz'].unique()

    all_combinations = prepare_combinations(c_stz_values)
    all_combinations_with_997 = prepare_combinations_with_997(c_stz_values)

    output_dir = os.path.join(OUTPUT_BASE_DIR, TODAY_DATE, f"c_ret_{c_ret}")
    os.makedirs(output_dir, exist_ok=True)

    output_file = os.path.join(output_dir, f"results_c_ret_{c_ret}.csv")
    error_file = os.path.join(output_dir, f"errors_c_ret_{c_ret}.csv")
    barrier_output_file = os.path.join(output_dir, f"cret_{c_ret}_barrier.csv")
    barrier_error_file = os.path.join(output_dir, f"errors_cret_{c_ret}_barrier.csv")

    result_headers = ["start_c_stz", "end_c_stz", "A_euro", "A_km", "B_euro", "B_km", "3_euro", "3_km", "4_euro", "4_km", "5_euro", "5_km"]
    error_headers = ["start_c_stz", "end_c_stz", "status_code", "response_text"]

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    asyncio.run(process_combinations(all_combinations, c_ret, cache, semaphore, output_file, error_file, result_headers, error_headers, "regular"))
    asyncio.run(process_combinations(all_combinations_with_997, c_ret, cache, semaphore, barrier_output_file, barrier_error_file, result_headers, error_headers, "with 997"))

    logging.info(f"Data has been saved to {output_file}")
    logging.info(f"Barrier data has been saved to {barrier_output_file}")
    logging.info(f"Errors have been saved to {error_file}")
    logging.info(f"Barrier errors have been saved to {barrier_error_file}")

def main() -> None:
    data = pd.read_csv(CSV_FILE_PATH)

    cache = load_cache()

    for c_ret in C_RET_VALUES:
        process_c_ret_value(c_ret, data, cache)

if __name__ == "__main__":
    main()
