import requests
from bs4 import BeautifulSoup
import pandas as pd
import os
from pathlib import Path
from urllib.parse import urljoin
import zipfile
import io
from datetime import datetime

def download_and_extract_toll_tables():
    """
    Downloads and extracts the first two toll table files from the BALM website.
    """
    url = "https://www.balm.bund.de/EN/Topics/HGVTolls/Tolltable/tolltable.html"
    download_dir = "toll_tables"
    
    # Create directories
    if not os.path.exists(download_dir):
        os.makedirs(download_dir)
    
    try:
        # Add headers to mimic a browser request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        print("Fetching webpage...")
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find all links that contain 'zip' text
        zip_links = []
        for link in soup.find_all('a'):
            if 'zip' in link.get_text().lower():
                # Get the heading text above this link
                heading = link.find_previous(['h2', 'h3', 'h4', 'p'])
                heading_text = heading.get_text().strip() if heading else ''
                
                zip_links.append({
                    'href': link.get('href'),
                    'text': heading_text,
                    'link_text': link.get_text().strip()
                })
        
        if not zip_links:
            print("\nNo ZIP file links found on the page.")
            return False
        
        # Process only the first two files
        extracted_dirs = []
        for index, zip_info in enumerate(zip_links[:2]):
            absolute_url = urljoin(url, zip_info['href'])
            
            # Determine the correct directory name based on heading
            if "Current Toll Table" in zip_info['text']:
                base_name = "Current_Toll_Table"
            else:
                base_name = "Toll_Tables_2024"
            
            print(f"\nDownloading: {zip_info['text']}")
            
            try:
                # Download the ZIP file
                zip_response = requests.get(absolute_url, headers=headers)
                zip_response.raise_for_status()
                
                # Create a folder for extracted contents
                extract_dir = os.path.join(download_dir, base_name)
                if not os.path.exists(extract_dir):
                    os.makedirs(extract_dir)
                
                # Extract the ZIP contents directly from memory
                try:
                    with zipfile.ZipFile(io.BytesIO(zip_response.content)) as zip_ref:
                        zip_ref.extractall(extract_dir)
                    print(f"Successfully extracted files to: {extract_dir}")
                    extracted_dirs.append(extract_dir)
                    
                    # List extracted files
                    extracted_files = os.listdir(extract_dir)
                    print("Extracted files:")
                    for file in extracted_files:
                        print(f"- {file}")
                
                except zipfile.BadZipFile:
                    print("Error: The downloaded file is not a valid ZIP file")
                    return False
                
            except requests.RequestException as e:
                print(f"Error downloading {absolute_url}: {str(e)}")
                return False
    
    except requests.RequestException as e:
        print(f"Error accessing the webpage: {str(e)}")
        return False
    except Exception as e:
        print(f"An unexpected error occurred: {str(e)}")
        return False
    
    return True

def read_excel_file(file_path):
    """
    Read Excel file starting from second row.
    """
    try:
        # Skip first row, use second row as headers
        df = pd.read_excel(file_path, skiprows=1)
        return df
    except Exception as e:
        print(f"Error reading file {file_path}: {str(e)}")
        return None

def get_date_from_filename(filename):
    """
    Extract date from filename like '2024-11-17_Mauttabelle.xlsx'
    """
    try:
        date_str = os.path.basename(filename).split('_')[0]
        return datetime.strptime(date_str, '%Y-%m-%d')
    except Exception as e:
        print(f"Error parsing date from filename {filename}: {str(e)}")
        return None

def find_and_sort_files():
    """
    Find files and determine which is newer/older based on dates in filenames.
    """
    base_dir = "toll_tables"
    current_dir = os.path.join(base_dir, "Current_Toll_Table")
    history_dir = os.path.join(base_dir, "Toll_Tables_2024")
    
    all_files = []
    
    # Collect files from both directories
    for directory in [current_dir, history_dir]:
        if os.path.exists(directory):
            files = [os.path.join(directory, f) for f in os.listdir(directory) 
                    if f.endswith('Mauttabelle.xlsx')]
            all_files.extend(files)
    
    if not all_files:
        print("No files found in directories")
        return None, None
    
    dated_files = [(f, get_date_from_filename(f)) for f in all_files]
    dated_files = [(f, d) for f, d in dated_files if d is not None]
    dated_files.sort(key=lambda x: x[1])
    
    if len(dated_files) >= 2:
        return dated_files[-2][0], dated_files[-1][0]
    return None, None

def compare_ids(old_file, new_file, output_dir):
    """
    Compare IDs between files and create report of added/removed entries.
    Save as CSV with UTF-8-SIG encoding.
    """
    print(f"Reading files...")
    df_old = read_excel_file(old_file)
    df_new = read_excel_file(new_file)
    
    if df_old is None or df_new is None:
        return
    
    print(f"Comparing IDs...")
    
    # Get all IDs from both files
    old_ids = set(df_old['Abschnitts-ID'])
    new_ids = set(df_new['Abschnitts-ID'])
    
    # Find added and removed IDs
    added_ids = new_ids - old_ids
    removed_ids = old_ids - new_ids
    
    # Create dataframes for added and removed entries
    added_entries = df_new[df_new['Abschnitts-ID'].isin(added_ids)].copy()
    removed_entries = df_old[df_old['Abschnitts-ID'].isin(removed_ids)].copy()
    
    # Add status flags
    added_entries['Status'] = 'Added'
    removed_entries['Status'] = 'Removed'
    
    # Combine results
    result_df = pd.concat([added_entries, removed_entries])
    
    # Sort by Status and ID
    result_df = result_df.sort_values(['Status', 'Abschnitts-ID'])
    
    # Get dates for filename
    old_date = get_date_from_filename(old_file).strftime('%Y%m%d')
    new_date = get_date_from_filename(new_file).strftime('%Y%m%d')
    
    # Save as CSV with UTF-8-SIG encoding
    output_file = os.path.join(output_dir, f'id_changes_{old_date}_vs_{new_date}.csv')
    result_df.to_csv(output_file, index=False, encoding='utf-8-sig', sep=';')
    
    # Print summary
    print(f"\nComparison Summary:")
    print(f"Total IDs in old file: {len(old_ids)}")
    print(f"Total IDs in new file: {len(new_ids)}")
    print(f"Added IDs: {len(added_ids)}")
    print(f"Removed IDs: {len(removed_ids)}")
    print(f"\nReport saved to: {output_file}")
    
    # Print some example IDs if there are changes
    if added_ids:
        print(f"\nExample added IDs (up to 5): {list(added_ids)[:5]}")
    if removed_ids:
        print(f"Example removed IDs (up to 5): {list(removed_ids)[:5]}")

def main():
    print("Step 1: Downloading and extracting toll tables...")
    if not download_and_extract_toll_tables():
        print("Failed to download and extract files. Stopping process.")
        return
    
    print("\nStep 2: Comparing toll tables...")
    # Find and sort files by date
    old_file, new_file = find_and_sort_files()
    
    if not old_file or not new_file:
        print("Could not find or properly sort the required Excel files")
        return
    
    print(f"\nComparing:")
    print(f"Old file: {old_file}")
    print(f"New file: {new_file}")
    
    # Create output directory for reports
    output_dir = os.path.join("toll_tables", "comparison_reports")
    os.makedirs(output_dir, exist_ok=True)
    
    # Run comparison
    compare_ids(old_file, new_file, output_dir)

if __name__ == "__main__":
    main()