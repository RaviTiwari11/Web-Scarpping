import asyncio
import base64
import json
import os
from datetime import datetime

import boto3
import gspread
import requests
from deepdiff import DeepDiff
from google.oauth2.service_account import Credentials
from pytz import timezone

from utils import clean_s3_key, with_exponential_backoff

from .extractors import get_extractor
from .loaders import get_loader
from .loggers import get_logger
from .proxy import run_proxy_getter
from .response_getters import get_url_response
from .transformers import get_tranformer

S3_BUCKET = "temp-dzone-data"
S3_CLIENT = boto3.client("s3")
GSHEET_CREDS = os.environ.get("GSHEET_CREDS")

logger = get_logger()


def download_s3_json(key):
    logger.info(f"Downloading {key}")
    response = S3_CLIENT.get_object(Bucket=S3_BUCKET, Key=key)
    json_data = response["Body"].read().decode("utf-8")
    data_dict = json.loads(json_data)
    logger.info(f"Downloaded {key}")
    return data_dict


def json_comparator(file1, file2, folder):
    logger.info("Comparing json files")
    # data_bucket = S3Bucket.load("s3-conn")
    f1 = download_s3_json(file1)
    f2 = download_s3_json(file2)
    diff_dict = DeepDiff(f2, f1, ignore_order=True, verbose_level=2).to_dict()

    if diff_dict:
        fname1, fname2 = (
            file1.split("/")[-1].split(".")[0],
            file2.split("/")[-1].split(".")[0],
        )
        key = f"{folder}/comparisons/{fname1}_{fname2}.json"
        S3_CLIENT.put_object(
            Body=json.dumps(diff_dict, indent=2),
            Bucket=S3_BUCKET,
            Key=key,
        )

        cdn_url = f"https://d1fsrc8ghfpu2q.cloudfront.net/{folder.replace('toll-checker-data/', '')}/comparisons/{fname1}_{fname2}.json"

        return cdn_url
    return None


# @task
def get_proxy(URL):
    proxy = asyncio.run(run_proxy_getter(URL))
    return proxy


# @task
def get_response(url_params, proxy_server):
    logger.info("Getting response")
    logger.info(f"Params: {url_params}")
    response = get_url_response(url_params, proxy_server)
    logger.info("Got response")
    return response


# @task
def extract_data(response, extractor_params):
    logger.info("Extracting data")
    logger.info(f"Params: {extractor_params}")
    extractor = get_extractor(extractor_params, response)
    output = extractor.extract_data()
    logger.info("Data extracted")
    return output


# @task
def transform_data(output, transformer_params):
    logger.info("Transforming data")
    logger.info(f"Params: {transformer_params}")
    transformer = get_tranformer(transformer_params, output)
    transformed_data = transformer.transform_data()
    logger.info("Data transformed")
    return transformed_data


# @task
def load_data_to_s3(transformed_data, loader_params, key, folder):
    logger.info("Loading data to s3")
    logger.info(f"Params: {loader_params}")
    loader_type = loader_params["type"]
    loader_ext = loader_params["ext"]
    exec_date = datetime.now(timezone("Asia/Kolkata")).strftime("%Y_%m_%d")
    filename = key.split("/")[-1]
    s3_key = f"{key}/{folder}/{filename}_{exec_date}.{loader_ext}"
    logger.info(s3_key)
    loader = get_loader(loader_type, transformed_data, S3_CLIENT, S3_BUCKET, s3_key)
    loader.load_data()
    logger.info("Loaded data to s3")


def delete_todays_data(loader_params, key, folder):
    logger.info("Deleting todays data from s3")
    loader_ext = loader_params["ext"]
    exec_date = datetime.now(timezone("Asia/Kolkata")).strftime("%Y_%m_%d")
    filename = key.split("/")[-1]
    s3_key = f"{key}/{folder}/{filename}_{exec_date}.{loader_ext}"
    logger.info(s3_key)
    S3_CLIENT.delete_object(Bucket=S3_BUCKET, Key=s3_key)
    logger.info("Deleted todays data from s3")


# @task
def check_key_count(key, folder):
    prefix = f"{key}/{folder}"
    response = S3_CLIENT.list_objects(Bucket=S3_BUCKET, Prefix=prefix)
    key_list = [obj for obj in response.get("Contents", [])]
    # road_list = list(filter(lambda x: key in x["Key"], key_list))
    key_list = sorted(key_list, key=lambda x: x["Key"], reverse=True)
    logger.info(f"Files found for {prefix}: {len(key_list)}")
    return key_list[0] if key_list else None


# @task
def compare(key_list, folder):
    logger.info("Comparing data")
    keys = [i["Key"] for i in key_list]
    etag = [i["ETag"] for i in key_list]

    if len(set(etag)) != 1:
        if any([i for i in keys if "json" in i]):
            url = json_comparator(keys[0], keys[1], folder)
            if url:
                text_string = f"s3 hashes are different for the two files - {' '.join(keys)}. \nChanges in json files are available at \n{url}"
                notify_data = {"text": text_string}
                return notify_data, url
            return None, None
        else:
            text_string = (
                f"s3 hashes are different for the two files - {' '.join(keys)}"
            )
            notify_data = {"text": text_string}
            return notify_data, None
    return None, None


# @task
def notify(notify_dict, url):
    logger.info("Sending notification to GChat")
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    response = requests.request(
        "POST", url, headers=headers, data=json.dumps(notify_dict)
    )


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


@with_exponential_backoff(max_retries=5, base_delay=1)
def etl(event_dict):
    URL = event_dict["val_dict"]["url_params"]["url"]
    url_params = event_dict["val_dict"].get("url_params")
    extractor_params = event_dict["val_dict"].get("extractor_params")
    transformer_params = event_dict["val_dict"].get("transformer_params")
    if not transformer_params.get("kwargs"):
        transformer_params["kwargs"] = {}
    loader_params = event_dict["val_dict"].get("loader_params")

    s3_root = event_dict["config_dict"]["s3_root"]
    country = clean_s3_key(event_dict["val_dict"].get("country"))
    state = clean_s3_key(event_dict["val_dict"].get("state"))
    road_name = clean_s3_key(event_dict["val_dict"].get("road_name"))

    KEY = (
        f"{s3_root}/{country}/{state}/{road_name}"
        if state
        else f"{s3_root}/{country}/{road_name}"
    )

    # url_kwargs = url_params.get("kwargs")
    # proxy_server = None

    # if "linux" not in platform.system().lower():
    #     if url_kwargs and url_kwargs.get("proxy"):
    #         proxy_server = get_proxy(URL)
    #         transformer_params["kwargs"].update({"proxy_server": proxy_server})

    # if url_kwargs and url_kwargs.get("proxy_prd"):
    #     proxy_server = "http://lapjokcw-US-rotate:4g0gx9z364al@p.webshare.io:80/"
    #     transformer_params["kwargs"].update({"proxy_server": proxy_server})

    proxy_server = "http://lapjokcw-US-rotate:4g0gx9z364al@p.webshare.io:80/"
    transformer_params["kwargs"].update({"proxy_server": proxy_server})

    delete_todays_data(loader_params, KEY, "toll_data")
    response = get_response(url_params, proxy_server)
    extracted_data = extract_data(response, extractor_params)
    transformed_data = transform_data(extracted_data, transformer_params)
    load_data_to_s3(transformed_data, loader_params, KEY, "check_data")

    toll_data = check_key_count(KEY, "toll_data")
    check_data = check_key_count(KEY, "check_data")
    key_list = [check_data, toll_data]

    if not toll_data:
        logger.info("Status: Ran for the first time")
        load_data_to_s3(transformed_data, loader_params, KEY, "toll_data")
        dump_logs(
            event_dict,
            log_date=datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y"),
            status="Ran for the first time",
            new_file=f"https://d1fsrc8ghfpu2q.cloudfront.net/{check_data['Key'].replace('toll-checker-data/', '')}",
        )

    else:
        notify_data, json_url = compare(key_list, KEY)

        if notify_data:
            logger.info("Status: Change detected")
            load_data_to_s3(transformed_data, loader_params, KEY, "toll_data")
            notify(notify_data, event_dict["config_dict"]["gchat_link"])
            dump_logs(
                event_dict,
                log_date=datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y"),
                status="Change detected",
                new_file=f"https://d1fsrc8ghfpu2q.cloudfront.net/{check_data['Key'].replace('toll-checker-data/', '')}",
                old_file=f"https://d1fsrc8ghfpu2q.cloudfront.net/{toll_data['Key'].replace('toll-checker-data/', '')}",
                json_url=json_url,
            )
        else:
            logger.info("Status: No change detected")
            dump_logs(
                event_dict,
                log_date=datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y"),
                status="No change detected",
            )


for i in range(0,11):
    print(i)