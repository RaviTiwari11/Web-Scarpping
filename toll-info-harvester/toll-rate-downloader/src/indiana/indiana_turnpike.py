from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import pandas as pd
import aiohttp, asyncio
import requests

from datetime import datetime
from tqdm import tqdm
from utils.common import (
    make_async_post_request,
    combinations_to_dict,
)
import random
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.storage import *
from utils.common import make_post_request
import warnings

# Filter out all warnings
warnings.filterwarnings("ignore")



def extract_combinations():
    try:
        print('WORKING ON INDIANA TURNPIKE')
        storage = get_storage(Path(__file__))

        URL = "https://www.indianatollroad.org/wp-admin/admin-ajax.php"
        payload = {"action": "get_exits_json"}
        headers = {
            "content-type": "application/x-www-form-urlencoded",
            "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
        }
        response = make_post_request(URL, payload=payload, headers=headers)
        df = pd.DataFrame(response.json())
    
        filename = f"plazas_indiana_turnpike.csv"
        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_combination_generator(df):
    vehicle_classes = [2, 3, 4, 5, 6, 7]
    payment_class = ["CASH", "AVI"]
    element_list = df["name"]
    element_keys = ["entry_barrier", "exit_barrier"]
    key_iterable_dict = {"axle_class": vehicle_classes, "payment_type": payment_class}
    keys, iterables = zip(*key_iterable_dict.items())
    op = combinations_to_dict(element_list, element_keys, keys, iterables)
    final = pd.DataFrame(op)

    return final
    


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        comb_df = get_combination_generator(df)
        return rates_extractor(comb_df,storage)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None
    

def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        comb_df = get_combination_generator(df)
        num_samples_to_select = round(0.05 * len(comb_df))
        random_indices = random.sample(range(len(comb_df)), num_samples_to_select)
        random_samples_df = comb_df.iloc[random_indices].reset_index(drop=True)
        return rates_extractor(random_samples_df, storage)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None


def rates_extractor(comb_df,storage):
    value='$'

    url = "https://www.indianatollroad.org/wp-admin/admin-ajax.php"

    headers = {
    'authority': 'www.indianatollroad.org',
    'accept': '*/*',
    'accept-language': 'en-GB,en-US;q=0.9,en;q=0.8',
    'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'cookie': '_ga=GA1.1.2128738680.1697199061; PHPSESSID=a709b41dc11a05d2442d538d2c595112; _ga_EEKQ4XEDZY=GS1.1.1699368532.4.1.1699368612.0.0.0; PHPSESSID=f788860701cf225c413499c7cfd00d11',
    'origin': 'https://www.indianatollroad.org',
    'referer': 'https://www.indianatollroad.org/toll-calculator/',
    'sec-ch-ua': '"Google Chrome";v="119", "Chromium";v="119", "Not?A_Brand";v="24"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"macOS"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'x-requested-with': 'XMLHttpRequest'
    }

    comb_df['rates']=None
    
    

    async def process_combination(session, i, pbar,semaphore):
        payload = f"action=get_toll_rate&axle_class={comb_df['axle_class'][i]}&entry_barrier={comb_df['entry_barrier'][i]}&exit_barrier={comb_df['exit_barrier'][i]}&payment_type={comb_df['payment_type'][i]}"
        
        async with semaphore:
            response_text = await make_async_post_request(
                session,
                response_type="text",
                payload=payload,
                headers=headers,
                URL=url,
                max_retries=10,
                msg=value
            )

        comb_df.loc[i, 'rates']=response_text

        pbar.update(1)

    async def track_progress():
        semaphore = asyncio.Semaphore(10)
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=False),
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=200),
        ) as session:
            tasks = []

            with tqdm(total=len(comb_df), desc="Processing") as pbar:
                for i in range(len(comb_df)):
                    task = process_combination(session, i, pbar,semaphore)
                    tasks.append(task)

                await asyncio.gather(*tasks)

    asyncio.run(track_progress())


    filename = f"bronze_data_indiana_turnpike.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(comb_df, filename)

    return fp




def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_indiana_turnpike.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        vehicle_type="axle_class",
        entry_col="entry_barrier",
        exit_col="exit_barrier",
        payment_type="payment_type",
        rate_col="rates",
        system_type="ticketsystem",
    )

    
    # df["rates"] = df["rates"].str.replace("$0.00", "-1")
    # df["rates"] = df["rates"].str.replace("$", "")
    df["payment_type"] = df["payment_type"].str.replace("AVI", "EZ-Pass")
    df['rates'] = df['rates'].astype(str).str.replace('$', '')
    df['rates'] = df['rates'].astype(float)
    df['rates'] = df['rates'].replace([0,0.00],-1)

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_indiana_turnpike.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_to_o_d_matrix(
        data_file=silver_data,
        entry_col="entry_name",
        exit_col="exit_name",
        vehicle_class_col="vehicle_type",
        pay_col="payment_type",
        rate_col="rates",
        system_type="ticketsystem",
    )

    storage.write_csv(df, filename)



def transform(bronze_data):
    try:
        print("Transforming bronze data to gold data...")
        silver_data = transform_to_silver_data(bronze_data)
        transform_to_gold_data(silver_data)
        print("O/D matrix created successfully..")
    except Exception as e:
        print(f"An error occurred in the transform function: {e}")



