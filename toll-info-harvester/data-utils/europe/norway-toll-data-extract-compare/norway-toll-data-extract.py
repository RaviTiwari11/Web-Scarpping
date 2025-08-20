"""
This Python script fetches toll station data from a specified API and processes it into a structured format.
The script includes functionalities for:

1. Fetching location data from an API.
2. Transforming the data to add a 'loc_id' and filtering out specific entries.
3. Saving the transformed data into a JSON file with the current date in the filename.
4. Saving the transformed data into a CSV file with the current date in the filename.

Steps:

1. Configuration and Imports: Import necessary libraries and configuration constants.
2. Define Functions:
   - transform: Adds 'loc_id' to each dictionary and filters out 'ferjebillett' fees.
   - get_locations: Fetches and transforms location data from the API.
   - save_as_json: Saves data to a JSON file.
   - save_to_csv: Saves data to a CSV file, extracting details from nested arrays.
3. Main Execution Block:
   - Fetch and transform data.
   - Save the transformed data to JSON and CSV files with the current date in the filenames.
"""

import requests
import json
import csv
from datetime import datetime
from config.config_norway import URL, HEADERS

def transform(my_list):
    """
    Adds a 'loc_id' to each dictionary in the list based on 'Navn' and 'Vegnr',
    and filters out entries where 'Feetype' is 'ferjebillett'.

    Args:
        my_list (List[Dict]): List of dictionaries containing toll data.

    Returns:
        List[Dict]: Transformed list of dictionaries with 'loc_id' and filtered fees.
    """
    transformed_list = []
    for dictionary in my_list:
        navn = dictionary['Navn']
        vegnr = dictionary['Vegnr']
        dictionary['loc_id'] = f"{navn} {vegnr}"
        # Filter to exclude entries with 'Feetype' as 'ferjebillett'
        dictionary['Avgifter'] = [fee for fee in dictionary.get('Avgifter', []) if fee.get('Feetype', '').lower() != 'ferjebillett']
        transformed_list.append(dictionary)
    return transformed_list

def get_locations():
    """
    Fetches location data from an API and transforms it.

    Returns:
        List[Dict]: Transformed list of dictionaries containing toll data.
    """
    response = requests.get(URL, headers=HEADERS)
    response.raise_for_status()
    data = response.json()
    return transform(data)

def save_as_json(data, filename):
    """
    Saves data to a JSON file.

    Args:
        data (List[Dict]): The data to save.
        filename (str): The name of the JSON file.
    """
    with open(filename, 'w', encoding='utf-8-sig') as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

def save_to_csv(data, filename):
    """
    Saves data to a CSV file, extracting details from both the main object and the nested 'Avgifter' array.

    Args:
        data (List[Dict]): The data to save.
        filename (str): The name of the CSV file.
    """
    with open(filename, mode='w', newline='', encoding='utf-8-sig') as file:
        writer = csv.writer(file)
        writer.writerow([
            'Bomselskapurl', 'Navn', 'Vegnr', 'Country', 'Latitude', 'Longitude', 'loc_id',
            'Feetype', 'Vehicletype', 'Pris', 'PrisRabbattert', 'PrisNice', 'PrisRabbatertNice',
            'Rushstart', 'Rushstop'
        ])
        for entry in data:
            for fee in entry.get('Avgifter', []):  # Only include if 'Avgifter' exists
                writer.writerow([
                    entry.get('Bomselskapurl', ''), entry['Navn'], entry['Vegnr'], entry.get('Country', ''),
                    entry.get('Latitude', ''), entry.get('Longitude', ''), entry['loc_id'],
                    fee.get('Feetype', ''), fee.get('Vehicletype', ''), fee.get('Pris', ''),
                    fee.get('PrisRabbattert', ''), fee.get('PrisNice', ''), fee.get('PrisRabbatertNice', ''),
                    fee.get('Rushstart', ''), fee.get('Rushstop', '')
                ])

if __name__ == "__main__":
    """
    Main execution block that fetches and transforms data, then saves it to JSON and CSV files
    with the current date included in the filenames.
    """
    current_date = datetime.now().strftime('%Y-%m-%d')
    result = get_locations()
    save_as_json(result, f'scraped-data_{current_date}.json')
    save_to_csv(result, f'scraped-toll-data_{current_date}.csv')
