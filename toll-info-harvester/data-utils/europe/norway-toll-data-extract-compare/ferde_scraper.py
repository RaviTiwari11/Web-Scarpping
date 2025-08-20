'''
This Python script scrapes toll station data from a specified website and processes it into a structured format. The script includes functionalities for:

- Scraping data from multiple predefined areas.
- Saving the scraped data into a CSV file.
- Comparing the newly scraped data with previously saved data to identify changes.
- Saving comparison results to a separate CSV file.
- Logging any failed attempts to scrape data for specific areas.
'''

import os
import time
import json
import logging
import requests
import pandas as pd
from typing import List, Dict, Tuple
from bs4 import BeautifulSoup
from datetime import datetime
from config.config_ferde import AREA_LIST, BASE_URL

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

RUSH_HOUR = 'Rush hour'
OUTSIDE_RUSH_HOUR = 'Outside rush hour'
NO_TIME_BASED_RATES = 'No Time based rates.'

def get_page_content(url: str) -> str:
    """
    Fetches the page content from a URL with rate limiting.

    Args:
        url (str): The URL of the page to fetch content from.

    Returns:
        str: The content of the page.
    """
    time.sleep(1)  # Add a 1-second delay between requests
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response.text

def scrape_area_data(area: str) -> Tuple[List, List, Dict, str, Dict]:
    """
    Scrapes data for a specific area and returns toll group data and related information.

    Args:
        area (str): The area to scrape data for.

    Returns:
        Tuple[List, List, Dict, str, Dict]: The toll group data, URL, and additional information.
    """
    try:
        url = f"{BASE_URL}{area}"
        response = requests.get(url)
        response.raise_for_status()
        result = BeautifulSoup(response.text, 'html.parser')

        data = result.find("script", {"id": "__NEXT_DATA__"})
        if data is None:
            raise ValueError(f"No script tag with id '__NEXT_DATA__' found for URL: {url}")

        tollJSON = json.loads(data.string)
        tg1 = tollJSON['props']['pageProps']['page'].get('pricesRateGroupOne', [])
        tg2 = tollJSON['props']['pageProps']['page'].get('pricesRateGroupTwo', [])
        prices_rate_info = tollJSON['props']['pageProps']['page'].get('pricesRateInformation', {})

        return tg1, tg2, prices_rate_info, url, tollJSON
    except requests.RequestException as e:
        logger.error(f"Request failed for {url}: {e}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"JSON parsing failed for {url}: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error for {url}: {e}")
        raise

def extract_price_data(li: Dict) -> List[Dict]:
    """
    Extracts price data from the toll group list item.

    Args:
        li (Dict): The toll group list item.

    Returns:
        List[Dict]: A list of price data dictionaries.
    """
    prices = []
    for l2 in li['customPrice']:
        prices.append({
            'without_agreement': l2['price'].replace(',', '.'),
            'with_agreement': l2['priceWithAgreement'].replace(',', '.'),
            'time': l2['title'] if l2['title'] in [RUSH_HOUR, OUTSIDE_RUSH_HOUR] else NO_TIME_BASED_RATES,
            'vehicle_type': l2['title'] if l2['title'] not in [RUSH_HOUR, OUTSIDE_RUSH_HOUR] else ''
        })
    return prices

def process_area_data(area: str, tg1: List, tg2: List, prices_rate_info: Dict) -> List[Dict]:
    """
    Processes area data into a structured format.

    Args:
        area (str): The area being processed.
        tg1 (List): The first toll group list.
        tg2 (List): The second toll group list.
        prices_rate_info (Dict): Additional rate information.

    Returns:
        List[Dict]: A list of processed data dictionaries.
    """
    df_data = []
    for tg_counter, tg in enumerate([tg1, tg2], 1):
        for li in tg:
            pricetitle = li.get('pricetitle', '')
            prices = extract_price_data(li)
            for price in prices:
                df_data.append({
                    'area': area,
                    'pricetitle': pricetitle,
                    'vehicle_type': price['vehicle_type'],
                    'without_agreement': price['without_agreement'],
                    'with_agreement': price['with_agreement'],
                    'time': price['time'],
                    'tg_type': f'tg{tg_counter}',
                    'prices_rate_info': json.dumps(prices_rate_info)
                })
    return df_data

def process_data(area_list: List[str]) -> Tuple[pd.DataFrame, List[str], Dict]:
    """
    Processes data for multiple areas, handles exceptions, and collects results.

    Args:
        area_list (List[str]): A list of areas to process.

    Returns:
        Tuple[pd.DataFrame, List[str], Dict]: The processed data as a DataFrame,
                                              a list of failed areas, and a dictionary of responses.
    """
    df_data = []
    failed_areas = []
    responses = {}

    for area in area_list:
        try:
            tg1, tg2, prices_rate_info, url, tollJSON = scrape_area_data(area)
            responses[url] = {
                'tollJSON': tollJSON,
                'pricesRateInformation': prices_rate_info
            }
            df_data.extend(process_area_data(area, tg1, tg2, prices_rate_info))
        except Exception as e:
            logger.error(f"Failed to scrape data for area: {area}, Error: {e}")
            url = f"{BASE_URL}{area}"
            responses[url] = {'error': str(e)}
            failed_areas.append(area)

    return pd.DataFrame(df_data), failed_areas, responses

def compare_data(old_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
    """
    Compares old and new dataframes to identify changes in toll data.

    Args:
        old_df (pd.DataFrame): The previous toll data.
        new_df (pd.DataFrame): The newly scraped toll data.

    Returns:
        pd.DataFrame: A dataframe containing the comparison results, with a 'change' column
                      indicating whether each row is 'Updated', 'New', 'Removed', or 'Unchanged'.
    """
    comparison_df = pd.merge(old_df, new_df, on=['area', 'pricetitle', 'vehicle_type', 'time', 'tg_type'], how='outer', suffixes=('_old', '_new'), indicator=True)
    comparison_df['change'] = comparison_df.apply(
        lambda row: 'Updated' if row['_merge'] == 'both' and (
            row['without_agreement_old'] != row['without_agreement_new'] or 
            row['with_agreement_old'] != row['with_agreement_new']
        ) else 'New' if row['_merge'] == 'right_only' else 'Removed' if row['_merge'] == 'left_only' else 'Unchanged',
        axis=1
    )
    return comparison_df

if __name__ == "__main__":
    """
    Main execution block that sets up the output directory, processes the data,
    and handles saving of the data and comparison results.
    """
    current_date = datetime.now().strftime('%Y-%m-%d')
    output_dir = f'output_{current_date}'
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    logger.info(f"Starting data scraping for {len(AREA_LIST)} areas")
    df, failed_areas, responses = process_data(AREA_LIST)
    
    csv_path = os.path.join(output_dir, f'data-{current_date}.csv')
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    logger.info(f"Data saved to {csv_path}")

    prev_csv_path = os.path.join(output_dir, 'previous_data.csv')
    if os.path.exists(prev_csv_path):
        old_df = pd.read_csv(prev_csv_path, encoding='utf-8-sig')
        comparison_df = compare_data(old_df, df)
        comparison_csv_path = os.path.join(output_dir, 'comparison.csv')
        comparison_df.to_csv(comparison_csv_path, index=False, encoding='utf-8-sig')
        logger.info(f"Comparison data saved to {comparison_csv_path}")

    df.to_csv(prev_csv_path, index=False, encoding='utf-8-sig')

    if failed_areas:
        logger.warning(f"Failed to scrape {len(failed_areas)} areas")
        failed_areas_path = os.path.join(output_dir, 'failed_areas.txt')
        with open(failed_areas_path, 'w') as file:
            for area in failed_areas:
                file.write(f"{area}\n")

    responses_path = os.path.join(output_dir, 'responses.json')
    with open(responses_path, 'w') as file:
        json.dump(responses, file, indent=4)
