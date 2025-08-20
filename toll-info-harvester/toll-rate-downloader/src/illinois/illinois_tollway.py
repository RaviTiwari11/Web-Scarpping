from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import requests
from datetime import datetime
import ssl
from utils.common import make_get_request, make_post_request
from utils.storage import *
from utils.common_v2 import transform_data, transform_to_o_d_matrix
import ssl
import os


entry_exit = {}
vehicle = {}
plaza_info = []


def extract_combinations():
    try:
        print('WORKING ON ILLINOIS TOLLWAY')
        url = "https://www.illinoistollway.com/toll-rates"
        storage = get_storage(Path(__file__))
        
        response = requests.get(url, verify=False)
        soup = BeautifulSoup(response.content, "html.parser")
        tables = soup.find_all(
            "table", class_="table table-istha table-striped table-condensed"
        )
        dfs = []
        for table in tables:
            df = pd.read_html(str(table))[0]
            dfs.append(df)
        combined_df = pd.concat(dfs, ignore_index=True)
        filename = f"IllinoisTollway.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(combined_df, filename)

        plaza_name_num = get_plaza_num_name(fp)

        url = "https://ua.getipass.com/web/guest/trip-calculator?p_p_id=com_accenture_jamaica_tripcalculator_TollCalculatorPortlet&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_resource_id=getPlazaPrices&p_p_cacheability=cacheLevelPage"
        response = make_get_request(url)
        plaza_rates = response.json()
        plaza_list = []
        data = {}
        for plaza in plaza_rates:
            data = {}
            if plaza == "16":
                data["Plaza No"] = "16A"
                data["Plaza Name"] = plaza_name_num["16A"]

                data = {}
                data["Plaza No"] = "16B"
                data["Plaza Name"] = plaza_name_num["16B"]

            else:
                data["Plaza No"] = plaza
                data["Plaza Name"] = plaza_name_num[plaza]
            plaza_list.append(data)

        df = pd.DataFrame(plaza_list)

        filename = f"plaza_illinois_tollway.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_rates(plaza_list):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(plaza_list)
        return rates_extractor(df, storage)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None


def get_random_rates(plaza_list):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(plaza_list)
        return rates_extractor(df, storage)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None


def rates_extractor(df, storage):
    data = {}

    url = "https://ua.getipass.com/web/guest/trip-calculator?p_p_id=com_accenture_jamaica_tripcalculator_TollCalculatorPortlet&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_resource_id=getPlazaPrices&p_p_cacheability=cacheLevelPage"
    response = make_get_request(url)
    plaza_rates = response.json()

    # # getting plaza number and names from pdf since the website ua.getipass does not have plaza number-name association
    # pdf_url = "https://www.illinoistollway.com/documents/20184/853444/2023TollRateIncrease-multipage_1222.pdf/71d0d53e-c7bc-9cac-d656-a17b7dd90bd3?t=1670942002416"
    # filename = f"IllinoisTollwayPDF_{current_time}.csv"
    # tabula.convert_into(
    #     pdf_url, filename, output_format="csv", pages="all", lattice=True
    # )

    url = "https://www.illinoistollway.com/toll-rates"

    response = requests.get(url, verify=False)
    soup = BeautifulSoup(response.content, "html.parser")
    tables = soup.find_all(
        "table", class_="table table-istha table-striped table-condensed"
    )
    dfs = []
    for table in tables:
        df = pd.read_html(str(table))[0]
        dfs.append(df)
    combined_df = pd.concat(dfs, ignore_index=True)
    filename = f"IllinoisTollway.csv"

    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(combined_df, filename)

    plaza_name_num = get_plaza_num_name(fp)

    for plaza in plaza_rates:
        data = {}
        if plaza == "16":
            data["Plaza No"] = "16A"
            data["Plaza Name"] = plaza_name_num["16A"]
            fetch_details(data, plaza, plaza_rates, plaza_name_num)
            data = {}
            data["Plaza No"] = "16B"
            data["Plaza Name"] = plaza_name_num["16B"]
            fetch_details(data, plaza, plaza_rates, plaza_name_num)
        else:
            data["Plaza No"] = plaza
            data["Plaza Name"] = plaza_name_num[plaza]
            fetch_details(data, plaza, plaza_rates, plaza_name_num)

    df = pd.DataFrame(plaza_info)

    filename = f"bronze_data_illinois_tollway.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df, filename)
    return fp


def fetch_details(data, plaza, plaza_rates, plaza_name_num):
    plaza_no = data["Plaza No"]
    plaza_name = data["Plaza Name"]

    for plaza, value in plaza_rates[plaza].items():
        details = {}
        details["Plaza No"] = plaza_no
        details["Plaza Name"] = plaza_name
        details["vehicle"] = plaza
        if plaza == "AU":
            details["Daytime_rate"] = (value["priceDetailList"][1]["price"]) / 100
            details["Overnight_rate"] = (value["priceDetailList"][1]["price"]) / 100
        else:
            details["Daytime_rate"] = (value["priceDetailList"][1]["price"]) / 100
            details["Overnight_rate"] = (value["priceDetailList"][3]["price"]) / 100
        plaza_info.append(details)


def get_plaza_num_name(file):
    storage = get_storage(Path(__file__))
    df = storage.read_csv(file)
    plaza_name = df["Unnamed: 0_level_0"]
    plaza_num = df["Unnamed: 1_level_0"]
    result_dict = {key: value for key, value in zip(plaza_num, plaza_name)}
    plaza_name_num = {key: value for key, value in result_dict.items() if key != ""}
    return plaza_name_num


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_illinois_tollway.csv"
    fp = storage.get_csv_storage_path(filename)
    df = transform_data(
        input_file=bronze_data,
        payment_type=["Daytime_rate", "Overnight_rate"],
        vehicle_type="vehicle",
        entry_col="Plaza Name",
        system_type="barrier",
    )
    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_illinois_tollway.csv"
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
        print("Transforming bronze data to gold data...")
        silver_data = transform_to_silver_data(bronze_data)
        transform_to_gold_data(silver_data)
        print("O/D matrix created successfully..")
    except Exception as e:
        print(f"An error occurred in the transform function: {e}")
