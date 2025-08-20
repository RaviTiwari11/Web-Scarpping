from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import aiohttp
import asyncio
import pandas as pd

import random
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import combinations_to_dict, make_post_request, make_get_request
from utils.storage import *
from utils.common import make_async_post_request

from bs4 import BeautifulSoup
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
        print("WORKING ON DELAWARE SR1")
        storage = get_storage(Path(__file__))

        
        global entry_plaza
        global exit_plaza
        global vehicle_class
        global entry_exit

        url = "https://deldot.gov/public.ejs?command=PublicTollRateCalc"


        headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
            'Cache-Control': 'max-age=0',
            'Connection': 'keep-alive',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Cookie': 'WEBLROUTE0=.1; BIGipServer~DOT-ansible_migrated~dot_waf_prod=392175532.47873.0000; _gid=GA1.2.1780525182.1697451590; TS01879d34=01761ac5de9f2d49622f1cc806e6b04c85528ee7927fc1e26832ea501a1a8eec98f97365db6f0072e94546ab826ab406c236f1402bc1ddf8cd96584df2911588108af1a5390257bcbd71fee0e30ef971c5e83be317; _ga_95QJ9QYP1J=GS1.1.1697600537.13.1.1697600640.0.0.0; _ga=GA1.2.1227860004.1697451590; TS36ca856f027=086434786fab2000f787c83a64cce6fdf68606edd0ca4d51390f01f551f6e2db9ea8c2ff1ba8713a0832ebadd71130009d87e50937c7d86869f5e492467124ae41489d3c6ea36c0c7bdd5ab9ec23a501b8fc5b8bf124d54d9f07d92e2160e6aa; TS01879d34=01761ac5de08400b49c83a40f5864bba9393331cece81ade0552f23ee65dba52f7b5a5205f4720864d086ed381ae174077080ad5fa6a1436c1134b318fab05b66223c5c78952942fca2a21b706d522fa23a3c86a39; TS36ca856f027=086434786fab2000479500510e33c28dea6f194dd793a04c4a549e9920770cad1414d4348ad4709e08b62a68a711300085659714daf7aa5a989001c906306b7408624ec72a7498bc5c3be3ca598c325294b883d915990b8e2b03165671d18981',
            'Origin': 'https://deldot.gov',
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
      
        resp = make_get_request(url, headers=headers,proxies=True,max_retries=5,timeout=5)
        soup = BeautifulSoup(resp.text, "lxml")

        if soup is None:
            return None

        # get entry plazas
        value = soup.find("select", {"name": "entry"})
        retry = 0
        while value is None and retry < 3:
            retry += 1
            time.sleep(5)
            resp = make_get_request(url, headers=headers,proxies=True,max_retries=5,timeout=5)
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
            url = "https://deldot.gov/public.ejs?command=PublicTollRateCalc"
            
            resp = make_post_request(url, headers=headers, payload=payload,proxies=True,timeout=5,max_retries=5)
            if resp is None:
                return None
            soup = BeautifulSoup(resp.text, "lxml")
        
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

        df = pd.DataFrame(list(combined_dict.items()), columns=["Plaza Num", "Plaza Name"])

        filename = f"plaza_delaware_SR1.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_combination_generator(df):
    final = pd.DataFrame()
    element_list = []
    element_keys = []
    for key in entry_exit.keys():
        from_loc_ids = [key]
        to_loc_ids = entry_exit[key]
        key_iterable_dict = {
            "from_loc_ids": from_loc_ids,
            "to_loc_ids": to_loc_ids,
            "vehicle_classes": vehicle_class.keys(),
        }

        keys, iterables = zip(*key_iterable_dict.items())
        op = combinations_to_dict(element_list, element_keys, keys, iterables)
        temp_df = pd.DataFrame(op)
        final = pd.concat([final, temp_df], ignore_index=True)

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

    url = "https://deldot.gov/public.ejs?command=PublicTollRateCalc"
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
        'Cache-Control': 'max-age=0',
        'Connection': 'keep-alive',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'WEBLROUTE0=.1; BIGipServer~DOT-ansible_migrated~dot_waf_prod=392175532.47873.0000; _gid=GA1.2.1780525182.1697451590; TS01879d34=01761ac5de9f2d49622f1cc806e6b04c85528ee7927fc1e26832ea501a1a8eec98f97365db6f0072e94546ab826ab406c236f1402bc1ddf8cd96584df2911588108af1a5390257bcbd71fee0e30ef971c5e83be317; _ga_95QJ9QYP1J=GS1.1.1697600537.13.1.1697600640.0.0.0; _ga=GA1.2.1227860004.1697451590; TS36ca856f027=086434786fab2000f787c83a64cce6fdf68606edd0ca4d51390f01f551f6e2db9ea8c2ff1ba8713a0832ebadd71130009d87e50937c7d86869f5e492467124ae41489d3c6ea36c0c7bdd5ab9ec23a501b8fc5b8bf124d54d9f07d92e2160e6aa; TS01879d34=01761ac5de08400b49c83a40f5864bba9393331cece81ade0552f23ee65dba52f7b5a5205f4720864d086ed381ae174077080ad5fa6a1436c1134b318fab05b66223c5c78952942fca2a21b706d522fa23a3c86a39; TS36ca856f027=086434786fab2000479500510e33c28dea6f194dd793a04c4a549e9920770cad1414d4348ad4709e08b62a68a711300085659714daf7aa5a989001c906306b7408624ec72a7498bc5c3be3ca598c325294b883d915990b8e2b03165671d18981',
        'Origin': 'https://deldot.gov',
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

            for row in rows[1:5]:
                rate_list =[]
                
                tds = row.find_all("td")

                payment_txt = tds[0].text

                tds_toll_rate = tds[1:]
                for td_toll_rate in tds_toll_rate:
                    
                    try:
                        toll_rate_txt = td_toll_rate.find_all("a").text
                    except:
                        toll_rate_txt = td_toll_rate.text
                    toll_rate_txt = " ".join(toll_rate_txt.split()).replace(";", ".")
                    rate_list.append(toll_rate_txt)
                data = {}
                data["entry"] = comb_df['from_loc_ids'][i]
                data["exit"] = comb_df['to_loc_ids'][i]

                data["start_plaza"] = mile_to_title[int(comb_df['from_loc_ids'][i])]
                data["end_plaza"] = mile_to_title[int(comb_df['to_loc_ids'][i])]
                data["vehicle"] = comb_df['vehicle_classes'][i]
                data["payment"] = payment_txt
                data["weekday_rate"] = rate_list[0]
                data["weekend_rate"] = rate_list[1]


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
    df_bronze_data.sort_values(by=["vehicle", "entry", "exit"],inplace=True)
    filename = f"bronze_data_delaware_SR1.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(df_bronze_data, filename)
    return fp



def transform_to_silver_data(bronze_data,i):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_delaware_SR1_{i}.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_data(
        input_file=bronze_data,
        payment_type="payment",
        vehicle_type="vehicle",
        entry_col="start_plaza",
        exit_col="end_plaza",
        rate_col=i,
        system_type="ticketsystem",
    )

    df['rates'] = df['rates'].str.replace('$', '')

    df['rates'].fillna('-1',inplace=True)

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data,i):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_delaware_SR1_{i}.csv"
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
        week_list = ['weekday_rate','weekend_rate']
        print("Tranforming bronze data to gold data...")
        for i in week_list:
            silver_data = transform_to_silver_data(bronze_data,i)
            transform_to_gold_data(silver_data,i)
            print("O/D matrix created successfully..")
    except Exception as e:
        print(f"An error occurred in the transform function: {e}") 















