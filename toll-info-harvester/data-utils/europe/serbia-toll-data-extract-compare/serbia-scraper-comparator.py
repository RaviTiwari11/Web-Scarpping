import requests
from bs4 import BeautifulSoup
from ast import literal_eval
import pandas as pd
import os
from datetime import datetime
import certifi

def fetch_html(url):
    response = requests.get(url, verify=certifi.where())
    response.raise_for_status()  # Raise an HTTPError for bad responses
    return response.content

def parse_html(html_content):
    soup = BeautifulSoup(html_content, "html.parser")
    script_content = soup.find("script", language="Javascript").string   
    return script_content.split(";")[2:]

def extract_data(text_array):
    data_list = []
    for i in text_array:
        if i:
            dist, rate = i.split(" = ")
            try:
                data_list.append([dist, literal_eval(rate)]) 
            except (ValueError, SyntaxError):
                data_list.append([dist, rate])  
    return data_list

def create_dataframe(data_list):
    df1 = pd.DataFrame(data_list, columns=["distance", "rate"])
    df2 = pd.DataFrame(df1["rate"].tolist(), index=df1.index)
    df_final = pd.merge(df1, df2, left_index=True, right_index=True)
    return df_final

def save_to_csv(df, filename):
    df.to_csv(filename, index=False)

def load_previous_data(filename):
    if os.path.exists(filename):
        return pd.read_csv(filename)
    return None

def compare_data(df_new, df_old):
    if df_new.equals(df_old):
        return False  # No change
    else:
        return True  # Change detected

def get_latest_file(directory, prefix):
    files = [f for f in os.listdir(directory) if f.startswith(prefix) and f.endswith(".csv")]
    files.sort()
    return files[-1] if files else None

def main(url, directory, prefix):
    current_date = datetime.now().strftime("%Y-%m-%d")
    output_filename = f"{prefix}-{current_date}.csv"
    
    html_content = fetch_html(url)
    text_array = parse_html(html_content)
    data_list = extract_data(text_array)
    df_new = create_dataframe(data_list)
    
    latest_file = get_latest_file(directory, prefix)
    if latest_file:
        df_old = load_previous_data(os.path.join(directory, latest_file))
        if df_old is not None:
            if compare_data(df_new, df_old):
                print("Data has changed compared to the previous scrape.")
            else:
                print("No changes detected compared to the previous scrape.")
        else:
            print("No previous data found. Saving new data.")
    else:
        print("No previous data found. Saving new data.")
    
    save_to_csv(df_new, os.path.join(directory, output_filename))

if __name__ == "__main__":
    url = "https://www.putevi-srbije.rs/index.php/en/kategorizacija-vozila-cenovnik-putarine-2"
    directory = "."
    prefix = "tolls"
    main(url, directory, prefix)
