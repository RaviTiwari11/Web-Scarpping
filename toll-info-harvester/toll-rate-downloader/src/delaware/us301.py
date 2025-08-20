from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import aiohttp
import asyncio
import pandas as pd

import random

from datetime import datetime
import sys
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import combinations_to_dict, make_post_request, make_get_request
from utils.storage import *
from utils.common import make_async_post_request

from bs4 import BeautifulSoup
import numpy as np
from tqdm import tqdm
import time
import warnings
from urllib3.exceptions import InsecureRequestWarning

warnings.filterwarnings("ignore", category=InsecureRequestWarning)




entry_plaza = {}
exit_plaza = {}
vehicle_class = {}
entry_exit = {}


def extract_combinations():
    try:
        print("WORKING ON DELAWARE US301")
        storage = get_storage(Path(__file__))

        global entry_plaza
        global exit_plaza
        global vehicle_class
        global entry_exit

        url = "https://deldot.gov/public.ejs?command=PublicTollRateUS301"

        
        

        headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
        'Cache-Control': 'max-age=0',
        'Connection': 'keep-alive',
        'Cookie': 'WEBLROUTE0=.2; BIGipServer~DOT-ansible_migrated~dot_waf_prod=492904364.47873.0000; _gid=GA1.2.726114221.1698744083; TS01879d34=01761ac5de58d262ea8746d07fe72b3b6a520381e430e4b0bc681cb71c932000426d187d145e76e81c59787a6034a3efc7ea689b6f2b94f22f24cb9af01e5d834a847d96b259bd6236eb32ce0894d3d63fbacfed2a; _gat_gtag_UA_8422512_1=1; _gat_UA-8422512-1=1; _ga_95QJ9QYP1J=GS1.1.1698744082.25.1.1698744582.0.0.0; _ga=GA1.1.1227860004.1697451590; TS36ca856f027=086434786fab200075603c40378bb101f6638e238cedc0f97f2477c173b62cce020b64aca5ee438e089816d5e2113000763e9a5f1d9eb1012f9e4dde619cdbd598efa6a553d66409b4c7fab10f764a6990e79e0b2788966f6bec3fab06459b2f; TS01879d34=01761ac5def09af9e6e67aeb781d89b20c6c9a445a198cf078b23d7c178f9959d85c4f0a19e6ee00359a3017ad2246384c32c460f283894215d90f81b8b9635ad277486cb5f1d8c7213940589a86ac69cc244c7968; TS36ca856f027=086434786fab2000965d1ad176835c4ada9d696d4fa82b7f9738e77fa98454a5a41c9161fd5c05cc089765ae301130008f4efbc9532c493bb00c6e353c45ce6c8225ccb7bc2da857cbdb70e70beb6d7fc4ab708cbe80a063d350d245e67c4eb8',
        'Referer': 'https://deldot.gov/public.ejs?command=PublicTollRateCalc',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-origin',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
        'sec-ch-ua': '"Chromium";v="118", "Google Chrome";v="118", "Not=A?Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"'
        }
        resp = make_get_request(url, headers=headers,max_retries=5,timeout=5,proxies=True)
        soup = BeautifulSoup(resp.text, "lxml")

        if soup is None:
            return None

        # get entry plazas
        value = soup.find("select", {"name": "entry"})
        retry = 0
        while value is None and retry < 3:
            retry += 1
            time.sleep(5)
            resp = make_get_request(url, headers=headers,max_retries=5,timeout=5,proxies=True)
            soup = BeautifulSoup(resp.text, "lxml")
            if soup is None:
                return None
            value = soup.find("select", {"name": "entry"})
        if value is None:
            return None

        entries = value.find_all("option", selected=False)
        for entry in entries:
            entry_name = (entry.text).replace(" ", "").replace("\n", "")
            option = entry["value"]
            entry_plaza[option] = entry_name

        # get vehicle classes
        value = soup.find("select", {"name": "vehicle"})
        vehicles = value.find_all("option", selected=False)
        for vehicle in vehicles:
            vehicle_name = (vehicle.text).replace(" ", "").replace("\n", "")
            option = vehicle["value"]
            vehicle_class[option] = vehicle_name

        # get exit plazas
        for entry in entry_plaza.keys():
            payload = {}
            payload["entry"] = int(entry)
            payload["exit"] = -1
            payload["vehicle"] = 1
            url = "https://deldot.gov/public.ejs?command=PublicTollRateUS301"
            # resp = requests.post(url, data=payload)
            resp = make_post_request(url, headers=headers, payload=payload,max_retries=5,timeout=5,proxies=True)
            if resp is None:
                return None
            soup = BeautifulSoup(resp.text, "lxml")
            # soup = get_response(url, proxies=proxies)
            if soup is None:
                return None
            value = soup.find("select", {"name": "exit"})
            exits = value.find_all("option", selected=False)
            exit_lists = []
            for exit in exits:
                exit_name = (exit.text).replace(" ", "").replace("\n", "")
                option = exit["value"]
                exit_plaza[option] = exit_name
                exit_lists.append(option)

            entry_exit[entry] = exit_lists

        combined_dict = {**entry_plaza, **exit_plaza}

        # Create a DataFrame from the combined dictionary
        df = pd.DataFrame(list(combined_dict.items()), columns=["Plaza Num", "Plaza Name"])

        filename = f"plaza_delaware_us301.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_combination_generator(df):

    final = pd.DataFrame()
    element_list =[]
    element_keys = []
    for key in entry_exit.keys():

        from_loc_ids = [key]
        to_loc_ids = entry_exit[key]
        key_iterable_dict = {"from_loc_ids": from_loc_ids,
                            "to_loc_ids": to_loc_ids,
                            "vehicle_classes": vehicle_class.keys()}
        
        keys, iterables = zip(*key_iterable_dict.items())
        op = combinations_to_dict(element_list, element_keys, keys, iterables)
        temp_df= pd.DataFrame(op)
        final = pd.concat([final,temp_df], ignore_index=True)

    return final


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        comb_df = get_combination_generator(df)

        return rates_extractor(comb_df, storage, df)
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
        
        return rates_extractor(random_samples_df, storage, df)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None



def rates_extractor(comb_df, storage, df):
    value = 'table table-condensed'
    mile_to_title = dict(zip(df["Plaza Num"], df["Plaza Name"]))

    url = "https://deldot.gov/public.ejs?command=PublicTollRateUS301"
    headers = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
    'Cache-Control': 'max-age=0',
    'Connection': 'keep-alive',
    'Content-Type': 'application/x-www-form-urlencoded',
    'Cookie': 'WEBLROUTE0=.2; BIGipServer~DOT-ansible_migrated~dot_waf_prod=492904364.47873.0000; _gid=GA1.2.726114221.1698744083; TS01879d34=01761ac5deeb85439d294bbe1b0659699fe8576fd72acf831997212bcb9e8cd62335569dc7e91cefa467682b18feb0bd48a5c5d2f64cc9be7added6340be5660d223cdc5ad3ab477b65d8a8a67bf5a92309f056d3a; _gat_UA-8422512-1=1; _gat_gtag_UA_8422512_1=1; _ga_95QJ9QYP1J=GS1.1.1698744082.25.1.1698745001.0.0.0; _ga=GA1.1.1227860004.1697451590; TS36ca856f027=086434786fab200029de832bee402a59806a132828123020edb5d691c242e3a96fd3bec31a3e12e908a7ac5fe21130007da83600b2ec640e2d9fcc8a51d32a21be875673d7334a78f84e637e9d6a1a17d85a42513a84adfda5e28f539f7bc46a; TS01879d34=01761ac5de34d29ea0850e48bc5a4b41a28883ba836c18e42d31289340992c434ee70a14898c648f73e2a519b21573d36b66d52d152f951a3f7b1996b89ca25845bb511bc1772de5af7d48272ce1bd00c69cde0a52; TS36ca856f027=086434786fab200010b640789428c2bb51cc12370e87468b5495dee3a07eedc49c38313800035ebb08ae42444d113000c10d862f1b4d785dddd0046238cda86e0911f8b4f815c28ea3ab3bcc89c19db692709c257d1622e21a9894c87ae1f260',
    'Origin': 'https://deldot.gov',
    'Referer': 'https://deldot.gov/public.ejs?command=PublicTollRateUS301',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
    'sec-ch-ua': '"Chromium";v="118", "Google Chrome";v="118", "Not=A?Brand";v="99"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"macOS"'
    }


    combo_data = []

    async def process_combination(session,i,pbar):

        payload = f"entry={comb_df['from_loc_ids'][i]}&exit={comb_df['to_loc_ids'][i]}&vehicle={comb_df['vehicle_classes'][i]}"

        response = await make_async_post_request(
            session, url, response_type='text',payload=payload, headers=headers,use_proxy=True,max_retries=10,msg=value
        )

        if response is not None:
            soup = BeautifulSoup(response, "lxml")

            table = soup.find_all("table", {"class": "table table-condensed"})

      
            rows = table[0].find_all("tr")

            for row in rows[1:]:
                tds = row.find_all("td")

                payment_txt = tds[0].text

                tds_toll_rate = tds[1:]
                for td_toll_rate in tds_toll_rate:
                    data = {}
                    try:
                        toll_rate_txt = td_toll_rate.find_all("a").text
                    except:
                        toll_rate_txt = td_toll_rate.text
                    toll_rate_txt = " ".join(toll_rate_txt.split()).replace(";", ".")

                    data["entry"] = comb_df['from_loc_ids'][i]
                    data["exit"] = comb_df['to_loc_ids'][i]

                    data["start_plaza"] = mile_to_title[int(comb_df["from_loc_ids"][i])]
                    data["end_plaza"] = mile_to_title[int(comb_df["to_loc_ids"][i])]
                    data["vehicle"] = comb_df['vehicle_classes'][i]
                    data["payment"] = payment_txt
                    data["toll_rate"] = toll_rate_txt

                    combo_data.append(data)

        pbar.update(1)
        await asyncio.sleep(3)  
    
    async def track_progress():
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=False),
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=200),
        ) as session:
            tasks = []
        
            with tqdm(total=len(comb_df), desc="Processing") as pbar:
                for i in range(len(comb_df)):
                    task = process_combination(
                        session,i,pbar)
                    tasks.append(task)

                await asyncio.gather(*tasks)

    asyncio.run(track_progress())
    
    df_bronze_data = pd.DataFrame(combo_data)
    filename = f"bronze_data_delaware_us301.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df_bronze_data, filename)
    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_delaware_us301.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type="payment",
        vehicle_type="vehicle",
        entry_col="start_plaza",
        exit_col="end_plaza",
        rate_col= 'toll_rate',
        system_type="barrier"
    )

    df['rates'] = df['rates'].str.replace('$','')
    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_delaware_us301.csv"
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

