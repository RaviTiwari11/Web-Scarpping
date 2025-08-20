import base64
import json
import os
from datetime import datetime

import gspread
import pandas as pd
import requests
import yaml
from google.oauth2.service_account import Credentials
from pytz import timezone

GSHEET_CREDS = os.environ.get("GSHEET_CREDS")


def notify(message):
    url = "https://chat.googleapis.com/v1/spaces/AAAAmTsloBQ/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=tIclk1Wd5LnqWiavRcBVQ0m2qJwMi4kNL7zhfKZZ4Ng"
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    requests.request(
        "POST",
        url,
        headers=headers,
        data=json.dumps({"text": message}),
        timeout=100,
    )


def get_logs(spreadsheet_title, spreadsheet_name):
    scopes = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    credentials_data = json.loads(base64.b64decode(GSHEET_CREDS).decode("utf-8"))
    credentials = Credentials.from_service_account_info(credentials_data, scopes=scopes)
    client = gspread.authorize(credentials)

    spreadsheet = client.open(spreadsheet_title)
    worksheet = spreadsheet.worksheet(spreadsheet_name)
    return pd.DataFrame(worksheet.get_all_records())


def log_handler(event, context):
    with open("parent_config.yml", "r", encoding="utf-8") as file:
        parent_config_data = yaml.safe_load(file)

    log_date = datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y")
    log_dict_merged = {}

    for region, config in parent_config_data.items():
        df = get_logs(config["gsheet_title"], config["gsheet_name"])
        df = df.loc[df["date"] == log_date]

        log_dict = df.groupby("status")["id"].count().to_dict()
        sorted_log_dict = dict(
            sorted(log_dict.items(), key=lambda item: item[1], reverse=True)
        )
        log_dict_merged[region] = sorted_log_dict

    status = ["Change detected", "Failed"]
    message = f"Date: {log_date}\n"
    for region, log in log_dict_merged.items():
        message = message + f"\nRegion: {region}\n"
        for key, value in log.items():
            temp_str = f"{key}: {value}\n"
            message = message + temp_str

        if any([i in status for i in log.keys()]):
            temp_str = f"GSheet link: {parent_config_data[region]['gsheet_link']}\n"
            message = message + temp_str

    notify(message)
