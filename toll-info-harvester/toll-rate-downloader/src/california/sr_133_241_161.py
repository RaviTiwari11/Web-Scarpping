from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import requests
import json
import csv
import numpy as np
import pandas as pd
from itertools import product, permutations
import httpx
import asyncio
import json
import pandas as pd
from tqdm import tqdm
import aiohttp
import re
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import combinations_to_dict, make_post_request, make_get_request
from utils.storage import *
from utils.common import make_async_post_request
import tenacity
import random
import pytz

# Get the current time in the Pacific Time Zone (California time)
california_timezone = pytz.timezone("America/Los_Angeles")
current_datetime = datetime.now(california_timezone)



day_of_week = current_datetime.strftime("%A")
day_of_week_numeric = int(current_datetime.strftime("%w"))




def extract_combinations():
    try:
        print('WORKING ON SR 133/241/161')
        print("Day of the Week:", day_of_week)
        if day_of_week_numeric != 6 and day_of_week_numeric != 0:
            storage = get_storage(Path(__file__))

            url = "https://secure.thetollroads.com/v1/mobile/payGo2?uniqueID=721c6972-4957-4866-b0a6-5a3c66502be1&timestamp=1698385846252&appVersion=en_an_3.5.7&action=loclist"

            response = make_get_request(url)
            loc_data = json.loads(response.text)

            data = {
                "loc_id": [],
                "loc_name": [],
                "toll_road": [],
                "road_name": [],
                "road_desc": [],
                "sort_order": [],
                "route_long": [],
                "long": [],
                "route_lat": [],
                "lat": [],
                "route_point_type": [],
            }

            for i in range(len(loc_data["info"])):
                for key in data.keys():
                    data[key].append(loc_data["info"][i].get(key, np.nan))

            loc_df = pd.DataFrame(data)
            loc_df.sort_values(by="loc_id", inplace=True)

            filename = f"plaza_sr_133_241_161.csv"

            fp = storage.get_csv_storage_path(filename)
            storage.write_csv(loc_df, filename)
            return fp
        else:
            pass

    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_combination_generator(loc_df):
    from_loc_ids = list(range(101, 118))
    from_loc_ids.append(236)
    from_loc_ids.append(238)
    from_loc_ids.append(240)
    to_loc_ids = list(range(101, 118))
    to_loc_ids.append(236)
    to_loc_ids.append(238)
    to_loc_ids.append(240)
    vehicle_classes = [2, 3, 5]

    element_list = loc_df["loc_id"].astype(int).to_list()
    element_keys = []
    key_iterable_dict = {
        "vehicle_classes": vehicle_classes,
        "from_loc_ids": from_loc_ids,
        "to_loc_ids": to_loc_ids,
    }  # Define your key-value pairs here
    keys, iterables = zip(*key_iterable_dict.items())

    op = combinations_to_dict(element_list, element_keys, keys, iterables)

    final = pd.DataFrame(op)

    return final


def get_rates(filename):
    try:
        if day_of_week_numeric != 6 and day_of_week_numeric != 0:
            storage = get_storage(Path(__file__))
            df = storage.read_csv(filename)
            comb_df = get_combination_generator(df)
            return rates_extractor(comb_df, storage, df)
        else:
            pass
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None


def get_random_rates(filename):
    try:
        if day_of_week_numeric != 6 and day_of_week_numeric != 0:
            storage = get_storage(Path(__file__))
            df = storage.read_csv(filename)
            comb_df = get_combination_generator(df)
            num_samples_to_select = round(0.05 * len(comb_df))
            random_indices = random.sample(range(len(comb_df)), num_samples_to_select)
            random_samples_df = comb_df.iloc[random_indices].reset_index(drop=True)
            return rates_extractor(random_samples_df, storage, df)
        else:
            pass
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None


def rates_extractor(comb_df, storage, df):
    data_keys = [
        "super_peak_rate",
        "peak_rate",
        "offpeak_rate",
        "weekend_rate",
        "fastrak_super_peak_rate",
        "fastrak_peak_rate",
        "fastrak_offpeak_rate",
        "fastrak_weekend_rate",
        "expressaccount_super_peak_rate",
        "expressaccount_peak_rate",
        "expressaccount_offpeak_rate",
        "expressaccount_weekend_rate",
        "ott_rate",
    ]

    url = "https://secure.thetollroads.com/v1/mobile/payGo2"
    headers = {
        "authority": "secure.thetollroads.com",
        "accept": "*/*",
        "accept-language": "en-GB,en-US;q=0.9,en;q=0.8",
        "content-type": "application/x-www-form-urlencoded",
        "origin": "https://thetollroads.com",
        "referer": "https://thetollroads.com/",
        "sec-ch-ua": '"Chromium";v="118", "Google Chrome";v="118", "Not=A?Brand";v="99"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "Cookie": "incap_ses_48_1798452=gDwqV8cTFUQg3vTR9oeqAP5ZO2UAAAAAtTqzIB8k454m+IztdTT8dw==; visid_incap_1798452=tL3b8l0uSUyCpK0qJm4Qp/tQO2UAAAAAQUIPAAAAAAAEhQE9KYFHoWj1NWGCyNM0",
    }

    data = {key: [] for key in data_keys}
    data.update(
        {
            "Vehicle_class": [],
            "from_loc_id": [],
            "to_loc_id": [],
        }
    )

    location_mapping = dict(zip(df["loc_id"], df["loc_name"]))

    async def process_combination(session, i, pbar):
        payload = f"uniqueId=&timestamp=&appVersion=&action=calcRates&dir_id=&from_loc_id={comb_df['from_loc_ids'][i]}&start_date=&to_loc_id={comb_df['to_loc_ids'][i]}&toll_road=1&vehicle_type={comb_df['vehicle_classes'][i]}"

        response_json = await make_async_post_request(
            session,
            response_type="json",
            payload=payload,
            headers=headers,
            URL=url,
            max_retries=3,
        )

        if response_json is not None:
            for key in data_keys:
                data[key].append(response_json.get(key, np.nan))
            data["Vehicle_class"].append(comb_df["vehicle_classes"][i])
            data["from_loc_id"].append(comb_df["from_loc_ids"][i])
            data["to_loc_id"].append(comb_df["to_loc_ids"][i])
        else:
            for key in data_keys:
                data[key].append(np.nan)
            data["Vehicle_class"].append(comb_df["vehicle_classes"][i])
            data["from_loc_id"].append(comb_df["from_loc_ids"][i])
            data["to_loc_id"].append(comb_df["to_loc_ids"][i])


        pbar.update(1)

    async def track_progress():
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=False),
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=200),
        ) as session:
            tasks = []

            with tqdm(total=len(comb_df), desc="Processing") as pbar:
                for i in range(len(comb_df)):
                    task = process_combination(session, i, pbar)
                    tasks.append(task)

                await asyncio.gather(*tasks)

    asyncio.run(track_progress())

    final_df = pd.DataFrame(data)

    def map_loc_name(loc_id, mapping):
        return mapping.get(loc_id, "N/A")

    # Apply the function to create new columns
    final_df["from_loc_name"] = final_df["from_loc_id"].apply(
        lambda x: map_loc_name(x, location_mapping)
    )
    final_df["to_loc_name"] = final_df["to_loc_id"].apply(
        lambda x: map_loc_name(x, location_mapping)
    )
    final_df.sort_values(by=["Vehicle_class", "from_loc_id", "to_loc_id"], inplace=True)

    filename = f"bronze_data_sr_133_241_161.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(final_df, filename)

    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_sr_133_241_161.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type=[
            "super_peak_rate",
            "peak_rate",
            "offpeak_rate",
            "weekend_rate",
            "fastrak_super_peak_rate",
            "fastrak_peak_rate",
            "fastrak_offpeak_rate",
            "fastrak_weekend_rate",
            "expressaccount_super_peak_rate",
            "expressaccount_peak_rate",
            "expressaccount_offpeak_rate",
            "expressaccount_weekend_rate",
            "ott_rate",
        ],
        vehicle_type="Vehicle_class",
        entry_col="from_loc_name",
        exit_col="to_loc_name",
        system_type="barrier",
    )

    dollar_columns = [
        col
        for col in df.columns
        if df[col].dtype == "object" and df[col].str.contains("\$").any()
    ]
    for col in dollar_columns:
        df[col] = df[col].str.replace("$", "", regex=False)
        df[col] = pd.to_numeric(df[col], errors="coerce")

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_sr_133_241_161.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_to_o_d_matrix(
        data_file=silver_data,
        entry_col="entry_name",
        exit_col="exit_name",
        vehicle_class_col="vehicle_type",
        pay_col="payment_type",
        rate_col="rates",
        system_type="barrier",
    )

    storage.write_csv(df, filename)


def transform(bronze_data):
    try:
        if day_of_week_numeric != 6 and day_of_week_numeric != 0:
            print("Tranforming bronze data to gold data...")
            silver_data = transform_to_silver_data(bronze_data)
            transform_to_gold_data(silver_data)
            print("O/D matrix created successfully..")
        else:
            pass
    except Exception as e:
        print(f"An error occurred in the transform function: {e}")


