from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import random
import pandas as pd
import json
from utils.common import combinations_to_dict
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.storage import *
from bs4 import BeautifulSoup
from datetime import datetime
from utils.response_getters import make_playwright_get_request


plaza = []
plaza_name = []

congested_ez = {}
notcongested_ez = {}

congested_cc = {}
notcongested_cc = {}


def extract_combinations():
    try:
        print('WORKING ON DULLES GREENWAY')
        storage = get_storage(Path(__file__))
        url = "https://www.dullesgreenway.com/json/tolls-2022-01-26.json?nocache=3442834924549"

        global plaza
        global plaza_name
        global congested_ez
        global notcongested_ez
        global congested_cc
        global notcongested_cc

        # Use playwright
        page_source = make_playwright_get_request(url)

        soup = BeautifulSoup(page_source, "html.parser")
        pre_element = soup.find("pre")
        pre_content = pre_element.get_text()
        content = json.loads(pre_content)

        plaza_name = []

        plaza = content["tolls"]
        for key in plaza:
            plaza_name.append(plaza[key]["name"])
            congested_cost_ez = [
                plaza[key]["congested-ez-2axle"],
                plaza[key]["congested-ez-3axle"],
                plaza[key]["congested-ez-4axle"],
                plaza[key]["congested-ez-5axle"],
                plaza[key]["congested-ez-6axle"],
            ]
            congested_ez[plaza[key]["name"]] = congested_cost_ez
            not_congested_cost_ez = [
                plaza[key]["notcongested-ez-2axle"],
                plaza[key]["notcongested-ez-3axle"],
                plaza[key]["notcongested-ez-4axle"],
                plaza[key]["notcongested-ez-5axle"],
                plaza[key]["notcongested-ez-6axle"],
            ]
            notcongested_ez[plaza[key]["name"]] = not_congested_cost_ez

            congested_cost_cc = [
                plaza[key]["congested-cc-2axle"],
                plaza[key]["congested-cc-3axle"],
                plaza[key]["congested-cc-4axle"],
                plaza[key]["congested-cc-5axle"],
                plaza[key]["congested-cc-6axle"],
            ]
            congested_cc[plaza[key]["name"]] = congested_cost_cc
            not_congested_cost_cc = [
                plaza[key]["notcongested-cc-2axle"],
                plaza[key]["notcongested-cc-3axle"],
                plaza[key]["notcongested-cc-4axle"],
                plaza[key]["notcongested-cc-5axle"],
                plaza[key]["notcongested-cc-6axle"],
            ]
            notcongested_cc[plaza[key]["name"]] = not_congested_cost_cc

        df = pd.DataFrame(plaza_name)
        filename = f"plazas_dullesgreenway.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None

def get_combination_generator(df):
    vehicle_classes = [2, 3, 4, 5, 6]

    locations = df.values.flatten().tolist()
    element_keys = ["Start", "End"]
    key_iterable_dict = {"Vehicle_class": vehicle_classes}
    keys, iterables = zip(*key_iterable_dict.items())
    return (
        combinations_to_dict(locations, element_keys, keys, iterables)
    )


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        combo = get_combination_generator(df)
        return rates_extractor(combo,storage)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None
    

def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        combo = get_combination_generator(df)
        return rates_extractor(combo,storage)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None

def rates_extractor(combo,storage):
    bronze_data = []
    
    for comb in combo:
        data = {}
        data["Start"] = comb["Start"]
        data["End"] = comb["End"]
        data["Vehicle_class"] = comb["Vehicle_class"]
        data["Rate_RushHour_EZ"] = congested_ez[comb["End"]][
            comb["Vehicle_class"] - 2
        ]
        data["Rate_NoRushHour_EZ"] = notcongested_ez[comb["End"]][
            comb["Vehicle_class"] - 2
        ]
        data["Rate_RushHour_CC"] = congested_cc[comb["End"]][
            comb["Vehicle_class"] - 2
        ]
        data["Rate_NoRushHour_CC"] = notcongested_cc[comb["End"]][
            comb["Vehicle_class"] - 2
        ]
        bronze_data.append(data)
    df_bronze_data = pd.DataFrame(bronze_data)

    filename = f"bronze_data_dullesgreenway.csv"

    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df_bronze_data, filename)
    return fp

def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_dullesgreenway.csv"
    fp = storage.get_csv_storage_path(filename)
    df = transform_data(
        input_file=bronze_data,
        payment_type=[
            "Rate_RushHour_EZ",
            "Rate_NoRushHour_EZ",
            "Rate_RushHour_CC",
            "Rate_NoRushHour_CC",
        ],
        vehicle_type="Vehicle_class",
        entry_col="Start",
        exit_col="End",
        system_type="barrier",
    )
    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_dullesgreenway.csv"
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



