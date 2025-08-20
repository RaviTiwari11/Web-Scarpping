import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
from datetime import datetime
import logging
from config import AUBASA_URL, AUBASA_OUTPUT_FOLDER


def fetch_html_content(url: str) -> str:
    """
    Fetches the HTML content from a given URL.
    
    Args:
        url (str): The URL to fetch the HTML content from.
        
    Returns:
        str: The HTML content of the page.
        
    Raises:
        RequestException: An error occurred while fetching the URL.
    """
    try:
        response = requests.get(url, verify=False)
        response.raise_for_status()
        return response.content
    except requests.RequestException as e:
        logging.error(f"Error fetching data from {url}: {e}")
        raise

def parse_html(content: str) -> BeautifulSoup:
    """
    Parses HTML content into a BeautifulSoup object.
    
    Args:
        content (str): The HTML content to parse.
        
    Returns:
        BeautifulSoup: A BeautifulSoup object representing the parsed HTML.
    """
    return BeautifulSoup(content, 'html.parser')

def extract_table_data(divs: list, start_index: int, end_index: int) -> pd.DataFrame:
    """
    Extracts table data from a list of div elements within a specified index range.
    
    Args:
        divs (list): A list of div elements containing the tables.
        start_index (int): The starting index for extraction.
        end_index (int): The ending index for extraction.
        
    Returns:
        pd.DataFrame: A DataFrame containing the extracted table data.
    """
    table_data = []
    for div in divs[start_index:end_index]:
        title = div.find('h2').text.strip()
        table = div.find('table')
        rows = table.find_all('tr')
        headers = [header.get_text(strip=True) for header in rows[0].find_all('th')][1:]
        
        for row in rows[1:]:
            cells = row.find_all(['th', 'td'])
            row_data = [cell.get_text(strip=True) for cell in cells][1:] + [title]
            table_data.append(row_data)
    
    return pd.DataFrame(table_data)

def extract_additional_table_data(divs: list, start_index: int) -> pd.DataFrame:
    """
    Extracts additional table data from a list of div elements starting from a specified index.
    
    Args:
        divs (list): A list of div elements containing the tables.
        start_index (int): The starting index for extraction.
        
    Returns:
        pd.DataFrame: A DataFrame containing the extracted additional table data.
    """
    table_data = []
    for div in divs[start_index:]:
        table = div.find('table')
        headers = [th.get_text(strip=True) for th in table.find('thead').find_all('td') if th.get_text(strip=True)]
        
        for j, row in enumerate(table.find('tbody').find_all('tr'), 1):
            cells = row.find_all('td')
            row_data = [cell.get_text(strip=True) for cell in cells][1:]
            if j > 1:
                row_data.append(row_data[1])
            row_data.append(headers[0].split('|')[1].strip())
            table_data.append(row_data)

    return pd.DataFrame(table_data)

def main():
    """
    Main function to fetch HTML content, parse it, extract table data, and save it to a CSV file.
    """
    html_content = fetch_html_content(AUBASA_URL)
    soup = parse_html(html_content)
    
    divs = soup.find_all('div', class_=re.compile(r'wpb_text_column wpb_content_element vc_custom_\d+'))
    df1 = extract_table_data(divs, 0, 6)
    df2 = extract_additional_table_data(divs, 6)
    
    df = pd.concat([df1, df2], ignore_index=True)
    df.columns = ['Vehicle Category', 'Normal Rates', 'Peak Rates/ Discounted Rates', 'Plaza Name']
    
    current_date = datetime.now().strftime('%Y-%m-%d')
    output_path = f"{AUBASA_OUTPUT_FOLDER}/Aubasa-toll-rates-{current_date}.csv"
    
    df.to_csv(output_path, index=False, encoding='utf-8-sig')
    logging.info(f"Data saved to {output_path}")

if __name__ == "__main__":
    main()
