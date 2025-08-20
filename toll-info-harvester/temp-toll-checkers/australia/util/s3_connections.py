import pandas as pd
import boto3
from botocore.exceptions import NoCredentialsError, PartialCredentialsError
import os
from io import StringIO,BytesIO
from typing import Optional, Union
import re
from datetime import datetime

from typing import Dict, Any, List
import logging

from util.utils import notify_in_google_space, post_log

# configuring logger
log = logging.getLogger(__name__)
log.setLevel(logging.INFO)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
log.addHandler(console_handler)


global AWS_ACCESS_KEY_ID
global  AWS_SECRET_ACCESS_KEY
# load_dotenv()
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")

session = boto3.Session(
    aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY
)

s3_client = session.resource("s3")
s3_client = boto3.client("s3")


class S3Utils:

    # test bucket for local testing, will be replaced with prod bucket after testing
    def __init__(self, bucket="dzone-data"):
        """
        Constructor for the S3Utils class.

        Parameters:
            bucket (str): The name of the S3 bucket to work with..
        """
        self.bucket = bucket

    def write_to_s3(self,csv_buffer,input_s3_file):

        
        prefix_aus = 'temp-toll-checker-data/australia'
        final_path = os.path.join(prefix_aus , input_s3_file)
        s3_client.put_object(Bucket=self.bucket, Key=final_path, Body=csv_buffer.getvalue(), ContentType='text/csv')

        log.info(f"File successfully uploaded to {self.bucket}/{final_path}")


    def s3_file_compare(self, folder_path, area, country, info_type="rates"):
        """
        Compare the toll rates between the two latest CSV files in the specified S3 folder.
        Parameters:
        - s3_bucket_name (str): The name of the S3 bucket containing the CSV files.
        - folder_path (str): The path to the folder in the S3 bucket containing the CSV files.
        - area (str): The location or area for which toll rates are being compared.
        - country (str): The country for which toll rates are being compared.
        - info_type (str): The type of information being compared (default is "rates").
        Returns:
        This function does not return any value explicitly, but it performs comparisons between the two latest CSV files and logs the results.
        """
        
        s3_bucket_name = self.bucket

        # List all CSV files in the S3 folder
        prefix_aus = 'temp-toll-checker-data/australia'
        final_path = os.path.join(prefix_aus , folder_path)

        response = s3_client.list_objects_v2(Bucket=s3_bucket_name, Prefix=final_path)
        if 'Contents' not in response:
            message = {"text": "There are not enough CSV files for comparison."}
            LOG_MESSAGE_FILE_ERROR = {
                "task_name": "Compare Toll Rates",
                "Location": area,
                "Country": country,
                "Error": "No CSV files found in the specified S3 folder",
            }
            notify_in_google_space(message)
            post_log(LOG_MESSAGE_FILE_ERROR)
            return

        files = [obj['Key'] for obj in response['Contents'] if obj['Key'].endswith('.csv')]
        # log.info(f'FILES IN S3 DIRECTORY: {s3_bucket_name} || {folder_path} \n {files}')

        # Define a function to extract the date from the filename
        def extract_date(key):
            match = re.search(r"\d{4}-\d{2}-\d{2}", key)
            if match:
                date_str = match.group(0)
                return datetime.strptime(date_str, "%Y-%m-%d")
            return datetime.min  # Assign a minimum date if no date found

        # Sort files by modification date (newest to oldest)
        files.sort(key=extract_date, reverse=True)

        # Check if there are at least two files
        if len(files) < 2:
            message = {"text": "There are not enough CSV files for comparison."}
            LOG_MESSAGE_FILE_ERROR = {
                "task_name": "Compare Toll Rates",
                "Location": area,
                "Country": country,
                "Error": "Not enough CSV files for comparison",
            }
            notify_in_google_space(message)
            post_log(LOG_MESSAGE_FILE_ERROR)
            return

        # Load the two latest CSV files into DataFrames
        latest_files = [files[0], files[1]]

        # Extract file names from latest file paths
        file_names = [file.split('/')[-1] for file in latest_files]

        comparing_files_message = {
            "text": f"Comparing {file_names[0]} and {file_names[1]}."
        }
        LOG_MESSAGE = {
            "task_name": "Compare Toll Rates",
            "Location": area,
            "Country": country,
            "new-file": file_names[0],
            "old-file": file_names[1],
        }

        def read_s3_csv(bucket_name, key):
            obj = s3_client.get_object(Bucket=bucket_name, Key=key)
            return pd.read_csv(StringIO(obj['Body'].read().decode('utf-8')))

        df1 = read_s3_csv(s3_bucket_name, latest_files[0])
        df2 = read_s3_csv(s3_bucket_name, latest_files[1])

        # Compare DataFrames
        diff = df1.compare(df2)

        # Check if there are any differences
        if not diff.empty:
            changes_found_message = {
                "text": f"There are changes in {area} toll {info_type}."
            }
            LOG_MESSAGE["Status"] = f"Changes Found"
            notify_in_google_space(comparing_files_message)
            notify_in_google_space(changes_found_message)
            post_log(LOG_MESSAGE)
        else:
            message = {"text": f"No change found in {area} toll {info_type}."}
            LOG_MESSAGE["Status"] = f"No Changes"
            notify_in_google_space(message)
            post_log(LOG_MESSAGE)

if __name__ == "__main__":
    pass