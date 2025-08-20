from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import pandas as pd
import json
import random
import re
import string
import os
from dotenv import load_dotenv
import os

from utils.common_v2 import transform_data,transform_to_o_d_matrix
from utils.common import make_get_request
from utils.storage import *

load_dotenv()




def extract_combinations():
    try:
        print('WORKING ON KANSAS')
        storage = get_storage(Path(__file__))

        url = "https://www.ksturnpike.com/js/app.82f1d183.js"

        headers = {
            "sec-ch-ua": '"Chromium";v="116", "Not)A;Brand";v="24", "Google Chrome";v="116"',
            "Referer": "https://www.ksturnpike.com/map",
            "sec-ch-ua-mobile": "?0",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36",
            "sec-ch-ua-platform": '"Windows"',
        }
        
        response = make_get_request(url, headers=headers, proxies=True,max_retries=5,timeout=20)
        js_response = response.text
    

        pattern = r"var rr=(\[.*?\]),lr"
        match = re.search(pattern, js_response, re.DOTALL)

        if match:
            extracted_json = match.group(1)

            corrected_input = extracted_json.replace("[{", "[{").replace("}]", "}]")
            corrected_input = corrected_input.replace("&#8209;", "-")

            corrected_input = (
                corrected_input.replace("group:", '"group":')
                .replace(",type:", ',"type":')
                .replace(",title:", ',"title":')
                .replace(",toll_id:", ',"toll_id":')
                .replace(",value:", ',"value":')
                .replace(",milepost:", ',"milepost":')
                .replace(",parking:", ',"parking":')
                .replace(",position:", ',"position":')
                .replace(",tornadoShelter:", ',"tornadoShelter":')
                .replace(",camera:", ',"camera":')
                .replace("lat:", '"lat":')
                .replace("lng:", '"lng":')
                .replace("parkingComm:", '"parkingComm":')
                .replace("parkingOther:", '"parkingOther":')
                .replace("parkingCommOutside", '"parkingCommOutside"')
            )

            corrected_input = re.sub(
                r'"group":\[[\s\S]*?\],?', '"group":"",', corrected_input
            )

            data_json = json.loads(corrected_input)

            json_data = json.dumps(data_json, indent=2)

            d = eval(json_data)

            
            data = []
            for entry in d:
                row = {
                    "type": entry["type"],
                    "title": entry["title"],
                    "toll_id": entry.get("toll_id", ""),
                    "lat": entry["position"]["lat"],
                    "lng": entry["position"]["lng"],
                }
                data.append(row)

            df = pd.DataFrame(data)

            filename = f"plazas_kansas.csv"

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
        return rates_extractor(storage,df_new)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None

def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df_new = storage.read_csv(filename)
        return rates_extractor(storage,df_new)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None
    


def rates_extractor(storage,df_new):

    url = "https://api.ksturnpike.com/rates"

    random_etag = "".join(
        random.choice(string.ascii_letters + string.digits) for _ in range(10)
    )

    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "If-None-Match": random_etag,  # Use the random value
        "Origin": "https://www.ksturnpike.com",
        "Referer": "https://www.ksturnpike.com/",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36",
        "sec-ch-ua": '"Chromium";v="116", "Not)A;Brand";v="24", "Google Chrome";v="116"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    response=make_get_request(url,headers,proxies=True,max_retries=5,timeout=20)
    dict_list =json.loads(response.text)

    df = pd.DataFrame()

    
    for dictionary in dict_list:
       
        for key, value in dictionary.items():
            if key not in df.columns:
                
                df[key] = [None] * len(dict_list)
            
            df.at[dict_list.index(dictionary), key] = value

   
    toll_id_to_title = dict(zip(df_new["toll_id"], df_new["title"]))

   
    df["entry_name"] = df["entry"].apply(lambda x: toll_id_to_title.get(x, x))

   
    df["exit_name"] = df["exit"].apply(lambda x: toll_id_to_title.get(x, x))

    df.sort_values(by=["class", "entry", "exit"],inplace=True)


    df['cash'] = df['cash'].replace(0,-1)
    df['ktag'] = df['ktag'].replace(0,-1)


    filename = f"bronze_data_kansas.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df, filename)

    return fp

   

def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_kansas.csv"
    fp = storage.get_csv_storage_path(filename)

    df  =  transform_data(input_file= bronze_data,
                payment_type= ['cash','ktag'],
                vehicle_type= 'class',
                entry_col= 'entry_name',
                exit_col= 'exit_name',
                system_type= 'tickestsystem')
    
    
    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
  storage = get_storage(Path(__file__))
  filename = f"gold_data_kansas.csv"
  fp = storage.get_csv_storage_path(filename)
   
  df = transform_to_o_d_matrix(
      data_file= silver_data,
      entry_col= 'entry_name',
      exit_col= 'exit_name',
      vehicle_class_col= 'vehicle_type',
      pay_col= 'payment_type',
      rate_col= 'rates',
      system_type= 'ticketsystem'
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


