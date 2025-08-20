from app.config import set_config_variable, ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import json
import pandas as pd
import requests
from prefect import flow, task
from utils.storage import get_storage
import gspread
# from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
import os
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
import base64

load_dotenv()
current_date = datetime.now().date()
formatted_date = current_date.strftime("%m/%d/%Y")

GSHEET_CREDS = os.getenv("GSHEET_CREDS")
# creds_dict = json.loads(creds_json)
# creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict,scope)
# client = gspread.authorize(creds)



@task
def extract_combinations(extractor):
    return extractor()


@task
def get_rates(extracted_file, rate_getter):
    return rate_getter(extracted_file)


@task
def get_random_rates(extracted_file, rate_getter):
    return rate_getter(extracted_file)


@task
def transform(rate_file, transformer):
    return transformer(rate_file)


@flow(validate_parameters=False)
def download_tolls(extractor, rate_getter, transformer):
    transform(
        get_rates(extract_combinations(extractor), rate_getter),
        transformer,
    )


@task
def comparator(toll_df, check_df, storage):
    diff_df = pd.merge(toll_df, check_df, indicator=True, how="outer")

    diff_df = diff_df[diff_df["_merge"] == "right_only"]
    if not diff_df.empty:
        file_name = "comparison.csv"
        print("changes in the file")
        storage.write_csv(diff_df, file_name)
    else:
        print('no changes')
    return not diff_df.empty
    


def notify(notify_dict):
    url = "https://chat.googleapis.com/v1/spaces/AAAA4IdjFPs/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=KmpUbPErnXJt54N47fes_HXOestV2FmTXX_xy2o9Ebo"
    headers = {"Content-Type": "application/json; charset=UTF-8"}

    requests.request(
        "POST", url, headers=headers, data=json.dumps(notify_dict), timeout=200
    )


def notify_to_google_sheet(file_name, notify_text, sheet_name= 'download-tolls-logs'):
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    credentials_data = json.loads(base64.b64decode(GSHEET_CREDS).decode("utf-8"))
    credentials = Credentials.from_service_account_info(credentials_data, scopes=scope)
    client = gspread.authorize(credentials)
    
    sheet = client.open("toll-checker-logs-north-america").worksheet(sheet_name)
    sheet.insert_row([formatted_date,file_name, notify_text], 2)

@flow(validate_parameters=False)
def check_toll(extractor, random_rate_getter, rate_getter, transformer, file_path):
    storage = get_storage(file_path)
    toll_df = storage.get_recent_data()
    if toll_df is None:
        print("No entries in the folder")
        download_tolls(extractor, rate_getter, transformer)
        notify({"text": f"Toll data download completed  - {file_path.stem}"})
        return None
    
    set_config_variable("CHECK")
    storage.update_storage_path()
    extracted = extract_combinations(extractor)
    rates = get_random_rates(extracted, random_rate_getter)
    transform(rates, transformer)

    check_df = storage.get_recent_data()
    output = comparator(toll_df, check_df, storage)
    if output:
        set_config_variable("DOWNLOAD")
        # notify({"text": f"Changes detected in the toll rates - {file_path.stem}"})
        notify_text = f"Changes detected in the toll rates - {file_path.stem}"
        notify({"text": notify_text})
        notify_to_google_sheet(file_path.stem, notify_text)
        download_tolls(extractor, rate_getter, transformer)
    else:
        # notify({"text": f"No Changes in the toll rates - {file_path.stem}"})
        notify_text = f"No Changes in the toll rates - {file_path.stem}"
        notify({"text": notify_text})
        notify_to_google_sheet(file_path.stem, notify_text)
        set_config_variable("DOWNLOAD")