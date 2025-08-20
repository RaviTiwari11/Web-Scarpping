from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
from bs4 import BeautifulSoup
import requests
import os
from dotenv.main import load_dotenv
import csv
import json
import sys
from utils.storage import *
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import make_get_request
import time

load_dotenv()

def extract_combinations():
    try:
        print('WORKING ON NEW JERSEY TURNPIKE')
        storage = get_storage(Path(__file__))
        url = "https://www.njta.com/toll-calculator"
       
    
        response= make_get_request(URL=url,proxies=True,max_retries=5)
        soup = BeautifulSoup(response.text, 'html.parser')
        select_element = soup.find('select', {'id': 'adress-sele-two'})

        ids = []
        names = []

        for option in select_element.find_all('option'):
            text = option.get_text(strip=True)

            if text:
            
                parts = text.split(':')
                if len(parts) == 2:
                    id_value = parts[0].strip()
                    name = parts[1].strip()
                    ids.append(id_value)
                    names.append(name)

        data = {
            'id': ids,
            'name': names
        }
        df = pd.DataFrame(data)

        def zero_filter(value):
            if value !='10':
                return value.replace('0','')
            return value


        df['id'] = df['id'].apply(zero_filter)

        filename = f"plazas_new_jersey.csv"
        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None
   


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df_new = storage.read_csv(filename)
        return rates_extractor(df_new,storage)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None
    

def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df_new = storage.read_csv(filename)
        return rates_extractor(df_new,storage)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None



def rates_extractor(df_new,storage):
    data_list = []

    for i in range(1, 9):
        print(i)

        url = f"https://www.njta.com/pdfcontent/tollfare{i}.json?id=VRif4bE"
        

        response = make_get_request(URL=url,proxies=True,max_retries=10,timeout=10)
        data = json.loads(response.text)

        entry_plazas = [plaza for plaza in data[0][1:] if plaza not in ("17E", "17")]

        # Iterate through the data starting from the second list
        for entry_plaza, payment_method, *rates in data[1:]:
            # Find the index of the first empty string ("")
            start_index = rates.index("") if "" in rates else len(rates)

            for exit_plaza, rate in zip(entry_plazas, rates[start_index + 1 :]):
                rate = rate.strip()
                if rate in ("0", "0.00", ""):
                    rate = "-1"

                data_list.append(
                    {
                        "Entry Plaza": entry_plaza,
                        "Exit Plaza": exit_plaza,
                        "Toll Rates": rate,
                        "Payment Method": payment_method,
                        "Vehicle Class": f"C{i}",
                    }
                )
        


    df = pd.DataFrame(data_list)
    df['Entry Plaza'] = df['Entry Plaza'].map(df_new.set_index('id')['name'])
    df['Exit Plaza'] = df['Exit Plaza'].map(df_new.set_index('id')['name'])

    filename = f"bronze_data_new_jersey.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df, filename)
    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_new_jersey.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type="Payment Method",
        rate_col = "Toll Rates",
        vehicle_type="Vehicle Class",
        entry_col="Entry Plaza",
        exit_col="Exit Plaza",
        system_type="ticketsystem",
    )
    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_new_jersey.csv"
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

