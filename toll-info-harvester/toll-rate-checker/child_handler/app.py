import base64
import json
import os
from datetime import datetime

import gspread
import requests
from google.oauth2.service_account import Credentials
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from pytz import timezone

from src.etl_flow import etl
from src.loggers import event_country_var, event_id_var, event_region_var, get_logger
from utils import with_exponential_backoff

logger = get_logger()

GSHEET_CREDS = os.environ.get("GSHEET_CREDS")


@with_exponential_backoff(max_retries=5, base_delay=1)
def dump_logs(
    event_dict, log_date, status, new_file=None, old_file=None, json_url=None, err=None
):
    logger.info("Dumping logs to GSheet")

    scopes = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    credentials_data = json.loads(base64.b64decode(GSHEET_CREDS).decode("utf-8"))
    credentials = Credentials.from_service_account_info(credentials_data, scopes=scopes)
    client = gspread.authorize(credentials)

    spreadsheet = client.open(event_dict["config_dict"]["gsheet_title"])
    worksheet = spreadsheet.worksheet(event_dict["config_dict"]["gsheet_name"])

    logs_data = [
        log_date,
        event_dict["val_dict"].get("id"),
        event_dict["val_dict"].get("country"),
        event_dict["val_dict"].get("state"),
        event_dict["val_dict"].get("road_name"),
        event_dict["val_dict"]["url_params"]["url"],
        status,
        new_file,
        old_file,
        json_url,
        err,
    ]
    worksheet.insert_row(logs_data, 2, value_input_option="USER_ENTERED")


def notify(notify_dict, url):
    logger.info("Sending notification to GChat")
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    response = requests.request(
        "POST", url, headers=headers, data=json.dumps(notify_dict)
    )


def child_handler(event, context):
    event_region_var.set(event["region"])
    event_id_var.set(event["val_dict"]["id"])
    event_country_var.set(event["val_dict"]["country"])

    logger.info("Child lambda triggered")
    logger.info(f"Event passed: {event}")

    try:
        logger.info(f"Triggering ETL for id - {event['val_dict']['id']}")
        etl(event)
    except PlaywrightTimeoutError as err:
        logger.info("Status: Failed")
        logger.error(err)
        err_str = str(err).split("\n=", maxsplit=1)[0].capitalize()
        message = {
            "text": f"Toll Check for the road name - {event['val_dict']['url_params']['url']} failed.\nError is {err_str}\n"
        }
        notify(message, event["config_dict"]["gchat_link"])
        dump_logs(
            event,
            log_date=datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y"),
            status="Failed",
            err=err_str,
        )
    except Exception as e:
        logger.info("Status: Failed")
        logger.error(e)
        message = {
            "text": f"Toll Check for the road name - {event['val_dict']['url_params']['url']} failed.\nError is {e}\n"
        }
        notify(message, event["config_dict"]["gchat_link"])
        dump_logs(
            event,
            log_date=datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y"),
            status="Failed",
            err=str(e),
        )
    finally:
        logger.info(f"Completed ETL for id - {event['val_dict']['id']}")
