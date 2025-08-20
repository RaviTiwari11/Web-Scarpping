import base64
import importlib
import json
import os
import re
from datetime import datetime

import boto3
import gspread
import requests
from deepdiff import DeepDiff
from google.oauth2.service_account import Credentials
from pytz import timezone

S3_BUCKET = "dzone-data"
S3_CLIENT = boto3.client("s3")
GSHEET_CREDS = os.environ.get("GSHEET_CREDS")


def notify(message, url):
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    requests.request(
        "POST",
        url,
        headers=headers,
        data=json.dumps({"text": message}),
        timeout=100,
    )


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


def get_data_from_s3(key):
    response = S3_CLIENT.get_object(Bucket=S3_BUCKET, Key=key)
    json_data = response["Body"].read().decode("utf-8-sig")
    return json.loads(json_data)


def compare(key_list, key, group_by_key):
    check_json = get_data_from_s3(key_list[0])
    toll_json = get_data_from_s3(key_list[1])

    diff_dict = DeepDiff(
        toll_json,
        check_json,
        group_by=group_by_key,
        ignore_order=True,
        encodings=["utf-8-sig"],
        verbose_level=2,
    ).to_dict()

    if not diff_dict:
        return None, None

    fname1, fname2 = (
        key_list[0].split("/")[-1].split(".")[0],
        key_list[1].split("/")[-1].split(".")[0],
    )
    filename = f"{fname1}_{fname2}.json"
    cdn_path = load_data_to_s3(diff_dict, key, "comparisons", filename)
    cdn_url = f"https://d2ohtmkum4kkaq.cloudfront.net/{cdn_path.replace('location-checker-data/', '')}"

    notify_data = f's3 hashes are different for the two files - {" ".join(key_list)}. \nChanges in json files are available at \n{cdn_url}'
    return notify_data, cdn_url


def check_key_count(key, folder):
    prefix = f"{key}/{folder}"
    response = S3_CLIENT.list_objects(Bucket=S3_BUCKET, Prefix=prefix)
    key_list = [obj["Key"] for obj in response.get("Contents", [])]
    key_list = sorted(key_list, reverse=True)

    print(f"Files found from s3 - {folder} - {key_list}")
    return key_list[0] if key_list else None


def clean_s3_key(s3_key):
    if not s3_key:
        return None

    cleaned_string = re.sub(r"[^a-zA-Z0-9 ]", " ", s3_key)
    cleaned_string = re.sub("\s+", " ", cleaned_string).strip()

    cleaned_string = re.sub("\s", "_", cleaned_string)
    cleaned_string = re.sub("-", "_", cleaned_string)

    return cleaned_string.lower()


def load_data_to_s3(data, key, folder, filename=None):
    exec_date = datetime.now(timezone("Asia/Kolkata")).strftime("%Y_%m_%d")

    if not filename:
        filename = f"{key.split('/')[-1]}_{exec_date}.json"
    s3_key = f"{key}/{folder}/{filename}"

    body = json.dumps(data, ensure_ascii=False, indent=2)
    S3_CLIENT.put_object(Body=body, Bucket=S3_BUCKET, Key=s3_key)
    return s3_key


def get_locations(location_getter):
    return location_getter()


def get_module(script, script_path):
    spec = importlib.util.spec_from_file_location(script, script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, "get_locations")


def etl(event_dict):
    s3_root = event_dict["s3_root"]
    country = clean_s3_key(event_dict.get("country"))
    state = clean_s3_key(event_dict.get("state"))
    script = clean_s3_key(event_dict.get("script"))

    KEY = (
        f"{s3_root}/{country}/{state}/{script}"
        if state
        else f"{s3_root}/{country}/{script}"
    )

    script_path = f"src/py_files/{KEY.replace('location-checker-data/','')}.py"
    location_getter = get_module(script, script_path)
    group_by_key, locations = get_locations(location_getter)
    load_data_to_s3(locations, KEY, "check_data")

    toll_data = check_key_count(KEY, "toll_data")
    check_data = check_key_count(KEY, "check_data")
    key_list = [check_data, toll_data]

    if not toll_data:
        load_data_to_s3(locations, KEY, "toll_data")
        dump_logs(
            event_dict,
            status="Ran for the first time",
            new_file=f"https://d2ohtmkum4kkaq.cloudfront.net/{check_data.replace('location-checker-data/', '')}",
        )
        print(f"Ran for the first time {key_list}")

    else:
        notify_data, json_url = compare(key_list, KEY, group_by_key)

        if notify_data:
            load_data_to_s3(locations, KEY, "toll_data")
            notify(notify_data, event_dict["gchat_link"])
            dump_logs(
                event_dict,
                status="Change detected",
                new_file=f"https://d2ohtmkum4kkaq.cloudfront.net/{check_data.replace('location-checker-data/', '')}",
                old_file=f"https://d2ohtmkum4kkaq.cloudfront.net/{toll_data.replace('location-checker-data/', '')}",
                json_url=json_url,
            )
            print("Changes detected. Notifying the user")

        else:
            dump_logs(
                event_dict,
                status="No change detected",
            )
            print("No changes in the S3 hashes in files")
