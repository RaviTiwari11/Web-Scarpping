from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import pandas as pd
import time

def scrape_toll_stations(use_proxy=False, proxy_address=None):
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')

    # Add proxy configuration if enabled
    if use_proxy and proxy_address:
        if not isinstance(proxy_address, str):
            raise ValueError("Proxy address must be a string in format 'IP:PORT'")
        
        # Add proxy to Chrome options
        chrome_options.add_argument(f'--proxy-server={proxy_address}')
        print(f"Using proxy: {proxy_address}")
    # Initialize the driver
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # Navigate to the website
        driver.get("https://inviaggio.autobspd.it/en/tolls-and-payments")
        
        # XPaths for both select elements
        xpaths = {
            'entrance': '//*[@id="_it_intesys_calcolo_pedaggio_portlet_CalcoloPedaggioPortlet_INSTANCE_Egwz9Qjpp0c9_entrata"]',
            'exit': '//*[@id="_it_intesys_calcolo_pedaggio_portlet_CalcoloPedaggioPortlet_INSTANCE_Egwz9Qjpp0c9_uscita"]'
        }
        
        # JavaScript to extract data
        script = """
        var select = arguments[0];
        var options = select.getElementsByTagName('option');
        var data = [];
        for(var i = 0; i < options.length; i++) {
            if(options[i].value) {
                data.push({
                    value: options[i].value,
                    name: options[i].textContent.trim()
                });
            }
        }
        return data;
        """
        
        all_data = []
        
        # Wait and scrape for each select element
        wait = WebDriverWait(driver, 10)
        
        for select_type, xpath in xpaths.items():
            # Wait for element and get data
            select_element = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
            time.sleep(2)  # Small delay to ensure options are loaded
            
            # Extract data
            toll_stations = driver.execute_script(script, select_element)
            
            # Add source information to each entry
            for station in toll_stations:
                station['source'] = select_type
            
            all_data.extend(toll_stations)
        
        # Convert to DataFrame
        df = pd.DataFrame(all_data)
        
        # Save complete dataset
        filename_suffix = f"_proxy_{proxy_address.replace(':', '_')}" if use_proxy else ""
        df.to_csv(f'all_toll_stations{filename_suffix}.csv', index=False, encoding='utf-8')
        print(f"Successfully scraped {len(all_data)} total toll stations.")
        
        # Create separate DataFrames for analysis
        entrance_df = df[df['source'] == 'entrance'].copy()
        exit_df = df[df['source'] == 'exit'].copy()
        
        # Save separate files
        entrance_df.to_csv(f'entrance_toll_stations{filename_suffix}.csv', index=False, encoding='utf-8')
        exit_df.to_csv(f'exit_toll_stations{filename_suffix}.csv', index=False, encoding='utf-8')
        
        # Print summary
        print("\nSummary:")
        print(f"Entrance stations: {len(entrance_df)}")
        print(f"Exit stations: {len(exit_df)}")
        
        # Compare the stations
        entrance_set = set(entrance_df['value'])
        exit_set = set(exit_df['value'])
        
        # Find stations that appear in both lists
        common_stations = entrance_set.intersection(exit_set)
        
        print(f"\nStations that appear in both entrance and exit: {len(common_stations)}")
        print(f"Stations unique to entrance: {len(entrance_set - exit_set)}")
        print(f"Stations unique to exit: {len(exit_set - entrance_set)}")
        
        # Print first few entries from each
        print("\nFirst few entrance stations:")
        print(entrance_df.head())
        print("\nFirst few exit stations:")
        print(exit_df.head())
        
        return df, entrance_df, exit_df
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    # Example usage
    # Scrape without proxy
    complete_df, entrance_df, exit_df = scrape_toll_stations(use_proxy=False)
    
    # Scrape with proxy (replace with a valid proxy)
    # complete_df, entrance_df, exit_df = scrape_toll_stations(
    #     use_proxy=True, 
    #     proxy_address='123.45.67.89:8080'
    # )