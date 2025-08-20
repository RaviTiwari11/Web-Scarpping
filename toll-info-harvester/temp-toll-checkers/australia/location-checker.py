import csv
import requests
# from prefect import flow, task
from config import BRISBANE, SYDNEY, WEBHOOK

from util.s3_connections import S3Utils

from config import MELBOURNE
from bs4 import BeautifulSoup
from util.utils import notify_in_google_space, post_log
from datetime import date
import os, glob, re
import pandas as pd
from datetime import datetime
from io import StringIO


import json

# @task
def scrape_toll_location(url, area,country = 'Australia'):
    """
    A function that scrapes toll location information based on the provided URL, area, and country.

    Parameters:
    url (str): The URL to scrape data from.
    area (str): The area for which toll location information is being scraped.
    country (str): The country for which toll location information is being scraped. Default is 'Australia'.

    Returns:
    list or dict: The scraped toll location information in the form of a list of dictionaries or a dictionary.
    """
    
    LOG_MESSAGE = {
        "task_name": "Scrape Toll Locations",
        "Location": area,
        "Country": country,
        "url": url,
    }

    if area == "sydney":
        headers = SYDNEY['headers']
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        LOG_MESSAGE["Status"] = f"Success"
        post_log(LOG_MESSAGE)
        
        
        return response.json()["rows"]

    elif area == "brisbane":
        headers = BRISBANE['headers']
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        # Parse the HTML using BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")

        # Extract table headers
        headers = [th.text.strip() for th in soup.find("table").find_all("th")]

        # Extract table rows
        rows = []
        for tr in soup.find("table").find_all("tr")[1:]:
            row = [td.text.strip() for td in tr.find_all("td")]
            rows.append(row)

        # Create a DataFrame
        df = pd.DataFrame(rows, columns=headers)
        data = df.to_dict(orient="records")
        
        LOG_MESSAGE["Status"] = f"Success"
        post_log(LOG_MESSAGE)

    
        return data

    else:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        LOG_MESSAGE["Status"] = f"Success"
        post_log(LOG_MESSAGE)


        return data

def scrape_toll_location_melbourne(url, area, country):
    headers = MELBOURNE['headers']
    LOG_MESSAGE = {
        "task_name": "Scrape Toll Locations",
        "Location": area,
        "Country": country,
        "url": url,
    }

    try:
        print(url)
        
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        # Parse the HTML using BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")
        # print('SOUP',soup)
        
        # Attempt to find the required div and extract its data
        div = soup.find('div', {'data-analytics-track': 'TollCalculator'})
        if not div:
            raise ValueError("The required data-div not found in the page.")
        
        raw_json = div.attrs.get('data-json-author')
        if not raw_json:
            raise ValueError("Data attribute 'data-json-author' not found.")
        
        LOG_MESSAGE["Status"] = f"Success"
        post_log(LOG_MESSAGE)


        return json.loads(raw_json)
    
    except requests.exceptions.RequestException as e:
        # Handles all requests-related exceptions.
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "SCRAPER",
            "Location": area,
            "Country": country,
            "Error": f"Request error: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)

        print(f"Request error: {e}")
    except (KeyError, AttributeError) as e:
        # Handle errors in parsing HTML or accessing missing keys/attributes
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "SCRAPER",
            "Location": area,
            "Country": country,
            "Error": f"Error parsing HTML or accessing data: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)
        
        print(f"Error parsing HTML or accessing data: {e}")
    except Exception as e:
        # Catch-all for any other exceptions
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "SCRAPER",
            "Location": area,
            "Country": country,
            "Error": f"An unexpected error occurred: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)
        
        print(f"An unexpected error occurred: {e}")

def process_melbourne_toll_location(data, area, country="Australia"):
    try:
        data = data["dataGantryLocationJSON"]
    except KeyError:
        print("The key 'dataGantryLocationJSON' does not exist in the provided data.")
        return None

    # Define the CSV file path
    toll_rates_csv_fname = "linkt-melbourne-toll-locations-" + str(date.today()) + ".csv"
    melbourne_folder_path = "toll-locations/melbourne/"
    toll_rates_csv_path = melbourne_folder_path + toll_rates_csv_fname

    # Ensure the folder exists or create it
    # os.makedirs(melbourne_folder_path, exist_ok=True)

    # Define the CSV file headers
    csv_headers = [
                "id",
                "name",
                "label",
                "marker",
                "retailer",
                # "labelPosition",
                ]
    # REQ id,name,label,marker,retailer,labelPosition
    # id,retailer,name,label,labelPosition,marker

    try:
        # # Open the CSV file for writing
        # with open(toll_rates_csv_path, mode="w", newline="", encoding="utf-8") as file:
        #     writer = csv.DictWriter(file, fieldnames=csv_headers)

        #     # Write the header row
        #     writer.writeheader()

        #     # Iterate through the data and write each row to the CSV file
        #     for toll_point in data:
        #         row = {
        #             "id": toll_point.get("id", ""),
        #             "name": toll_point.get("name", ""),
        #             "label": toll_point.get("label", ""),
        #             "marker": toll_point.get("marker", ""),
        #             "retailer": toll_point.get("retailer", ""),
        #             # "labelPosition": toll_point.get("labelPosition", ""),
        #         }
        #         writer.writerow(row)
        csv_buffer = StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=csv_headers)
        writer.writeheader()
        for toll_point in data:
            row = {
                "id": toll_point.get("id", ""),
                "name": toll_point.get("name", ""),
                "label": toll_point.get("label", ""),
                "marker": toll_point.get("marker", ""),
                "retailer": toll_point.get("retailer", ""),
                # "labelPosition": toll_point.get("labelPosition", ""),
            }
            writer.writerow(row)
        
        S3Utils().write_to_s3(csv_buffer=csv_buffer, input_s3_file=toll_rates_csv_path)

        

    except IOError as e:
        LOG_MESSAGE_PROCESS_ERROR = {
            "task_name": "Process Toll Location",
            "Location": area,
            "Country": country,
            "Error": f"IOError occurred: {e}",
        }
        post_log(LOG_MESSAGE_PROCESS_ERROR)

        print(f"IOError occurred: {e}")
        return None
    except Exception as e:
        LOG_MESSAGE_PROCESS_ERROR = {
            "task_name": "Process Toll Location",
            "Location": area,
            "Country": country,
            "Error": f"An unexpected error occurred: {e}",
        }
        post_log(LOG_MESSAGE_PROCESS_ERROR)

        print(f"An unexpected error occurred: {e}")
        return None

# @task
def process_toll_locations(data, area, url, country):
    """
    Process the toll locations data and save it to a CSV file.
    Args:
        data (list): A list of toll location data.
        area (str): The area of the toll locations.
        url (str): The URL of the toll locations data.
        country (str): The country of the toll locations.
    Returns:
        str: The folder path where the CSV file is saved.
    """

    # Process the toll rates as needed

    if area == "sydney":

        toll_location_csv_fname = (
            "linkt-" + area + "-toll-locations-" + str(date.today()) + ".csv"
        )
        folder_path = "toll-locations/sydney/"
        toll_location_csv_path = folder_path + toll_location_csv_fname
        fieldnames = [
            "id",
            "reference",
            "tollgate_code",
            "motorway",
            "toll_type",
            "latitude",
            "longitude",
        ]

    elif area == "brisbane":

        toll_location_csv_fname = (
            "linkt-" + area + "-toll-locations-" + str(date.today()) + ".csv"
        )
        folder_path = "toll-locations/brisbane/"
        toll_location_csv_path = folder_path + toll_location_csv_fname
        fieldnames = ["Toll Point", "Class 1", "Class 2", "Class 3", "Class 4"]

    # elif area == "melbourne":

    #     toll_location_csv_fname = "linkt-" + area +"-toll-locations-" + str(date.today()) + ".csv"
    #     folder_path = "toll-locations/melbourne/"
    #     toll_location_csv_path = folder_path + toll_location_csv_fname
    #     fieldnames = ['id', 'name', 'label', 'marker', 'retailer','labelPosition']

    # Open the CSV file for writing
    # with open(toll_location_csv_path, mode="w", newline="") as file:
    #     writer = csv.DictWriter(file, fieldnames=fieldnames)

    #     # Write the header row
    #     writer.writeheader()

    #     # Iterate through the data and write each row to the CSV file
    #     for toll_point in data:
    #         writer.writerow(toll_point)

    #     # print(f"Toll locations data of {area} has been saved to {toll_location_csv_fname}")
    #     # logger.info(f"Toll locations data of {area} has been saved to {toll_location_csv_fname}")

    #     message = {"text": f"Scraped {area} toll locations."}
    #     LOG_MESSAGE = {
    #         "task_name": "Scrape Toll Locations",
    #         "Location": area,
    #         "Country": country,
    #         "url": url,
    #         "Status": "Success",
    #     }
    #     post_log(LOG_MESSAGE)
        # notify_in_google_space(message)

    # Save to s3
    csv_buffer = StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=fieldnames)
    writer.writeheader()
    for toll_point in data:
        writer.writerow(toll_point)

    S3Utils().write_to_s3(csv_buffer=csv_buffer, input_s3_file=toll_location_csv_path)
    # print(f"Toll locations data of {area} has been saved to {toll_location_csv_fname}")
    # logger.info(f"Toll locations data of {area} has been saved to {toll_location_csv_fname}")

    message = {"text": f"Scraped {area} toll locations."}
    LOG_MESSAGE = {
        "task_name": "Scrape Toll Locations",
        "Location": area,
        "Country": country,
        "url": url,
        "Status": "Success",
    }
    post_log(LOG_MESSAGE)


    return folder_path


# @task
def compare_toll_locations(folder_path, area,country, info_type="locations"):
    """
    Compare the toll locations in the two most recent CSV files in the specified folder.
    Args:
        folder_path (str): The path to the folder containing the CSV files.
        area (str): The area of the toll locations.
        country (str): The country of the toll locations.
        info_type (str, optional): The type of information being compared. Defaults to "locations".
    Returns:
        None
    Raises:
        None
    Notes:
        - The function expects the CSV files to have a date in the filename in the format "YYYY-MM-DD".
        - The function compares the two most recent CSV files in the specified folder.
        - If there are not enough CSV files for comparison, the function logs an error and notifies in Google Space.
        - If there are differences between the two DataFrames, the function logs the changes and notifies in Google Space.
        - If there are no differences between the two DataFrames, the function logs a message indicating no changes.
    """


    # List all CSV files in the folder
    files = glob.glob(os.path.join(folder_path, "*.csv"))

    # Define a function to extract the date from the filename
    def extract_date(filename):
        match = re.search(r"\d{4}-\d{2}-\d{2}", filename)
        if match:
            date_str = match.group(0)
            return datetime.strptime(date_str, "%Y-%m-%d")

    # Sort files by modification date (newest to oldest)
    files.sort(key=extract_date, reverse=True)

    # Check if there are at least two files
    if len(files) < 2:
        message = {"text": "There are not enough CSV files for comparison."}
        LOG_MESSAGE_FILE_ERROR = {
            "task_name": "Compare Toll Location",
            "Location": area,
            "Country": country,
            "Error": "Not enough CSV files for comparison",
        }
        post_log(LOG_MESSAGE_FILE_ERROR)
        notify_in_google_space(message)
        return

    # Load the two latest CSV files into DataFrames
    latest_files = [files[0], files[1]]

    # Extract file names from latest file paths
    file_names = [os.path.basename(file) for file in latest_files]

    comparing_location_message = {"text": f"Comparing {file_names[0]} and {file_names[1]}."}
    LOG_MESSAGE = {
        "task_name": "Compare Toll Location",
        "Location": area,
        "Country": country,
        "new-file": file_names[0],
        "old-file": file_names[1],
    }

    # notify_in_google_space(message)

    df1 = pd.read_csv(latest_files[0])
    df2 = pd.read_csv(latest_files[1])

    # Compare DataFrames
    diff = df1.compare(df2)

    # Check if there are any differences
    if not diff.empty:
        message = {"text": f"There are changes in {area} toll {info_type}."}
        LOG_MESSAGE["Status"] = f"Changes Found"
        
        notify_in_google_space(comparing_location_message)
        notify_in_google_space(message)
        post_log(LOG_MESSAGE)

        diff = diff.to_dict(orient="index")

        for key, value in diff.items():
            pair_string = f"{key}: {value}"
            # notify_in_google_space({"text": pair_string})
    else:
        message = {"text": f"No change found in {area} toll {info_type}."}
        LOG_MESSAGE["Status"] = f"No Changes"
        notify_in_google_space(message)
        post_log(LOG_MESSAGE)


def clean_folder(folder_path):
    """
    A function that cleans up a folder by deleting files older than the 7 latest files.
    Checks if the folder exists, lists files, and sorts them by modified date.
    Deletes files if there are more than 7 in the folder.
    """

    # Check if the folder exists
    if not os.path.exists(folder_path):
        message = {"text": "Folder does not exist."}
        notify_in_google_space(message)
        return

    # Get a list of all files in the folder
    files = glob.glob(os.path.join(folder_path, "*.csv"))

    # Check the total number of files
    total_files = len(files)
    message = {"text": f"Total number of files: {total_files}"}
    notify_in_google_space(message)

    if total_files <= 7:
        message = {
            "text": "No need to delete files; there are 7 or fewer files in the folder."
        }
        notify_in_google_space(message)
        return

    # Sort files by modified date (most recent first)
    files.sort(key=lambda x: os.path.getmtime(x), reverse=True)

    # Keep the 7 latest files and delete the others
    files_to_keep = files[:7]
    files_to_delete = files[7:]

    for file_to_delete in files_to_delete:
        try:
            os.remove(file_to_delete)
            message = {"text": f"Deleted: {file_to_delete}"}
            notify_in_google_space(message)
        except Exception as e:
            message = {"text": f"Error deleting {file_to_delete}: {str(e)}"}
            notify_in_google_space(message)

# @flow
def data_flow():
    """
    A Prefect flow that iterates over a list of areas and performs different actions based on the area.
    
    This function defines a Prefect flow that iterates over a list of areas. For each area, it performs a different set of actions.

    Side Effects:
        - Calls the `scrape_toll_location` function to scrape toll location data for the "sydney" area.
        - Calls the `process_toll_locations` function to process and store the scraped toll location data for the "sydney" area.
        - Calls the `compare_toll_locations` function to compare the scraped toll location data with the previous data for the "sydney" area.
        - Calls the `scrape_toll_location` function to scrape toll location data for the "brisbane" area.
        - Calls the `process_toll_locations` function to process and store the scraped toll location data for the "brisbane" area.
        - Calls the `compare_toll_locations` function to compare the scraped toll location data with the previous data for the "brisbane" area.
        - Calls the `scrape_toll_location_melbourne` function to scrape toll location data for the "melbourne" area.
        - Calls the `process_melbourne_toll_location` function to process and store the scraped toll location data for the "melbourne" area.
        - Calls the `compare_toll_locations` function to compare the scraped toll location data with the previous data for the "melbourne" area.
    
    """

    areas = ["brisbane", "melbourne", "sydney"]

    for area in areas:
        if area == "sydney":
            location_url = SYDNEY["LOCATION_URL"]
            scrapped_data = scrape_toll_location(location_url, area)
            folder_path = process_toll_locations(
                scrapped_data, area, location_url, country="Australia"
            )
            # clean_folder(folder_path)
            # compare_toll_locations(folder_path, area,country='Australia')
            print('folder_path:',area,folder_path)
            S3Utils().s3_file_compare(folder_path, area,country='Australia')

        elif area == "brisbane":
            location_url = BRISBANE["LOCATION_URL"]
            scrapped_data = scrape_toll_location(location_url, area)
            # scrapped_data = [{'name': entry['name'], 'latitude': entry['marker'].split(',')[0], 'longitude': entry['marker'].split(',')[1]} for entry in scrapped_data]
            folder_path = process_toll_locations(
                scrapped_data, area, location_url, country="Australia"
            )
            # clean_folder(folder_path)
            # compare_toll_locations(folder_path, area,country='Australia')
            print('folder_path:',area,folder_path)
            S3Utils().s3_file_compare(folder_path, area, country='Australia')

        elif area == "melbourne":
            location_url = MELBOURNE["LOCATION_URL"]
            scrapped_data = scrape_toll_location_melbourne(location_url,area,'Australia')
            process_melbourne_toll_location(scrapped_data, area)
            # clean_folder(melbourne_folder_path)
            folder_path = 'toll-locations/melbourne'
            # compare_toll_locations(melbourne_folder_path, area, country='Australia')
            print('folder_path:',area,folder_path)
            S3Utils().s3_file_compare(folder_path, area, country='Australia')

# def test_melbourne():
#     area = 'melbourne'
    
#     location_url = MELBOURNE["LOCATION_URL"]
#     scrapped_data = scrape_toll_location_melbourne(location_url,area,'Australia')
#     process_melbourne_toll_location(scrapped_data, area)
#     # clean_folder(melbourne_folder_path)
#     melbourne_folder_path = './toll-locations/melbourne'
#     compare_toll_locations(melbourne_folder_path, area, country='Australia')


if __name__ == "__main__":
    data_flow()
    # test_melbourne()
    