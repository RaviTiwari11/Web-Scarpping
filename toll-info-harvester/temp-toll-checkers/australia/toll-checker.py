import csv
import requests
from bs4 import BeautifulSoup

# from prefect import flow, task
from config import BRISBANE, SYDNEY, WEBHOOK

# from util.s3_connections import write_to_s3, s3_file_compare
from util.s3_connections import S3Utils
from util.utils import notify_in_google_space, post_log
from datetime import date
import os, glob, re
import pandas as pd
from datetime import datetime

from config import MELBOURNE
from config import NEWZELAND
import json

from typing import Dict, List
from io import StringIO


# Task to fetch and parse the JSON data from the URL
# @task


def scrape_nz_toll_rates(url,area, country):
    """
    A function that scrapes toll rates data for a specific location.
    Parameters:
        url (str): The URL to scrape the toll rates data from.
        area (str): The location area for which toll rates are being scraped.
        country (str): The country for which the toll rates data is being scraped.
    Returns:
        list of dict: A list of dictionaries containing the toll rates data for the specified location.
    """

    LOG_MESSAGE = {
        "task_name": "Scrape Toll Rates",
        "Location": area,
        "Country": country,
        "url": url,
    }

    try:
        payload = {}
        headers = NEWZELAND['headers']
        response = requests.request("GET", url, headers=headers, data=payload)

        soup = BeautifulSoup(response.text, "html.parser")
        col = ["Toll_Point", "Class_1", "Class_2", "Class_3"]
        # headers = [th.text.strip() for th in soup.find("table").find_all("th")]
        rows = []
        for tr in soup.find("table").find_all("tr")[1:]:
            row = [td.text.strip() for td in tr.find_all("td")]
            rows.append(row)

        # Create a DataFrame
        df = pd.DataFrame(rows, columns=col)
        data = df.to_dict(orient="records")
        
        LOG_MESSAGE["Status"] = f"Success"
        post_log(LOG_MESSAGE)
        
        return data

    except requests.exceptions.RequestException as e:
        
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "Scrape Toll Rates",
            "Location": area,
            "Country": country,
            "Error": f"Request error: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)

        print(f"Request error: {e}")
    except (KeyError, AttributeError) as e:
        
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "Scrape Toll Rates",
            "Location": area,
            "Country": country,
            "Error": f"Error parsing HTML or accessing data: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)


        print(f"Error parsing HTML or accessing data: {e}")
    except Exception as e:
        
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "Scrape Toll Rates",
            "Location": area,
            "Country": country,
            "Error": f"An unexpected error occurred: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)
        print(f"An unexpected error occurred: {e}")



def process_nz_toll_rates(data: List[Dict[str, str]], area: str) -> str:
    """
    Process the toll rates as needed.

    Args:
        data (List[Dict[str, str]]): The toll rates data.
        area (str): The area of the toll rates.

    Returns:
        str: The folder path where the CSV file is saved.
    """
    # Define the CSV file path
    toll_rates_csv_fname = "linkt-nz-toll-rates-" + str(date.today()) + ".csv"
    nz_folder_path = "toll-rates/new-zealand/"
    toll_rates_csv_path = nz_folder_path + toll_rates_csv_fname

    # Define the CSV file headers
    csv_headers = ["Toll_Point", "Class_1", "Class_2", "Class_3"]

    # # Open the CSV file for writing
    # with open(toll_rates_csv_path, mode="w", newline="", encoding="utf-8") as file:
    #     writer = csv.DictWriter(file, fieldnames=csv_headers)

    #     # Write the header row
    #     writer.writeheader()

    #     # Iterate through the data and write each row to the CSV file
    #     for toll_point in data:
    #         writer.writerow(toll_point)

    #     message = {"text": f"Scrapped {area} toll rates."}
        # notify_in_google_space(message)

    # Save to S3
    csv_buffer = StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=csv_headers)
    # Write the header row
    writer.writeheader()
    # Iterate through the data and write each row to the CSV file
    for toll_point in data:
        writer.writerow(toll_point)
    S3Utils().write_to_s3(csv_buffer=csv_buffer, input_s3_file=toll_rates_csv_path)

    return nz_folder_path


def scrape_toll_rates(url, area, country):

    LOG_MESSAGE = {
        "task_name": "Scrape Toll Rates",
        "Location": area,
        "Country": country,
        "url": url,
    }

    if area == "sydney":
        # Send an HTTP GET request to the URL
        response = requests.get(url)
        # Parse the HTML content of the page using BeautifulSoup
        soup = BeautifulSoup(response.content, "html.parser")
        message = {"text": f"Scrapped {area} toll rates from {url}."}
        LOG_MESSAGE["Status"] = f"Success"

        # notify_in_google_space(message)
        post_log(LOG_MESSAGE)

        return soup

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
        return data

    else:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        filtered_data = [entry for entry in data if entry["id"] not in ["Z", "VMF"]]
        message = {"text": f"Scrapped {area} toll rates from {url}."}
        LOG_MESSAGE["Status"] = f"Success"
        # notify_in_google_space(message)
        post_log(LOG_MESSAGE)

        return filtered_data


# Task to process the toll rates (you can customize this task)
# @task
def process_brisbane_toll_rates(data, area):
    # Process the toll rates as needed
    # For example, you can access data["toll_rates"] to get the rates

    # Define the CSV file path
    toll_rates_csv_fname = "linkt-brisbane-toll-rates-" + str(date.today()) + ".csv"
    brisbane_folder_path = "toll-rates/brisbane/"
    toll_rates_csv_path = brisbane_folder_path + toll_rates_csv_fname

    # Define the CSV file headers
    csv_headers = ["Toll Point", "Class 1", "Class 2", "Class 3", "Class 4"]

    # Open the CSV file for writing
    # with open(toll_rates_csv_path, mode="w", newline="", encoding="utf-8") as file:
    #     writer = csv.DictWriter(file, fieldnames=csv_headers)

    #     # Write the header row
    #     writer.writeheader()

    #     # Iterate through the data and write each row to the CSV file
    #     for toll_point in data:
    #         writer.writerow(toll_point)

    #     message = {"text": f"Scrapped {area} toll rates."}
        # notify_in_google_space(message)

    # save to s3
    csv_buffer = StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=csv_headers)
    writer.writeheader()
    for toll_point in data:
        writer.writerow(toll_point)
    S3Utils().write_to_s3(csv_buffer=csv_buffer, input_s3_file=toll_rates_csv_path)

    return brisbane_folder_path


# @task
def scrape_toll_rates_melbourne(url, area, country):
    """
    Scrapes toll rates from a given URL for a specific location and country.
    Args:
        url (str): The URL to scrape the toll rates from.
        area (str): The name of the location.
        country (str): The name of the country.
    Returns:
        dict: The scraped toll rates in JSON format.
    Raises:
        requests.exceptions.RequestException: If there is an error with the request.
        KeyError: If there is an error parsing the HTML or accessing missing keys/attributes.
        AttributeError: If there is an error parsing the HTML or accessing missing keys/attributes.
        Exception: For any other unexpected errors.
    This function sends a GET request to the specified URL with the provided headers. It then parses the HTML response using BeautifulSoup and finds the div element with the attribute "data-analytics-track" set to "TollCalculator". It extracts the value of the "data-json-author" attribute from the div element and returns it as a JSON object.
    If any errors occur during the scraping process, appropriate error messages are logged and printed.
    """

    headers = BRISBANE['headers']
    LOG_MESSAGE = {
        "task_name": "Scrape Toll Rates",
        "Location": area,
        "Country": country,
        "url": url,
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        # Parse the HTML using BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")

        div = soup.find("div", {"data-analytics-track": "TollCalculator"})
        if not div:
            raise ValueError("The required data-div not found in the page.")

        raw_json = div.attrs.get("data-json-author")
        if not raw_json:
            raise ValueError("Data attribute 'data-json-author' not found.")

        LOG_MESSAGE["Status"] = f"Success"
        post_log(LOG_MESSAGE)

        return json.loads(raw_json)

    except requests.exceptions.RequestException as e:
        # Handles all requests-related exceptions.
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "Scrape Toll Rates",
            "Location": area,
            "Country": country,
            "Error": f"Request error: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)

        print(f"Request error: {e}")
    except (KeyError, AttributeError) as e:
        # Handle errors in parsing HTML or accessing missing keys/attributes
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "Scrape Toll Rates",
            "Location": area,
            "Country": country,
            "Error": f"Error parsing HTML or accessing data: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)

        print(f"Error parsing HTML or accessing data: {e}")
    except Exception as e:
        # Catch-all for any other exceptions
        LOG_MESSAGE_SCRAPER_ERROR = {
            "task_name": "Scrape Toll Rates",
            "Location": area,
            "Country": country,
            "Error": f"An unexpected error occurred: {e}",
        }
        post_log(LOG_MESSAGE_SCRAPER_ERROR)

        print(f"An unexpected error occurred: {e}")


# @task
def process_melbourne_toll_rates(data, area, country="Australia"):
    """
    Process the toll rates data for Melbourne.
    Parameters:
    - data (dict): The data containing toll rates information.
    - area (str): The area for which the toll rates are being processed.
    - country (str, optional): The country for which the toll rates are being processed. Defaults to "Australia".
    Returns:
    - None if an error occurs during processing.
    """

    try:
        data = data["dataPricesJSON"]
    except KeyError:
        print("The key 'dataPricesJSON' does not exist in the provided data.")
        return None

    # Define the CSV file path
    toll_rates_csv_fname = "linkt-melbourne-toll-rates-" + str(date.today()) + ".csv"
    melbourne_folder_path = "toll-rates/melbourne/"
    toll_rates_csv_path = melbourne_folder_path + toll_rates_csv_fname

    # Ensure the folder exists or create it
    # os.makedirs(melbourne_folder_path, exist_ok=True)

    # Define the CSV file headers
    csv_headers = [
        "id",
        "mot",
        "car",
        "lcv",
        "hcvPeak",
        "hcvOffPeak",
        "carWeekday",
        "carWeekend",
    ]

    # try:
    #     # Open the CSV file for writing
    #     with open(toll_rates_csv_path, mode="w", newline="", encoding="utf-8") as file:
    #         writer = csv.DictWriter(file, fieldnames=csv_headers)

    #         # Write the header row
    #         writer.writeheader()

    #         # Iterate through the data and write each row to the CSV file
    #         for toll_point in data:
    #             row = {
    #                 "id": toll_point["id"],
    #                 "mot": toll_point["price"]["mot"],
    #                 "car": toll_point["price"]["car"],
    #                 "lcv": toll_point["price"]["lcv"],
    #                 "hcvPeak": toll_point["price"].get(
    #                     "hcv", 0
    #                 ),  # Use 0 if 'hcv' is missing
    #                 "hcvOffPeak": toll_point["price"].get(
    #                     "hcvOp", 0
    #                 ),  # Use 0 if 'hcvOffPeak' is missing
    #                 "carWeekday": toll_point["price"].get(
    #                     "carSingle", 0
    #                 ),  # Use 0 if 'carSingle' is missing
    #                 "carWeekend": toll_point["price"].get(
    #                     "carWeekend", 0
    #                 ),  # Use 0 if 'carWeekend' is missing
    #             }
    #             writer.writerow(row)
    # except IOError as e:
    #     LOG_MESSAGE_PROCESS_ERROR = {
    #         "task_name": "Process Toll Data",
    #         "Location": area,
    #         "Country": country,
    #         "Error": f"IOError occurred: {e}",
    #     }
    #     post_log(LOG_MESSAGE_PROCESS_ERROR)

    #     print(f"IOError occurred: {e}")
    #     return None
    # except Exception as e:
    #     LOG_MESSAGE_PROCESS_ERROR = {
    #         "task_name": "Process Toll Data",
    #         "Location": area,
    #         "Country": country,
    #         "Error": f"An unexpected error occurred: {e}",
    #     }
    #     post_log(LOG_MESSAGE_PROCESS_ERROR)

    #     print(f"An unexpected error occurred: {e}")
    #     return None


    csv_buffer = StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=csv_headers)

    # Write the header row
    writer.writeheader()

    # Iterate through the data and write each row to the CSV file
    for toll_point in data:
        row = {
            "id": toll_point["id"],
            "mot": toll_point["price"]["mot"],
            "car": toll_point["price"]["car"],
            "lcv": toll_point["price"]["lcv"],
            "hcvPeak": toll_point["price"].get(
                "hcv", 0
            ),  # Use 0 if 'hcv' is missing
            "hcvOffPeak": toll_point["price"].get(
                "hcvOp", 0
            ),  # Use 0 if 'hcvOffPeak' is missing
            "carWeekday": toll_point["price"].get(
                "carSingle", 0
            ),  # Use 0 if 'carSingle' is missing
            "carWeekend": toll_point["price"].get(
                "carWeekend", 0
            ),  # Use 0 if 'carWeekend' is missing
        }
        writer.writerow(row)
    S3Utils().write_to_s3(csv_buffer=csv_buffer, input_s3_file=toll_rates_csv_path)


# @task
def process_sydney_toll_rates(soup, csv_writer):
    """
    Process Sydney toll rates data and write it to a CSV file.
    Parameters:
        soup (BeautifulSoup): The BeautifulSoup object containing the HTML data.
        csv_writer (csv.DictWriter): The CSV writer object for writing the toll rates data.
    Returns:
        None
    """

    # Find the main div tag with class name "nsw-accordion__items"
    main_div = soup.find("div", class_="nsw-accordion__items")

    # Find all div tags under the main div
    div_tags = main_div.find_all("div")

    # Initialize variables for data storage
    title_text = None
    current_vehicle_type = None

    # Loop through all div tags under the main div
    for div_tag in div_tags:
        if "nsw-accordion__title" in div_tag.get("class", []):
            # This is a title div, extract the title text
            title_text = div_tag.text.strip()
        elif "nsw-accordion__content" in div_tag.get("class", []):
            # This is a content div with toll rates data
            toll_rates = div_tag.find_all("tr")

            # Loop through and write toll rates data to the CSV file
            for rate in toll_rates:
                columns = rate.find_all("td")
                if len(columns) == 2:
                    tollpoint = columns[0].text.strip().replace("\n", "")
                    cost = columns[1].text.strip().replace("\n", "")
                    csv_writer.writerow(
                        [title_text, tollpoint, cost, current_vehicle_type]
                    )




# @task
def compare(folder_path, area, country, info_type="rates"):
    """
    Compare the toll rates between the two latest CSV files in the specified folder.
    Parameters:
    - folder_path (str): The path to the folder containing the CSV files.
    - area (str): The location or area for which toll rates are being compared.
    - country (str): The country for which toll rates are being compared.
    - info_type (str): The type of information being compared (default is "rates").
    Returns:
    This function does not return any value explicitly, but it performs comparisons between the two latest CSV files and logs the results.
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
    file_names = [os.path.basename(file) for file in latest_files]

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

    df1 = pd.read_csv(latest_files[0])
    df2 = pd.read_csv(latest_files[1])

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

        # diff = diff.to_dict(orient="index")

        # for key, value in diff.items():
        # pair_string = f"{key}: {value}"
        # notify_in_google_space({"text": pair_string})
    else:
        message = {"text": f"No change found in {area} toll {info_type}."}
        LOG_MESSAGE["Status"] = f"No Changes"
        notify_in_google_space(message)
        post_log(LOG_MESSAGE)


# @flow
def data_flow():
    """
    Executes a data flow for different areas. Scrapes, processes, and compares toll rates.
    This function iterates over a list of areas and performs the following steps for each area:
    1. Checks if the area is "brisbane".
        - If true, scrapes toll rates from the BRISBANE URL, processes the scraped data, and compares the processed data.
    2. Checks if the area is "melbourne".
        - If true, scrapes toll rates from the MELBOURNE URL, processes the scraped data, and compares the processed data.
    3. Checks if the area is "sydney".
        - If true, scrapes toll rates from the SYDNEY URL, processes the scraped data, and compares the processed data.
    4. Checks if the area is "New Zealand".
        - If true, scrapes toll rates from the NEWZELAND URL, processes the scraped data, and compares the processed data.
    After the data flow is executed for all areas, a log sheet link is sent to a chat.
    Parameters:
    None
    Returns:
    None
    """

    areas = ["brisbane", "melbourne", "sydney","New Zealand"]

    for area in areas:
        print('AREA',area)
        if area == "brisbane":
            # Scrape, Process and Compare toll rates
            rate_url = BRISBANE["RATE_URL"]
            scrapped_data = scrape_toll_rates(rate_url, area, country="Australia")
            brisbane_folder_path = process_brisbane_toll_rates(scrapped_data, area)
            # clean_folder(brisbane_folder_path)
            # compare(brisbane_folder_path, area, country="Australia")
            S3Utils().s3_file_compare(brisbane_folder_path, area, country="Australia")

        elif area == "melbourne":
            # Scrape, Process and Compare toll rates
            rate_url = MELBOURNE["RATE_URL"]
            scrapped_data = scrape_toll_rates_melbourne(rate_url, area, "Australia")
            process_melbourne_toll_rates(scrapped_data, area)
            # clean_folder(melbourne_folder_path)
            melbourne_folder_path = "toll-rates/melbourne"
            # compare(melbourne_folder_path, area, country="Australia")
            S3Utils().s3_file_compare(melbourne_folder_path, area, country="Australia")

        elif area == "sydney":
            # Scrape, Process and Compare toll rates
            rate_url = SYDNEY["RATE_URL"]
            toll_rates_csv_fname = "sydney-toll-rates-" + str(date.today()) + ".csv"
            sydney_folder_path = "toll-rates/sydney/"
            toll_rates_csv_path = sydney_folder_path + toll_rates_csv_fname

            # with open(
            #     toll_rates_csv_path, mode="w", newline="", encoding="utf-8"
            # ) as csv_file:
            #     # Create a CSV writer
            #     csv_writer = csv.writer(csv_file)

            #     # Write the CSV header row
            #     csv_writer.writerow(["title", "tollpoint", "cost"])

            #     soup = scrape_toll_rates(rate_url, area, country="Australia")
            #     process_sydney_toll_rates(soup, csv_writer)
                # message = {"text": f"Scrapped {area} toll rates."}
                # notify_in_google_space(message)


            csv_buffer = StringIO()
            csv_writer = csv.writer(csv_buffer)
            # Write the CSV header row
            csv_writer.writerow(["title", "tollpoint", "cost"])

            soup = scrape_toll_rates(rate_url, area, country="Australia")
            process_sydney_toll_rates(soup, csv_writer)
            S3Utils().write_to_s3(csv_buffer=csv_buffer, input_s3_file=toll_rates_csv_path)
            


            # clean_folder(sydney_folder_path)
            # compare(sydney_folder_path, area, country="Australia")
            S3Utils().s3_file_compare(sydney_folder_path, area, country="Australia")
            
        elif area == "New Zealand":
            # area = 'nz'
            # rate_url = MELBOURNE["RATE_URL"]
            # url = "https://www.nzta.govt.nz/roads-and-rail/toll-roads/toll-road-information/tolls-and-fees/"
            scrapped_data = scrape_nz_toll_rates(NEWZELAND['URL'],area,country='Australia')
            process_nz_toll_rates(scrapped_data, area)
            # clean_folder(melbourne_folder_path)
            nz_folder_path = 'toll-rates/new-zealand'
            # compare(nz_folder_path, area, country='New Zealand')
            S3Utils().s3_file_compare(nz_folder_path, area, country='New Zealand')

        

    LOG_SHEET_LINK_MESSAGE = {
        "text": "Log Sheet - https://docs.google.com/spreadsheets/d/1tyPATKbK5fdAzKy_rrWz6Y25kBDxAYJCyf9OOyLcDQs/edit#gid=0"
    }
    # send log sheet link to chat
    notify_in_google_space(LOG_SHEET_LINK_MESSAGE)


# def test_nz():
#     area = 'nz'
#     # rate_url = MELBOURNE["RATE_URL"]
#     # url = "https://www.nzta.govt.nz/roads-and-rail/toll-roads/toll-road-information/tolls-and-fees/"
#     nz_url = NEWZELAND['url']
#     scrapped_data = scrape_nz_toll_rates(nz_url)
#     process_nz_toll_rates(scrapped_data, area)
#     # clean_folder(melbourne_folder_path)
#     nz_folder_path = './toll-rates/new-zealand'
#     compare(nz_folder_path, area, country='New Zealand')

if __name__ == "__main__":
    data_flow()
    # test_nz()
