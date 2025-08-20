from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import requests
import json
import csv
import pandas as pd
from itertools import product, permutations
import httpx
import asyncio
import json
import pandas as pd
from tqdm import tqdm
import aiohttp
import random
import numpy as np
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import combinations_to_dict, make_post_request
from utils.storage import *
from utils.common import make_async_post_request

current_time = datetime.now().strftime("%Y-%m-%d")

region_id = "2"
facility_id = "SNC"

region_name = "SOUTH FLORIDA"
facility_name = "Snapper Creek Expressway (FL 878)"



def extract_combinations():
    try:
        print('WORKING ON SNAPPER CREEK EXPRESSWAY FL 878')
        storage = get_storage(Path(__file__))
        global region_id, region_name, facility_id, facility_name
   
        url = "https://ftecloudprod01.com/getSelectOriginExit"

        payload = json.dumps({"region": region_id, "facility": facility_id})
       
        headers = {
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
        'Content-Type': 'application/json',
        'Origin': 'https://floridasturnpike.com',
        'Referer': 'https://floridasturnpike.com/',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'cross-site',
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
        'sec-ch-ua': '"Chromium";v="118", "Google Chrome";v="118", "Not=A?Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"'
        }

        response = make_post_request(url, headers=headers, payload=payload)

        data = json.loads(response.text)
        origin_exit_df = pd.DataFrame(data["selectexits"])

        filename = f"plazas_snapper_creek_expressway_fl_878.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(origin_exit_df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_combination_generator(df):
    print("Generating combinations, please wait....")
    global region_id, region_name, facility_id, facility_name

    temp_df = pd.DataFrame()

    for i in range(len(df)):
        # destination
        url = "https://ftecloudprod01.com/getSelectDestinationExit"
        if df["id"][i] == "SNC2":
            continue
        payload = json.dumps(
            {
                "region": region_id,
                "facility": facility_id,
                "exit": f"{df['id'][i]}",
                "destinationRegion": region_id,
                "destinationfacility": facility_id,
            }
        )
       
        headers = {
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
        'Content-Type': 'application/json',
        'Origin': 'https://floridasturnpike.com',
        'Referer': 'https://floridasturnpike.com/',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'cross-site',
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
        'sec-ch-ua': '"Chromium";v="118", "Google Chrome";v="118", "Not=A?Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"'
        }

        response = make_post_request(url, headers=headers, payload=payload)

        data = json.loads(response.text)

        if data != {}:
            dest_exit_df = pd.DataFrame(data["selectexits"])

            origin_exit = [df["id"][i]]
            dest_exit = dest_exit_df["id"]
            vehicle_classes = [2, 3, 4, 5, 6, 7, 8]
            payment_classes = ["sp"]

            element_list = []
            element_keys = []
            key_iterable_dict = {
                "origin_exit": origin_exit,
                "dest_exit": dest_exit,
                "vehicle_classes": vehicle_classes,
                "payment_classes": payment_classes,
            }

            keys, iterables = zip(*key_iterable_dict.items())

            op = list(combinations_to_dict(element_list, element_keys, keys, iterables))
            final_df = pd.DataFrame(op)

            origin_exit_name_dict = df.set_index("id")["name"].to_dict()

            final_df["origin_exit_name"] = final_df["origin_exit"].map(
                origin_exit_name_dict
            )

            dest_exit_name_dict = dest_exit_df.set_index("id")["name"].to_dict()

            final_df["dest_exit_name"] = final_df["dest_exit"].map(dest_exit_name_dict)

            temp_df = pd.concat([temp_df, final_df], ignore_index=True)

        else:
            return None

    return temp_df


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        final = get_combination_generator(df)
        return rates_extractor(final, storage)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None


def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        final = get_combination_generator(df)

        num_samples_to_select = round(0.05 * len(final))
        random_indices = random.sample(range(len(final)), num_samples_to_select)
        random_samples_df = final.iloc[random_indices].reset_index(drop=True)
        return rates_extractor(random_samples_df, storage)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None

def rates_extractor(final, storage):
    global region_id, region_name, facility_id, facility_name

    final["sp"] = None
    final["cash"] = None

    url = "https://ftecloudprod01.com/getTollRoutesById"
    headers = {
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
    'Connection': 'keep-alive',
    'Content-Type': 'application/json',
    'Origin': 'https://floridasturnpike.com',
    'Referer': 'https://floridasturnpike.com/',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'cross-site',
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
    'sec-ch-ua': '"Chromium";v="118", "Google Chrome";v="118", "Not=A?Brand";v="99"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"macOS"'
    }

    async def process_combination(session, i, pbar):
        payload = json.dumps(
            {
                "source": {
                    "region": region_name,
                    "facility": facility_name,
                    "exit": f"{final['origin_exit_name'][i]}",
                    "regionId": region_id,
                    "facilityId": facility_id,
                    "exitId": f"{final['origin_exit'][i]}",
                },
                "destination": {
                    "region": region_name,
                    "facility": facility_name,
                    "exit": f"{final['dest_exit_name'][i]}",
                    "regionId": region_id,
                    "facilityId": facility_id,
                    "exitId": f"{final['dest_exit'][i]}",
                },
                "axlecount": f"{final['vehicle_classes'][i]}",
                "paymentMethod": f"{final['payment_classes'][i]}",
            }
        )

        response_json = await make_async_post_request(
            session,url,response_type='json', headers=headers, payload=payload, max_retries=5
        )

        if response_json is not None:
            final.loc[i, "sp"] = response_json["results"][0]["tollAmounts"]["sp"]
            final.loc[i, "cash"] = response_json["results"][0]["tollAmounts"]["cash"]
        else:
            final.loc[i, "sp"] = np.nan
            final.loc[i, "cash"] = np.nan

        pbar.update(1)
        

    async def track_progress():
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=False),
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=200),
        ) as session:
            tasks = []

            with tqdm(total=len(final), desc="Processing") as pbar:
                for i in range(len(final)):
                    task = process_combination(session, i, pbar)
                    tasks.append(task)

                await asyncio.gather(*tasks)


    asyncio.run(track_progress())
   


    filename = f"bronze_data_snapper_creek_expressway_fl_878.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(final, filename)

    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_snapper_creek_expressway_fl_878.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type=["sp", "cash"],
        vehicle_type="vehicle_classes",
        entry_col="origin_exit_name",
        exit_col="dest_exit_name",
        system_type="barrier",
    )

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_snapper_creek_expressway_fl_878.csv"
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
        print("Tranforming bronze data to gold data...")
        silver_data = transform_to_silver_data(bronze_data)
        transform_to_gold_data(silver_data)
        print("O/D matrix created successfully..")
    except Exception as e:
        print(f"An error occurred in the transform function: {e}")