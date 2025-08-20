import base64
import datetime
import json
import os
import re
import boto3
import gspread
import pandas as pd
import requests
from bs4 import BeautifulSoup
from google.oauth2.service_account import Credentials
from typing import Tuple, List, Dict, Any
import numpy as np

with open("temp-toll-checkers/asia/singapore/config.json") as config_file:
    config = json.load(config_file)

bucket_name = config["AWS_BUCKET_NAME"]
kml_path = config["KML_PATH"]
link = config["LINK"]
notify_url = config["WEBHOOK_URL"]

aws_access_key_id = os.environ.get("AWS_ACCESS_KEY_ID")
aws_secret_access_key = os.environ.get("AWS_SECRET_ACCESS_KEY")

s3_client = boto3.client(
    's3',
    aws_access_key_id=aws_access_key_id,
    aws_secret_access_key=aws_secret_access_key
)

GSHEET_CREDS = os.environ.get("GSHEET_CREDS_ASIA")

TOLL_PATTERN = "temp-toll-checker-data/singapore/toll/toll-rates-"
MARKERS_PATTERN = "temp-toll-checker-data/singapore/markers/markers-"

def notify(message: str) -> None:
    """
    Sends a notification with the given message to a predefined URL.
    """
    url = notify_url
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    try:
        response = requests.post(url, headers=headers, data=json.dumps({"text": message}), timeout=200)
        response.raise_for_status()
        print(f"Notification sent successfully with message: {message}")
    except requests.exceptions.Timeout as e:
        print(f"Notification request timed out: {e}")
    except requests.exceptions.ConnectionError as e:
        print(f"Notification request failed due to connection error: {e}")
    except requests.exceptions.HTTPError as e:
        print(f"Notification request failed with HTTP error: {e}")
    except requests.exceptions.RequestException as e:
        print(f"Failed to send notification. Exception: {e}")
        #print(response.text)

def extract_plaza_locations_from_kml(kml_path: str) -> pd.DataFrame:
    """
    Function to extract plaza locations from a KML file.
    """
    print("Extracting plaza locations from KML...")
    try:
        response = requests.get(kml_path)
        response.raise_for_status()
        data = response.text
    except requests.exceptions.RequestException as e:
        print(f"Failed to fetch data from the URL: {e}")
        raise

    try:
        name_pattern = r"<td>([^<]+)</td>"
        coordinates_pattern = r"<coordinates>\s*([^<]+)\s*</coordinates>"
        name_matches = re.findall(name_pattern, data)
        coordinates_matches = re.findall(coordinates_pattern, data)

        if len(name_matches) != len(coordinates_matches):
            raise ValueError(f"Number of names ({len(name_matches)}) and coordinates ({len(coordinates_matches)}) don't match. Data extraction failed.")

    except re.error as e:
        print(f"Regex error during parsing: {e}")
        raise

    try:
        data_list = []
        for name, coordinates in zip(name_matches, coordinates_matches):
            longitude, latitude, _ = coordinates.split(",")
            longitude = round(float(longitude.strip()), 7)
            latitude = round(float(latitude.strip()), 7)
            data_list.append([name.strip(), longitude, latitude])

        df = pd.DataFrame(data_list, columns=["Name", "Longitude", "Latitude"])
        df["id"] = df["Name"].str.extract(r"\((\d+)\)$").astype(int)
        print("Successfully extracted plaza locations.")
        return df

    except ValueError as e:
        print(f"Data extraction error: {e}")
        raise

    except Exception as e:
        print(f"Unexpected error: {e}")
        raise

def categ_dict(df: pd.DataFrame, link: str) -> Tuple[Dict[int, str], Dict[int, str]]:
    """
    Function to create dictionaries for ID to Name mapping and categories.
    """
    print("Creating category dictionary...")
    try:
        id_name = dict(zip(df.id, df.Name))
        
        try:
            category_content = requests.get(link)
            category_content.raise_for_status()  # Ensure we raise an error for bad responses
        except requests.exceptions.RequestException as e:
            print(f"Error fetching category content: {e}")
            raise

        cat_soup = BeautifulSoup(category_content.text, "lxml")
        categories = cat_soup.find("select", {"class": "selectstyle"})

        if categories:
            cat_text = categories.get_text()
            cat_list = list(cat_text.split("\n"))
            cat_list = cat_list[1::]
            cat_id = list(range(len(cat_list)))
            cat_dict = dict(zip(cat_id, cat_list))
            print("Successfully created category dictionary.")
            return id_name, cat_dict
        else:
            raise ValueError("Unable to find categories in the provided link.")

    except requests.exceptions.RequestException as e:
        print(f"Error creating category dictionary: {e}")
        raise

def get_data(df: pd.DataFrame, id_name: Dict[int, str], cat_dict: Dict[int, str]) -> pd.DataFrame:
    """
    Function to get data from a specified link.
    """
    print("Fetching toll data...")
    df_final = pd.DataFrame()

    for i in df.id:
        data_to_concat = []

        for j in range(8):
            link = f"https://datamall.lta.gov.sg/mapapp/pages/tables/{i}_table_{j}.html"
            try:
                html_content = requests.get(link).text
                soup = BeautifulSoup(html_content, "lxml")
                rate_table = soup.find("table", {"class": "styler"})

                if rate_table and len(rate_table) != 3:
                    rows_data = []

                    for row in rate_table.find_all("tr"):
                        columns = row.find_all("td")

                        place = i
                        days = j
                        time = columns[0].text.strip()
                        rates = columns[1].text.strip().replace("$", "")

                        rows_data.append(
                            {
                                "plaza_name": place,
                                "vehicle_cat": days,
                                "time": time,
                                "rates": rates,
                            }
                        )

                    df_temp = pd.DataFrame(rows_data)
                    df_temp = df_temp.replace(
                        {"plaza_name": id_name, "vehicle_cat": cat_dict}
                    )

                    try:
                        df_temp["rates"] = pd.to_numeric(df_temp["rates"], errors="coerce")
                    except ValueError as e:
                        print(f"Error converting rates to numeric: {e}")
                        df_temp["rates"] = np.nan  # Assign NaN or handle as appropriate

                    data_to_concat.append(df_temp)
            except requests.exceptions.RequestException as e:
                print(f"Error fetching toll data for link {link}: {e}")
                pass

        if data_to_concat:
            df_final = pd.concat([df_final] + data_to_concat, ignore_index=True)

    if not df_final.empty:
        df_final[["vehicle_cat", "weekdays/weekends"]] = df_final[
            "vehicle_cat"
        ].str.split("(", expand=True)
        df_final["weekdays/weekends"] = df_final["weekdays/weekends"].str.replace(
            ")", "", regex=False
        )
    print("Toll data fetching complete.")

    return df_final

def get_latest_files_from_s3(bucket_name: str, prefix: str) -> List[str]:
    """
    Function to get the latest files from an S3 bucket.
    """
    print(f"Fetching latest files from S3 with prefix {prefix}...")
    response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=prefix)
    if 'Contents' not in response:
        print("No files found in S3.")
        return []
    
    files_with_timestamps = [
        (content['Key'], content['LastModified'])
        for content in response['Contents']
    ]
    
    files_with_timestamps.sort(key=lambda x: x[1], reverse=True)
    latest_files = [file[0] for file in files_with_timestamps[:2]]
    print(f"Latest files: {latest_files}")
    return latest_files

def comparison(previous_file_path: str, current_df: pd.DataFrame, file_type: str) -> str:
    """
    Function to compare the previous and current data files.
    """
    print(f"Comparing files for {file_type} data...")
    
    # Download the previous file from S3
    try:
        s3_client.download_file(bucket_name, previous_file_path, 'previous.csv')
    except boto3.exceptions.S3UploadFailedError as e:
        print(f"Failed to download file from S3: {e}")
        notify(f"Failed to download file from S3: {e}")
        return "Error in downloading file"
    
    # Read the CSV file into a DataFrame
    try:
        previous_df = pd.read_csv('previous.csv')
    except pd.errors.EmptyDataError as e:
        print(f"CSV file is empty: {e}")
        notify(f"CSV file is empty: {e}")
        return "Empty CSV file"
    except pd.errors.ParserError as e:
        print(f"Error parsing CSV file: {e}")
        notify(f"Error parsing CSV file: {e}")
        return "CSV parsing error"
    except Exception as e:
        print(f"Unexpected error reading CSV file: {e}")
        notify(f"Unexpected error reading CSV file: {e}")
        return "CSV read error"
    
    # Check the structure and data types of the CSV file
    required_columns = current_df.columns
    if not all(column in previous_df.columns for column in required_columns):
        print(f"CSV file structure is incorrect. Expected columns: {required_columns}, Found columns: {previous_df.columns}")
        notify(f"CSV file structure is incorrect. Expected columns: {required_columns}, Found columns: {previous_df.columns}")
        return "CSV structure error"
    
    # Ensure data types are consistent
    try:
        if file_type == 'markers':
            previous_df['id'] = previous_df['id'].astype(int)
        else:
            previous_df = previous_df.astype(current_df.dtypes.to_dict())
    except ValueError as e:
        print(f"Data type conversion error: {e}")
        notify(f"Data type conversion error: {e}")
        return "Data type error"
    # Remove the downloaded CSV file
    os.remove('previous.csv')
    # Compare the dataframes
    if previous_df.shape == current_df.shape and previous_df.equals(current_df):
        message = f"No Changes in Singapore {file_type} data"
        notify(message)
        print(message)
        return message

    message = f"Difference found in Singapore {file_type} data"
    notify(message)
    print(message)
    return message

def clean_up_s3_files(bucket_name: str, prefix: str) -> None:
    """
    Function to clean up old files from an S3 bucket.
    """
    response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=prefix)
    if 'Contents' not in response:
        return

    files_with_timestamps = [
        (content['Key'], content['LastModified'])
        for content in response['Contents']
    ]

    files_with_timestamps.sort(key=lambda x: x[1], reverse=True)
    files_to_delete = [file[0] for file in files_with_timestamps[2:]]

    if files_to_delete:
        delete_objects = {'Objects': [{'Key': file} for file in files_to_delete]}
        s3_client.delete_objects(Bucket=bucket_name, Delete=delete_objects)
        print(f"Deleted old files from S3: {files_to_delete}")
    else:
        print(f"No old files to delete for prefix {prefix}")

def ensure_singapore_folder_exists(bucket_name: str) -> None:
    """
    Function to ensure the 'Singapore' folder exists in the S3 bucket.
    """
    print("Ensuring 'Singapore' folder exists in S3 bucket...")
    response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix="temp-toll-checker-data/singapore/")
    if 'Contents' not in response or not any(item['Key'] == "temp-toll-checker-data/singapore/" for item in response['Contents']):
        s3_client.put_object(Bucket=bucket_name, Key="temp-toll-checker-data/singapore/")
        print("Created 'Singapore' folder in S3 bucket")
        notify("Created 'Singapore' folder in S3 bucket")

def dump_logs(logs_list: List[Any], toll_data_status: str, locations_status: str) -> None:
    """
    Function to dump logs to a Google Sheets document.
    """
    print("Dumping logs to Google Sheets...")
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

    toll_data = logs_list.copy()
    toll_data.append(toll_data_status)
    try:
        worksheet.insert_row(toll_data, 2, value_input_option="USER_ENTERED")
        print("Toll data logs dumped successfully.")
    except gspread.exceptions.APIError as e:
        print(f"Failed to dump toll data logs: {e}")

    locations_data = logs_list.copy()
    locations_data.append(locations_status)
    try:
        worksheet.insert_row(locations_data, 2, value_input_option="USER_ENTERED")
        print("Locations data logs dumped successfully.")
    except gspread.exceptions.APIError as e:
        print(f"Failed to dump locations data logs: {e}")

def main() -> None:
    """
    Main function to execute the entire process.
    """
    try:
        ensure_singapore_folder_exists(bucket_name)
        
        df_markers = extract_plaza_locations_from_kml(kml_path)
        id_name, cat_dict = categ_dict(df_markers, link)
        df_tolls = get_data(df_markers, id_name, cat_dict)

        # Get the latest files for comparison
        latest_tolldata_files = get_latest_files_from_s3(bucket_name, TOLL_PATTERN)
        latest_markers_files = get_latest_files_from_s3(bucket_name, MARKERS_PATTERN)

        today_date = datetime.datetime.now().strftime("%Y-%m-%d")
        markers_current = f"markers-{today_date}.csv"
        tolls_current = f"toll-rates-{today_date}.csv"

        if len(latest_markers_files) == 0 or len(latest_tolldata_files) == 0:
            notify("No previous files found in S3. Saving current files.")
            print("No previous files found in S3. Saving current files.")

            df_markers.to_csv(markers_current, index=False)
            df_tolls.to_csv(tolls_current, index=False)

            s3_client.upload_file(markers_current, bucket_name, f"temp-toll-checker-data/singapore/markers/{markers_current}")
            s3_client.upload_file(tolls_current, bucket_name, f"temp-toll-checker-data/singapore/toll/{tolls_current}")

            os.remove(markers_current)
            os.remove(tolls_current)

            message = f"Files {markers_current} and {tolls_current} saved to S3 bucket"
            notify(message)
            print(message)
            return

        markers_difference = comparison(latest_markers_files[0], df_markers, "markers")
        tolls_difference = comparison(latest_tolldata_files[0], df_tolls, "toll")

        logs_list = [
            datetime.datetime.today().strftime("%-m/%-d/%Y"),
            18,
            "Singapore",
            "",
            "",
            link,
        ]

        dump_logs(
            logs_list=logs_list,
            toll_data_status=tolls_difference,
            locations_status=markers_difference,
        )

        # if not markers_difference and not tolls_difference:
        #     print("No differences found. Exiting.")
        #     return
        
        if markers_difference != "No Changes in Singapore markers data":
            df_markers.to_csv(markers_current, index=False)
            s3_client.upload_file(markers_current, bucket_name, f"temp-toll-checker-data/singapore/markers/{markers_current}")
            os.remove(markers_current)
            message = f"File {markers_current} saved to S3 bucket"
            notify(message)
            print(message)

        if tolls_difference != "No Changes in Singapore toll data":
            df_tolls.to_csv(tolls_current, index=False)
            s3_client.upload_file(tolls_current, bucket_name, f"temp-toll-checker-data/singapore/toll/{tolls_current}")
            os.remove(tolls_current)
            message = f"File {tolls_current} saved to S3 bucket"
            notify(message)
            print(message)

        clean_up_s3_files(bucket_name, "temp-toll-checker-data/singapore/markers")
        clean_up_s3_files(bucket_name, "temp-toll-checker-data/singapore/toll")

    except Exception as e:
        notify(f"Error in extraction and comparison: {e}")
        print(f"Error in extraction and comparison: {e}")
        raise

if __name__ == "__main__":
    main()