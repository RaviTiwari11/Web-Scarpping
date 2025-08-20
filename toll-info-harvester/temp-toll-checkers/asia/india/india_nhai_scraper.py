import asyncio
import base64
import json
import os
import re
from datetime import datetime
from io import StringIO

import aiohttp
import boto3
import gspread
import pandas as pd
import requests
from bs4 import BeautifulSoup
from google.oauth2.service_account import Credentials

AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
BUCKET = "dzone-data"
GSHEET_CREDS = os.environ.get("GSHEET_CREDS")
GSHEET_URL = "https://docs.google.com/spreadsheets/d/117pFn_S43dD575XnDcKYvyzzZUVq37pUR4u7rJTMuSo/edit#gid=0"

S3_CLIENT = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
)


def write_df_to_s3_csv(dataframe, bucket_name, file_key):
    csv_buffer = StringIO()
    dataframe.to_csv(csv_buffer, index=False)

    try:
        S3_CLIENT.put_object(
            Bucket=bucket_name, Key=file_key, Body=csv_buffer.getvalue()
        )
        print(f"DataFrame successfully written to {bucket_name}/{file_key}")
    except Exception as e:
        print(f"Error writing DataFrame to S3: {e}")


def read_csv_from_s3(bucket_name, object_name):
    try:
        obj = S3_CLIENT.get_object(Bucket=bucket_name, Key=object_name)
        csv_data = obj["Body"].read().decode("utf-8")
        df = pd.read_csv(StringIO(csv_data))
        return df
    except Exception as e:
        print(f"Error reading CSV from S3: {e}")
        return None


def fetch_files(bucket_name, folder_path):
    try:
        objects = S3_CLIENT.list_objects_v2(Bucket=bucket_name, Prefix=folder_path)[
            "Contents"
        ]
        files = [obj["Key"] for obj in objects if obj["Key"].endswith(".csv")]

        def extract_date(filename):
            match = re.search(r"\d{4}-\d{2}-\d{2}", filename)
            if match:
                return match.group(0)
            else:
                return None

        files = sorted(files, key=lambda x: extract_date(x))

        previous_file_path = files[-2]
        current_file_path = files[-1]
        return previous_file_path, current_file_path
    except Exception as e:
        print(f"Error fetching files from S3: {e}")
        return None, None


def get_plaza_dict(response):
    html_string = response["d"]
    soup = BeautifulSoup(html_string, "html.parser")
    table = soup.find("table")

    df_list = pd.read_html(str(table))
    df = df_list[0]
    df.columns = [
        "Sr No.",
        "State",
        "NH-No.",
        "Toll Plaza Name",
        "Toll Plaza Location",
        "Section / Stretch",
    ]
    name_list = df["Toll Plaza Name"].tolist()

    # Extract text from <a> tags and add as a new column
    id_list = [re.findall(r"\((\d+)\)", str(a))[0] for a in soup.find_all("a")]

    plaza_dict = {id_list[i]: name_list[i] for i in range(len(id_list))}
    plaza_dict = dict(sorted(plaza_dict.items(), key=lambda x: int(x[0])))

    return plaza_dict


def notify(notify_dict):
    url = "https://chat.googleapis.com/v1/spaces/AAAA2fcBc1w/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=deu_T3sXNRfi8S3E-io6BAuRT99uMLSbedO2gg8Rg_w"
    headers = {"Content-Type": "application/json; charset=UTF-8"}

    requests.request(
        "POST", url, headers=headers, data=json.dumps(notify_dict), timeout=200
    )


def write_to_gsheet(message, previous_file_path, current_file_path):
    scopes = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    credentials_data = json.loads(base64.b64decode(GSHEET_CREDS).decode("utf-8"))
    credentials = Credentials.from_service_account_info(credentials_data, scopes=scopes)
    client = gspread.authorize(credentials)

    spreadsheet = client.open("toll-checker-logs-asia")
    worksheet = spreadsheet.worksheet("rate-logs")

    logs_data = [
        datetime.today().strftime("%-m/%-d/%Y"),
        22,
        "India",
        "NHAI",
        "NH",
        "https://tis.nhai.gov.in/tollplazasataglance.aspx?language=en#",
        message,
        current_file_path,
        previous_file_path,
        None,
        None,
    ]
    worksheet.insert_row(logs_data, 2, value_input_option="USER_ENTERED")


def comparison(previous_file_path, current_file_path, current_date):
    previous_df = read_csv_from_s3(BUCKET, previous_file_path)
    current_df = read_csv_from_s3(BUCKET, current_file_path)
    current_date = datetime.today().strftime("%Y-%m-%d")

    if previous_df.shape == current_df.shape:
        df_diff = previous_df.compare(current_df)
        if len(df_diff) == 0:
            message = "NHAI scraper: No change in toll data"
            print(f"{message}")
            write_to_gsheet(message, previous_file_path, current_file_path)
            notify({"text": f"{message}"})

        else:
            # renaming columns to appropriate names
            df_diff.columns = df_diff.columns.set_levels(
                ["previous_df", "current_df"], level=1
            )

            # flattening the multi-index
            df_diff.columns = ["_".join(col).strip() for col in df_diff.columns.values]

            # saving the difference file
            file_key = f"temp-toll-checker-data/india/toll-difference/toll-difference-{current_date}.csv"
            write_df_to_s3_csv(df_diff, BUCKET, file_key)

            message = f"NHAI scraper: Difference file saved to toll-difference-{current_date}.csv"
            write_to_gsheet(message, previous_file_path, current_file_path)
            notify({"text": f"{message}"})
            print(f"{message}")

    else:
        message = "NHAI scraper: Plazas might be added/removed."
        print(f"{message}")
        write_to_gsheet(message, previous_file_path, current_file_path)
        notify({"text": f"{message}"})

    return


async def fetch_plaza_data(plaza_id, plaza_name):
    async with aiohttp.ClientSession() as session:
        print(f"Working on id -- {plaza_id}")
        url = "https://tis.nhai.gov.in/TollPlazaService.asmx/GetTollPlazaByIdForPc"
        payload = {"TollId": str(plaza_id)}
        try:
            async with session.post(url, json=payload) as response:
                response_data = await response.json()
                html_string = response_data.get("d", "")
                if not html_string:
                    print(f"HTML string not found in response for id: {plaza_id}")
                else:
                    soup = BeautifulSoup(html_string, "html.parser")
                    table = soup.find("table")
                    if table is None:
                        print(f"No table found in the HTML for id: {plaza_id}")
                    else:
                        df_list = pd.read_html(str(table))
                        if not df_list:
                            print(
                                f"No DataFrame found in the HTML table for id: {plaza_id}"
                            )
                        else:
                            df = df_list[0]
                            df.dropna(how="all", inplace=True)
                            df["Plaza_name"] = plaza_name
                            df["Plaza id"] = plaza_id
                            column_order = [
                                "Plaza_name",
                                "Plaza id",
                                "Type of vehicle",
                                "Single Journey",
                                "Return Journey",
                                "Monthly Pass",
                                "Commercial Vehicle Registered within the district of plaza",
                            ]
                            df = df[column_order]
                            return df
        except Exception as e:
            print(f"An error occurred while processing plaza id {plaza_id}: {e}")
            return None


async def main():
    # Getting plaza ids and names
    url = "https://tis.nhai.gov.in/TollPlazaService.asmx/GetTollPlazaInfoGrid"
    payload = {"TollName": ""}
    response = requests.post(url, json=payload).json()

    plaza_dict = get_plaza_dict(response)

    # Getting data for each plaza using async
    toll_rates_df = pd.DataFrame()
    tasks = []

    for plaza_id, plaza_name in plaza_dict.items():
        task = asyncio.create_task(fetch_plaza_data(plaza_id, plaza_name))
        tasks.append(task)
    data = await asyncio.gather(*tasks)

    # Storing the csv file into s3
    toll_rates_df = pd.concat(data)
    current_date = datetime.today().strftime("%Y-%m-%d")
    file_key = f"temp-toll-checker-data/india/toll-data/toll-rates-{current_date}.csv"

    write_df_to_s3_csv(toll_rates_df, BUCKET, file_key)

    # Comparing toll dataframes
    folder_path = "temp-toll-checker-data/india/toll-data"
    previous_file_path, current_file_path = fetch_files(BUCKET, folder_path)
    comparison(previous_file_path, current_file_path, current_date)


if __name__ == "__main__":
    asyncio.run(main())
