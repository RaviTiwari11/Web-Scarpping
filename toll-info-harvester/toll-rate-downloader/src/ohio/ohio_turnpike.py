from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import requests
import aiohttp
import asyncio
import pandas as pd
import json
import random
import re
import string
import os
from datetime import datetime
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import make_get_request
from utils.storage import *


def extract_combinations():
    try:
        print("WORKING ON OHIO")
        storage = get_storage(Path(__file__))
        url = "https://www.ohioturnpike.org/js/maps.js"
        data = make_get_request(url)
        js_content = data.text

        name_pattern = r"interchangesname\[\d+\] = '(.*?)';"
        names = re.findall(name_pattern, js_content)

        lat_lng_pattern = (
            r"interchanges\[\d+\] = new google.maps.LatLng\((.*?), (.*?)\);"
        )
        lat_lng = re.findall(lat_lng_pattern, js_content)

        data = {
            "interchange names": names,
            "lat": [float(lat) for lat, _ in lat_lng],
            "lng": [float(lng) for _, lng in lat_lng],
        }

        df = pd.DataFrame(data)

        filename = f"plazas_ohio.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))

        url = "https://www.ohioturnpike.org/js/rate_calculator_2023.js"
        response = make_get_request(url)
        data = response.text
        lines = data.strip().split("\n")
        plaza_names = [line.split("'")[1] for line in lines if ".name =" in line]

        return rates_extractor(lines, storage, plaza_names)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None


def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))

        url = "https://www.ohioturnpike.org/js/rate_calculator_2023.js"
        response = make_get_request(url)
        data = response.text
        lines = data.strip().split("\n")
        plaza_names = [line.split("'")[1] for line in lines if ".name =" in line]

        num_samples_to_select = round(0.05 * len(lines))
        random_samples = random.sample(lines, num_samples_to_select)
        return rates_extractor(random_samples, storage, plaza_names)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None


def rates_extractor(lines, storage, plaza_names):
    toll_rates_data = []

    for line in lines:
        if "tolls[" in line and "'" in line:
            indices = re.findall(r"\d+", line)
            rate_match = re.search(r"'([-?\d.]+)'", line)
            if indices and rate_match:
                entrance_index = int(indices[0])
                exit_index = int(indices[1])
                vehicle_class = int(indices[2])
                pass_index = int(indices[3])
                rate = (
                    -1
                    if float(rate_match.group(1)) == -9999.99
                    else float(rate_match.group(1))
                )

                toll_rates_data.append(
                    {
                        "entrance plaza": plaza_names[entrance_index],
                        "entrance index": entrance_index,
                        "exit plaza": plaza_names[exit_index],
                        "exit index": exit_index,
                        "vehicle class": vehicle_class,
                        "pass": "EZ-Pass" if pass_index == 1 else "Non EZ-Pass",
                        "toll rate": rate,
                    }
                )

    # Convert the list of dictionaries to a DataFrame
    df = pd.DataFrame(toll_rates_data)

    df.sort_values(by=["vehicle class", "entrance index", "exit index"], inplace=True)

    filename = f"bronze_data_ohio.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df, filename)

    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_ohio.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type="pass",
        vehicle_type="vehicle class",
        entry_col="entrance plaza",
        exit_col="exit plaza",
        rate_col="toll rate",
        system_type="tickestsystem",
    )

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_ohio.csv"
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
        print("Tranforming bronze data to gold data...")
        silver_data = transform_to_silver_data(bronze_data)
        transform_to_gold_data(silver_data)
        print("O/D matrix created successfully..")
    except Exception as e:
        print(f"An error occurred in the transform function: {e}")
