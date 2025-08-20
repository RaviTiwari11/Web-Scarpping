from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import requests
import json
import csv
import numpy as np
import pandas as pd
import json
from utils.common import make_get_request
from utils.storage import *
from utils.common_v2 import transform_data, transform_to_o_d_matrix
import ssl
import warnings


warnings.filterwarnings("ignore")

ssl._create_default_https_context = ssl._create_unverified_context




def extract_combinations():
    try:
        print('WORKING ON TEXAS')
        storage = get_storage(Path(__file__))
        url = "https://maps.ntta.org/waap1/rest/services/TCAL_RDWY_Gantry_TollRates/MapServer/0/query?f=json&outFields=*&where=1=1"
        raw_data = make_get_request(url,max_retries=3)

        data = json.loads(raw_data.text)

        extracted_data = []
        for feature in data["features"]:
            attributes = feature["attributes"]
            geometry = feature["geometry"]
            plaza_id = attributes["SDE.DBO.TCAL_RDWY_Gantry.ID"]
            plaza_name = attributes["SDE.DBO.TCAL_RDWY_Gantry.NAME"]
            x = geometry["x"]
            y = geometry["y"]

        

            extracted_data.append(
                {   
                    "plaze_id":plaza_id,
                    "Plaza Name": plaza_name,
                    "Longitude": x,
                    "Latitude": y
                }
            )
        
        df=pd.DataFrame(extracted_data)

        filename = f"plazas_ntta.csv"
        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        url = "https://maps.ntta.org/waap1/rest/services/TCAL_RDWY_Gantry_TollRates/MapServer/0/query?f=json&outFields=*&where=1=1"
        raw_data = make_get_request(url,max_retries=3)

        data = json.loads(raw_data.text)
        return rates_extractor(storage,data)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None

def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        url = "https://maps.ntta.org/waap1/rest/services/TCAL_RDWY_Gantry_TollRates/MapServer/0/query?f=json&outFields=*&where=1=1"
        raw_data = make_get_request(url,max_retries=3)

        data = json.loads(raw_data.text)
        return rates_extractor(storage,data)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None

def rates_extractor(storage,data):
    extracted_data = []
    for feature in data["features"]:
        attributes = feature["attributes"]
        plaza_id = attributes["SDE.DBO.TCAL_RDWY_Gantry.ID"]
        plaza_name = attributes["SDE.DBO.TCAL_RDWY_Gantry.NAME"]
        vehicle_class = attributes["SDE.DBO.vwTollRates.VehicleClass"]
        tag_fare = attributes["SDE.DBO.vwTollRates.TagFare"]
        plate_fare = attributes["SDE.DBO.vwTollRates.PlateFare"]

        extracted_data.append(
            {
                "Plaza ID": plaza_id,
                "Plaza Name": plaza_name,
                "Vehicle Class": vehicle_class,
                "Tag Fare": tag_fare,
                "Plate Fare": plate_fare,
            }
        )
    vehicle_classes = [3, 4, 5, 6]
    updated_rows = []

    for row in extracted_data:
        plaza_id = int(row["Plaza ID"])
        plaza_name = row["Plaza Name"]
        vehicle_class = int(row["Vehicle Class"])
        tag_fare = float(row["Tag Fare"])
        plate_fare = float(row["Plate Fare"])

        updated_rows.append(row)

        for new_vehicle_class in vehicle_classes:
            if new_vehicle_class > vehicle_class:
                new_row = {
                    "Plaza ID": plaza_id,
                    "Plaza Name": plaza_name,
                    "Vehicle Class": new_vehicle_class,
                    "Tag Fare": round(
                        (new_vehicle_class - (vehicle_class - 1)) * tag_fare, 2
                    ),
                    "Plate Fare": round(
                        (new_vehicle_class - (vehicle_class - 1)) * plate_fare, 2
                    ),
                }
                updated_rows.append(new_row)

    df = pd.DataFrame(updated_rows)
    df = df.drop_duplicates(
        subset=["Plaza ID", "Plaza Name", "Vehicle Class", "Tag Fare", "Plate Fare"]
    )
    filename = f"bronze_data_ntta.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df, filename)
    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_ntta.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type=["Tag Fare", "Plate Fare"],
        vehicle_type="Vehicle Class",
        entry_col="Plaza Name",
        system_type="barrier",
    )
    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_ntta.csv"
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





