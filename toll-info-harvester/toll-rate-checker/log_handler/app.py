import base64
import json
import os
from datetime import datetime

import gspread
import pandas as pd
import requests
import yaml
from croniter import croniter
from google.oauth2.service_account import Credentials
from pytz import timezone

GSHEET_CREDS = os.environ.get("GSHEET_CREDS")


def notify(notify_dict, url):
    headers = {"Content-Type": "application/json; charset=UTF-8"}

    print("inside notify")

    response = requests.request(
        "POST", url, headers=headers, data=json.dumps(notify_dict)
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


def check_cron(event_datetime, cron_string):
    print(f"Cron string: {cron_string}")
    cron = croniter(cron_string)
    return event_datetime.time() == cron.get_next(datetime).time()


def get_config(event):
    with open("config.yml", "r", encoding="utf-8") as file:
        config_data = yaml.safe_load(file)
    if event.get("config_region"):
        return event["config_region"], config_data[event["config_region"]]

    event_time = event["time"]
    print(f"Event time: {event_time}")
    event_datetime = datetime.strptime(event_time, "%Y-%m-%dT%H:%M:%SZ")
    print(f"Event datetime: {event_datetime}")

    for key, value in config_data.items():
        if check_cron(event_datetime, value["cron_string"]):
            return key, value
    return "us_canada", config_data["us_canada"]


def log_handler(event, context):
    region, config_dict = get_config(event)
    print(f"Working on {region}")

    log_date = datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y")
    df = get_logs(config_dict["gsheet_title"], config_dict["gsheet_name"])

    df = df.loc[df["date"] == log_date]
    log_dict = df.groupby("status")["id"].count().to_dict()
    sorted_log_dict = dict(
        sorted(log_dict.items(), key=lambda item: item[1], reverse=True)
    )

    message = f"Date: {log_date}\nRegion: {region}\n"
    for key, value in sorted_log_dict.items():
        temp_str = f"{key}: {value}\n"
        message = message + temp_str
    temp_str = f"Total: {sum(sorted_log_dict.values())}\n"
    message = message + temp_str

    temp_str = f"GSheet link: {config_dict['gsheet_link']}"
    message = message + temp_str
    notify_dict = {"text": message}
    notify(notify_dict, config_dict["gchat_link"])
