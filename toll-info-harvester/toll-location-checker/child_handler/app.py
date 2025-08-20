import base64
import json
import os
from datetime import datetime

import gspread
import requests
from google.oauth2.service_account import Credentials
from pytz import timezone
from src.etl_flow import etl

GSHEET_CREDS = os.environ.get("GSHEET_CREDS")


def dump_logs(
    event_dict, status, new_file=None, old_file=None, json_url=None, error=None
):
    scopes = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    credentials_data = json.loads(base64.b64decode(GSHEET_CREDS).decode("utf-8"))
    credentials = Credentials.from_service_account_info(credentials_data, scopes=scopes)
    client = gspread.authorize(credentials)

    spreadsheet = client.open(event_dict["gsheet_title"])
    worksheet = spreadsheet.worksheet(event_dict["gsheet_name"])

    logs_data = [
        datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y"),
        event_dict.get("id"),
        event_dict.get("country"),
        event_dict.get("state"),
        event_dict.get("script"),
        status,
        new_file,
        old_file,
        json_url,
        error,
    ]
    worksheet.insert_row(logs_data, 2)


def notify(message, url):
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    requests.request(
        "POST",
        url,
        headers=headers,
        data=json.dumps({"text": message}),
        timeout=100,
    )


def child_handler(event, context):
    print(event)
    try:
        print(
            f"working on id - {event['id']} -  {event['country']} - {event['script']}"
        )
        etl(event)
    except Exception as e:
        print(e)
        message = f"Toll location check for the script - {event['script']} failed.\nError is {e}\n"
        notify(message, event["gchat_link"])
        dump_logs(
            event,
            status="Failed",
            error=str(e),
        )
