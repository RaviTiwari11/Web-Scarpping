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
from utils.common import make_get_request
from utils.storage import *






def extract_combinations():
    try:
        print("WORKING ON FACILITY AND BRIDGE")
        url = "https://ftecloudprod01.com/tollPlazas"

        payload = {}
        headers = {
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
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

        response = make_get_request(url, headers=headers, payload=payload)
        toll_plazas=json.loads(response.text)

        return toll_plazas
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None
    


def get_rates(filename):
    try:
        df = pd.json_normalize(filename['tollplazas'])
        return rates_extractor(df)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None


def get_random_rates(filename):
    try:
        df = pd.json_normalize(filename['tollplazas'])
        num_samples_to_select = round(0.05 * len(df))
        random_indices = random.sample(range(len(df)), num_samples_to_select)
        random_samples_df = df.iloc[random_indices].reset_index(drop=True)
        return rates_extractor(random_samples_df)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None


def rates_extractor(df):
    storage = get_storage(Path(__file__))

    df[['tollPlazaCoordinates_lat', 'tollPlazaCoordinates_lon']] = pd.DataFrame(df['tollPlazaCoordinates'].tolist(), index=df.index)
    df.drop('tollPlazaCoordinates', axis=1, inplace=True)


    axle_df = df['tollPerAxlePerMethod'].apply(lambda x: [d['axle'] for d in x])
    sunpass_df = df['tollPerAxlePerMethod'].apply(lambda x: [d['sunPass'] for d in x])
    cash_df = df['tollPerAxlePerMethod'].apply(lambda x: [d['cash'] for d in x])

    expanded_df = pd.DataFrame()


    expanded_df['axle'] = axle_df.explode()
    expanded_df['sunPass'] = sunpass_df.explode()
    expanded_df['Cash'] = cash_df.explode()

    df = pd.concat([df, expanded_df], axis=1)


    df.drop('tollPerAxlePerMethod', axis=1, inplace=True)

    filename = f"bronze_data_facility_and_bridge.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df, filename)

    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_facility_and_bridge.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type=['sunPass','Cash'],
        vehicle_type="axle",
        entry_col="tollPlazaName",
        system_type="barrier",
    )

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_facility_and_bridge.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_to_o_d_matrix(
        data_file=silver_data,
        entry_col="entry_name",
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

