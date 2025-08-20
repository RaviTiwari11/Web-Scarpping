import requests
from bs4 import BeautifulSoup
import csv
import os
from datetime import datetime, timedelta
import pandas as pd
import time

# Define the URL for the form submission
form_action_url = "https://superstradapedemontanaveneta.it/calcolatore-pedaggi/"

# Define the headers as seen in the cURL command
headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "max-age=0",
    "Connection": "keep-alive",
    "Content-Type": "application/x-www-form-urlencoded",
    "Origin": "https://superstradapedemontanaveneta.it",
    "Referer": "https://superstradapedemontanaveneta.it/calcolatore-pedaggi/",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "sec-ch-ua": '"Google Chrome";v="125", "Chromium";v="125", "Not.A/Brand";v="24"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"macOS"',
    "Cookie": "_gid=GA1.2.286417029.1718004318; cookie_notice_accepted=true; boxzilla_box_2534=true; _ga_2Y9EVJ37M1=GS1.1.1718010015.7.1.1718012371.0.0.0; _ga=GA1.1.561758587.1717597291",
}

# Define the possible values for entry plaza, exit plaza, and vehicle class
entry_plazas = [
    "ALTIVOLE",
    "BASSANO DEL GRAPPA OVEST",
    "BASSANO DEL GRAPPA EST-ROSA",
    "BREGANZE",
    "COLCERESA",
    "LORIA-MUSSOLENTE",
    "MALO",
    "MONTECCHIO NORD",
    "MONTECCHIO SUD",
    "MONTEBELLUNA",
    "POVEGLIANO",
    "RIESE PIO X",
    "SPRESIANO",
    "TREVISO SPV - A27",
    "VALDASTICO",
    "VALLE AGNO",
]
exit_plazas = [
    "ALTIVOLE",
    "BASSANO DEL GRAPPA OVEST",
    "BASSANO DEL GRAPPA EST-ROSA",
    "BREGANZE",
    "COLCERESA",
    "LORIA-MUSSOLENTE",
    "MALO",
    "MONTECCHIO NORD",
    "MONTECCHIO SUD",
    "MONTEBELLUNA",
    "POVEGLIANO",
    "RIESE PIO X",
    "SPRESIANO",
    "TREVISO SPV - A27",
    "VALDASTICO",
    "VALLE AGNO",
]
vehicle_classes = ["1", "2", "3", "4", "5"]


# Function to submit the form and extract data with retry logic
def fetch_toll_data(entry, exit, vehicle_class, writer, retries=3, backoff_factor=1):
    form_data = {
        "start_casello": entry,
        "end_casello": exit,
        "classe_veicolo": vehicle_class,
        "operation": "calcolo",
    }

    for attempt in range(retries):
        try:
            response = requests.post(
                form_action_url, headers=headers, data=form_data, timeout=10
            )
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                table = soup.find("table")
                if table:
                    rows = table.find_all("tr")[1:]  # Skip the header row
                    for row in rows:
                        cols = row.find_all("td")
                        cols = [col.text.strip() for col in cols]
                        if (
                            len(cols) == 2
                            and cols[1] != "Euro"
                            and cols[1].strip() != ""
                        ):  # Ensure there are two columns, the rate is not 'Euro', and not empty
                            rate_str = (
                                cols[1].replace("€", "").replace(",", ".").strip()
                            )
                            try:
                                rate = float(rate_str)
                                print(
                                    f"Entry: {entry}, Exit: {exit}, Classe: {vehicle_class}, Rates: {rate}"
                                )
                                writer.writerow([vehicle_class, entry, exit, rate])
                            except ValueError:
                                print(
                                    f"Could not convert rate '{rate_str}' to float for Entry: {entry}, Exit: {exit}, Classe: {vehicle_class}"
                                )
                return
            else:
                print(
                    f"Failed to retrieve data for Entry: {entry}, Exit: {exit}, Classe: {vehicle_class}. Status code: {response.status_code}"
                )
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            print(f"Attempt {attempt + 1} failed with error: {e}")
            if attempt + 1 == retries:
                print(
                    f"All {retries} attempts failed for Entry: {entry}, Exit: {exit}, Classe: {vehicle_class}"
                )
            else:
                wait_time = backoff_factor * (2**attempt)
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)


# Prepare to write to CSV
def prepare_csv(output_file):
    csv_headers = ["Classe", "Entry", "Exit", "Rates"]
    file = open(output_file, mode="w", newline="", encoding="utf-8")
    writer = csv.writer(file)
    writer.writerow(csv_headers)
    return file, writer


def compare_with_previous_day(current_file, previous_file):
    if not os.path.exists(previous_file):
        print("No old data available for comparison.")
        return

    current_data = pd.read_csv(current_file)
    previous_data = pd.read_csv(previous_file)

    merged_data = pd.merge(
        current_data,
        previous_data,
        on=["Entry", "Exit", "Classe"],
        suffixes=("_current", "_previous"),
    )
    changes = merged_data[merged_data["Rates_current"] != merged_data["Rates_previous"]]

    if not changes.empty:
        print("Changes detected:")
        print(changes)
    else:
        print("No changes detected compared to previous day.")


def create_combined_matrix(current_file, output_file):
    data = pd.read_csv(current_file)
    combined_matrix = pd.DataFrame(
        index=entry_plazas,
        columns=pd.MultiIndex.from_product(
            [vehicle_classes, exit_plazas], names=["Class", "Exit"]
        ),
    )

    for vehicle_class in vehicle_classes:
        class_data = data[data["Classe"] == int(vehicle_class)]
        for _, row in class_data.iterrows():
            entry_index = row["Entry"]
            exit_index = (vehicle_class, row["Exit"])
            combined_matrix.loc[entry_index, exit_index] = row["Rates"]

    combined_matrix = combined_matrix.T
    combined_matrix.to_csv(output_file)
    print(f"Combined toll matrix has been written to {output_file}")


def main():
    # Set up the date for file naming
    date_str = datetime.now().strftime("%Y-%m-%d")
    output_dir = f"data/{date_str}"
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, "toll_data_spv.csv")
    combined_matrix_file = os.path.join(output_dir, "combined_toll_matrix.csv")

    # Prepare CSV writer
    file, writer = prepare_csv(output_file)

    try:
        # Iterate over the combinations and fetch data
        for entry in entry_plazas:
            for exit in exit_plazas:
                if entry == exit:
                    continue  # Skip if entry and exit are the same
                for vehicle_class in vehicle_classes:
                    fetch_toll_data(entry, exit, vehicle_class, writer)
    finally:
        file.close()

    print(f"Data has been written to {output_file}")

    # Compare with the previous day's data
    previous_date = datetime.now() - timedelta(days=1)
    previous_date_str = previous_date.strftime("%Y-%m-%d")
    previous_file = f"data/{previous_date_str}/toll_data_spv.csv"

    compare_with_previous_day(output_file, previous_file)

    # Create combined toll matrix
    create_combined_matrix(output_file, combined_matrix_file)


if __name__ == "__main__":
    main()
