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


def dump_logs(event_dict, status, markers=None, kml_url=None, error=None):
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
        event_dict["id"],
        event_dict["region"],
        event_dict["country"],
        status,
        markers,
        kml_url,
        error,
    ]
    worksheet.insert_row(logs_data, 2)


def notify(message):
    url = "https://chat.googleapis.com/v1/spaces/AAAA2GU9Vog/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=dLU8atc9kKKj5BI5v-phGPFT9Yg4vXv90_knputjJHo"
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
        print(f"working on id - {event['id']} - {event['country']}")
        etl(event)
    except Exception as e:
        print(e)
        message = (
            f"OSM check for the country - {event['country']} failed.\nError is {e}\n"
        )
        notify(message)
        dump_logs(
            event,
            status="Failed",
            error=str(e),
        )
