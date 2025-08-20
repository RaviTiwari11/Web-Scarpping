from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import requests
import json
import time
import pandas as pd

import asyncio
import json
import pandas as pd
from tqdm import tqdm
import aiohttp
import random
import sys
import re
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import combinations_to_dict
from utils.storage import *
from utils.common import make_get_request,make_async_get_request




def extract_combinations():
    try:
        print('WORKING ON PA TURNPIKE')
        storage = get_storage(Path(__file__))

        

        url = "https://www.paturnpike.com/toll-calculator/getenteringinterchanges"

    
        headers = {
        'x-requested-with': 'XMLHttpRequest'
        }

        response = make_get_request(url, headers=headers)

        data = response.json()
        results = data.get("Data", {}).get("ResultObject", [])
        entry_plaza = []
        for item in results:
            plaza_info = {
                "Plaza Key": int(item.get("PlazaKey")),
                "Plaza Name": item.get("RoadName"),
                "Snum" : item.get("Snum")
            }
            entry_plaza.append(plaza_info)
        df = pd.DataFrame(entry_plaza)
       
        filename = f"plazas_pa_turnpike.csv"
        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
        
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None
    
def format_with_trailing_zeros(value):
    return '{:.3f}'.format(value)

def get_combination_generator(df):

    df['Snum'] = df['Snum'].apply(format_with_trailing_zeros)

    url = "https://www.paturnpike.com/toll-calculator"

    response = make_get_request(url)

    html_response= response.text


    # Define regular expressions to match the three parts
    vehicle_axles_pattern = re.compile(r'"vehicleAxles":\s*(\[.*?\])', re.DOTALL)
    vehicle_profiles_pattern = re.compile(r'"vehicleProfiles":\s*(\[.*?\])', re.DOTALL)
    vehicle_weight_classes_pattern = re.compile(r'"vehicleWeightClasses":\s*(\[.*?\])', re.DOTALL)

    # Find and extract the three parts using regex
    vehicle_axles_match = vehicle_axles_pattern.search(html_response)
    vehicle_profiles_match = vehicle_profiles_pattern.search(html_response)
    vehicle_weight_classes_match = vehicle_weight_classes_pattern.search(html_response)

    # Initialize DataFrames
    vehicle_axles_df = pd.DataFrame()
    vehicle_profiles_df = pd.DataFrame()
    vehicle_weight_classes_df = pd.DataFrame()

    # Check if matches were found and extract the JSON data
    if vehicle_axles_match:
        vehicle_axles_json = vehicle_axles_match.group(1)
        vehicle_axles_data = json.loads(vehicle_axles_json)
        vehicle_axles_df = pd.DataFrame(vehicle_axles_data)

    if vehicle_profiles_match:
        vehicle_profiles_json = vehicle_profiles_match.group(1)
        vehicle_profiles_data = json.loads(vehicle_profiles_json)
        vehicle_profiles_df = pd.DataFrame(vehicle_profiles_data)

    if vehicle_weight_classes_match:
        vehicle_weight_classes_json = vehicle_weight_classes_match.group(1)
        vehicle_weight_classes_data = json.loads(vehicle_weight_classes_json)
        vehicle_weight_classes_df = pd.DataFrame(vehicle_weight_classes_data)

    new_df = pd.DataFrame()
    
    for i in range(len(df)):
       

        url = f"https://www.paturnpike.com/toll-calculator/getexitinginterchanges?startingInterchangeId={df['Snum'][i]}"

        headers = {
        'x-requested-with': 'XMLHttpRequest'
        }

        response_snum = make_get_request(url,headers=headers)
        data = response_snum.json()
        results = data.get("Data", {}).get("ResultObject", [])
        entry_plaza = []
        for item in results:
            plaza_info = {
                "Plaza Key": int(item.get("PlazaKey")),
                "Plaza Name": item.get("RoadName"),
                "Snum" : item.get("Snum")
            }
            entry_plaza.append(plaza_info)
        df_new = pd.DataFrame(entry_plaza)




        from_loc_ids = [df['Plaza Key'][i]]
    
        to_loc_ids = df_new['Plaza Key']
    
        vehicle_classes = vehicle_axles_df['id']
        height_classes = vehicle_profiles_df['id']
        weight_classes = vehicle_weight_classes_df['id']

        element_list = []
        element_keys = []
        key_iterable_dict = {
            "from_loc_ids": from_loc_ids,
            "to_loc_ids": to_loc_ids,
            "vehicle_classes": vehicle_classes,
            "weight_classes": weight_classes,
            "height_classes": height_classes

        }  # Define your key-value pairs here
        keys, iterables = zip(*key_iterable_dict.items())

        op=combinations_to_dict(element_list, element_keys, keys, iterables)
        temp_df=pd.DataFrame(op)
        new_df = pd.concat([new_df, temp_df], ignore_index=True)


    # Create dictionaries to map Plaza Key to Plaza Name and Snum
    plaza_key_to_name = dict(zip(df['Plaza Key'], df['Plaza Name']))
    plaza_key_to_snum = dict(zip(df['Plaza Key'], df['Snum']))

    # Add entry_name and entry_snum columns based on from_loc_ids
    new_df['entry_name'] = new_df['from_loc_ids'].map(plaza_key_to_name)
    new_df['entry_snum'] = new_df['from_loc_ids'].map(plaza_key_to_snum)

    # Add exit_name and exit_snum columns based on to_loc_ids
    new_df['exit_name'] = new_df['to_loc_ids'].map(plaza_key_to_name)
    new_df['exit_snum'] = new_df['to_loc_ids'].map(plaza_key_to_snum)

    # Insert the new columns after from_loc_ids and to_loc_ids
    new_df.insert(new_df.columns.get_loc('from_loc_ids') + 1, 'entry_name', new_df.pop('entry_name'))
    new_df.insert(new_df.columns.get_loc('from_loc_ids') + 2, 'entry_snum', new_df.pop('entry_snum'))
    new_df.insert(new_df.columns.get_loc('to_loc_ids') + 1, 'exit_name', new_df.pop('exit_name'))
    new_df.insert(new_df.columns.get_loc('to_loc_ids') + 2, 'exit_snum', new_df.pop('exit_snum'))

    return new_df




def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        new_df = get_combination_generator(df)
        return rates_extractor(new_df,storage)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None




# def get_random_rates(filename):
#     try:
#         storage = get_storage(Path(__file__))
#         df = storage.read_csv(filename)
#         new_df = get_combination_generator(df)

#         num_samples_to_select = round(0.05 * len(new_df))
#         random_indices = random.sample(range(len(new_df)), num_samples_to_select)
#         random_samples_df = new_df.iloc[random_indices].reset_index(drop=True)
#         random_samples_df.sort_values(by=["vehicle_classes", "from_loc_ids", "to_loc_ids"],inplace=True)
#         return rates_extractor(random_samples_df, storage)
#     except Exception as e:
#         print(f"An error occurred in get_random_rates: {e}")
#         return None

def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        new_df = get_combination_generator(df)

        # Group by weight and height classes and sample from each group
        groups = new_df.groupby(["weight_classes", "height_classes"])

        # Calculate the number of samples to select from each group
        num_samples_per_group = round(0.05 * len(new_df) / len(groups))

        # Sample from each group
        random_samples_df = groups.apply(lambda x: x.sample(n=num_samples_per_group))

        # Reset index and sort
        random_samples_df = random_samples_df.reset_index(drop=True)
        random_samples_df.sort_values(by=["vehicle_classes", "from_loc_ids", "to_loc_ids"], inplace=True)

        return rates_extractor(random_samples_df, storage)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None



def rates_extractor(new_df, storage):
    
    # error = 'An error occurred while processing your request'
    value = 'TollTotal'

    new_df['EZpass'] = None
    new_df['without_EZpass'] = None

    
    headers = {
    'x-requested-with': 'XMLHttpRequest'
    }


    async def process_combination(session,i, pbar):
        
        url = f"https://www.paturnpike.com/toll-calculator/gettollcalculationdata?vehicleAxle={new_df['vehicle_classes'][i]}&vehicleWeightClass={new_df['weight_classes'][i]}&vehicleProfile={new_df['height_classes'][i]}&startInterchangeId={new_df['entry_snum'][i]}&endInterchangeId={new_df['exit_snum'][i]}&entryPlazaKey={new_df['from_loc_ids'][i]}&exitPlazaKey={new_df['to_loc_ids'][i]}"
        
        response_text = await make_async_get_request(
            session, url,headers=headers,max_retries=10,msg=value,use_proxy=True,response_type='text'
        )
        
        if response_text is not None:
            d=json.loads(response_text)
            EZpass_amount = d['Data'][0]['ResultObject'][0]['TollTable']['TollTotal']
            without_EZpass_amount = d['Data'][0]['ResultObject'][1]['TollTable']['TollTotal']

            
            new_df.loc[i, 'EZpass'] =  EZpass_amount
            new_df.loc[i, 'without_EZpass'] = without_EZpass_amount

    
        pbar.update(1)


    async def track_progress():
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=False),
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=400),
        ) as session:
            if len(new_df) < 28602:
                tasks = []

                with tqdm(total=len(new_df), desc="Processing") as pbar:
                    for i in range(len(new_df)):
                        task = process_combination(
                            session,i,pbar)
                        tasks.append(task)
                    
                    await asyncio.gather(*tasks)

            else:
                total_combinations = len(new_df) 
                batch_size = 28602  
                number_of_batches = (total_combinations + batch_size - 1) // batch_size  

                with tqdm(total=total_combinations, desc="Processing") as pbar:
                    for batch in range(number_of_batches):
                        start_index = batch * batch_size
                        end_index = min(start_index + batch_size, total_combinations)
                        tasks = []

                        for i in range(start_index, end_index):
                            task = process_combination(session, i, pbar)
                            tasks.append(task)

                        await asyncio.gather(*tasks)

    asyncio.run(track_progress())
    

    filename = f"bronze_data_pa_turnpike.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(new_df, filename)

    return fp




def transform_to_silver_data(bronze_data):

    storage = get_storage(Path(__file__))
    filename = f"silver_data_pa_turnpike.csv"
    fp = storage.get_csv_storage_path(filename)

    df  =  transform_data(input_file= bronze_data,
                payment_type= ['EZpass','without_EZpass'],
                vehicle_type= 'vehicle_classes',
                entry_col= 'entry_name',
                exit_col= 'exit_name',
                add_col= ['weight_classes','height_classes'],
                system_type= 'tickestsystem')
    
    df['rates'] = df['rates'].replace(0.0,-1)

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
  storage = get_storage(Path(__file__))
  
   
  result = transform_to_o_d_matrix(
      data_file= silver_data,
      entry_col= 'entry_name',
      exit_col= 'exit_name',
      vehicle_class_col= 'vehicle_type',
      pay_col= 'payment_type',
      rate_col= 'rates',
      add_col= ['weight_classes','height_classes'],
      system_type= 'ticketsystem'
   )
  
  for i in result:
    filename = f"gold_data_{i[1]}_pa_turnpike.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(i[0], filename)
    time.sleep(7)




def transform(bronze_data):
    try:
        print("Tranforming bronze data to gold data...")
        silver_data = transform_to_silver_data(bronze_data)
        transform_to_gold_data(silver_data)
        print("O/D matrix created successfully..")
    except Exception as e:
        print(f"An error occurred in the transform function: {e}")   

