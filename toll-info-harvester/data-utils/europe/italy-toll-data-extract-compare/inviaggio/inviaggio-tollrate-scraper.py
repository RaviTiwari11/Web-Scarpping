import pandas as pd
import asyncio
import aiohttp
import itertools
import time
from tqdm import tqdm
import json
from typing import List, Dict, Any
from datetime import datetime
import os
from itertools import combinations_with_replacement

class TollRateScraper:
    def __init__(self, 
                 batch_size=1000, 
                 vehicle_classes=[10, 20, 30, 40, 50], 
                 use_proxy=False, 
                 proxy_address=None):
        """
        Initialize TollRateScraper with configurable parameters
        
        :param batch_size: Number of combinations to process in each batch
        :param vehicle_classes: List of vehicle class codes to scrape
        :param use_proxy: Flag to enable/disable proxy
        :param proxy_address: Proxy server address (IP:PORT)
        """
        self.batch_size = batch_size
        self.vehicle_classes = vehicle_classes
        self.use_proxy = use_proxy
        self.proxy_address = proxy_address
        
        self.url = "https://inviaggio.autobspd.it/en/tolls-and-payments?p_p_id=it_intesys_calcolo_pedaggio_portlet_CalcoloPedaggioPortlet_INSTANCE_Egwz9Qjpp0c9&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_resource_id=%2Ftraffic-table&p_p_cacheability=cacheLevelPage"
        
        self.timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.checkpoint_dir = 'checkpoints'
        os.makedirs(self.checkpoint_dir, exist_ok=True)

    async def get_toll_rate(self, 
                           session: aiohttp.ClientSession, 
                           entry_value: int, 
                           exit_value: int,
                           vehicle_class: int) -> Dict[str, Any]:
        """
        Make async API request to get toll rate for a specific entry-exit combination
        """
        # Skip if entry and exit are same
        if entry_value == exit_value:
            return {
                'entry_value': entry_value,
                'exit_value': exit_value,
                'vehicle_class': vehicle_class,
                'toll_rate': -1
            }
            
        payload = f"_it_intesys_calcolo_pedaggio_portlet_CalcoloPedaggioPortlet_INSTANCE_Egwz9Qjpp0c9_entrata={entry_value}&_it_intesys_calcolo_pedaggio_portlet_CalcoloPedaggioPortlet_INSTANCE_Egwz9Qjpp0c9_uscita={exit_value}&_it_intesys_calcolo_pedaggio_portlet_CalcoloPedaggioPortlet_INSTANCE_Egwz9Qjpp0c9_classe={vehicle_class}"
        
        headers = {
            'Accept': '/',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Origin': 'https://inviaggio.autobspd.it',
            'Referer': 'https://inviaggio.autobspd.it/en/tolls-and-payments',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
        }
        
        max_retries = 3
        retry_delay = 2

        for attempt in range(max_retries):
            try:
                async with session.post(self.url, headers=headers, data=payload) as response:
                    if response.status == 200:
                        text = await response.text()
                        if "€" in text:
                            rate = text.split("€")[1].split("<")[0].strip()
                            rate = float(rate.replace(",", "."))
                            return {
                                'entry_value': entry_value,
                                'exit_value': exit_value,
                                'vehicle_class': vehicle_class,
                                'toll_rate': rate
                            }
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay)
                        continue
            except Exception as e:
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    continue
                print(f"Error fetching rate for {entry_value}-{exit_value}-{vehicle_class}: {str(e)}")
        
        return {
            'entry_value': entry_value,
            'exit_value': exit_value,
            'vehicle_class': vehicle_class,
            'toll_rate': None
        }

    async def process_batch(self, 
                           session: aiohttp.ClientSession, 
                           batch: List[tuple], 
                           vehicle_class: int,
                           pbar: tqdm) -> List[Dict[str, Any]]:
        """
        Process a batch of combinations concurrently
        """
        tasks = []
        for entry_value, exit_value in batch:
            tasks.append(self.get_toll_rate(session, entry_value, exit_value, vehicle_class))
        
        results = await asyncio.gather(*tasks)
        pbar.update(len(batch))
        return results

    def save_checkpoint(self, results: List[Dict], vehicle_class: int, batch_num: int, df: pd.DataFrame):
        """
        Save results checkpoint after each batch
        """
        # Create filename with vehicle class
        csv_filename = f'toll_rates_class_{vehicle_class}_{self.timestamp}.csv'
        
        # Save batch results
        checkpoint_file = os.path.join(self.checkpoint_dir, f'batch_{vehicle_class}_{batch_num}_{self.timestamp}.json')
        with open(checkpoint_file, 'w') as f:
            json.dump(results, f, indent=4)

        # Update and save main CSV file
        batch_df = pd.DataFrame(results)
        if not batch_df.empty:
            batch_df = batch_df.merge(
                df[['value', 'name']].rename(columns={'value': 'entry_value', 'name': 'entry_location'}),
                on='entry_value'
            )
            batch_df = batch_df.merge(
                df[['value', 'name']].rename(columns={'value': 'exit_value', 'name': 'exit_location'}),
                on='exit_value'
            )
            
            # Reorder columns
            batch_df = batch_df[[
                'entry_location', 'entry_value',
                'exit_location', 'exit_value',
                'vehicle_class', 'toll_rate'
            ]]
            
            # Append or create main CSV file
            if os.path.exists(csv_filename):
                batch_df.to_csv(csv_filename, mode='a', header=False, index=False)
            else:
                batch_df.to_csv(csv_filename, index=False)

    async def run(self):
        # Read the CSV file
        df = pd.read_csv('entrance_toll_stations.csv')
        
        # Create a list of all values
        values = df['value'].unique().tolist()
        values.sort()  # Sort to ensure consistent ordering
        
        # Create combinations using combinations_with_replacement
        combinations_list = list(combinations_with_replacement(values, 2))
        
        # Prepare connector with proxy if enabled
        connector_kwargs = {'limit_per_host': 20}
        if self.use_proxy and self.proxy_address:
            connector_kwargs['proxy'] = f'http://{self.proxy_address}'
            print(f"Using proxy: {self.proxy_address}")
        
        # Process for each vehicle class
        for vehicle_class in self.vehicle_classes:
            print(f"\nProcessing for vehicle class: {vehicle_class}")
            
            # Calculate total number of combinations
            total_combinations = len(combinations_list)
            
            # Create progress bar
            pbar = tqdm(total=total_combinations, desc=f"Fetching toll rates (Class {vehicle_class})")
            
            # Create batches
            batches = [combinations_list[i:i + self.batch_size] 
                      for i in range(0, len(combinations_list), self.batch_size)]
            
            # Create TCP connector
            connector = aiohttp.TCPConnector(**connector_kwargs)
            
            # Initialize results list
            all_results = []
            
            # Process batches
            async with aiohttp.ClientSession(connector=connector) as session:
                for batch_num, batch in enumerate(batches, 1):
                    # Process batch
                    batch_results = await self.process_batch(session, batch, vehicle_class, pbar)
                    
                    # Save checkpoint and update main files
                    self.save_checkpoint(batch_results, vehicle_class, batch_num, df)
                    
                    all_results.extend(batch_results)
                    
                    # Add delay between batches
                    await asyncio.sleep(1)
            
            pbar.close()
            
            # Save final JSON with results for this vehicle class
            json_filename = f'toll_rates_class_{vehicle_class}_{self.timestamp}.json'
            with open(json_filename, 'w') as f:
                json.dump(all_results, f, indent=4)
            
            print(f"Completed processing for class {vehicle_class}!")
        
        print("\nOverall process completed.")
        print(f"Results saved in current directory and checkpoints in '{self.checkpoint_dir}' directory")

async def main():
    # Example usage with proxy
    # scraper = TollRateScraper(
    #     batch_size=1000,  # Number of combinations per batch
    #     vehicle_classes=[10, 20, 30, 40, 50],  # Vehicle classes to scrape
    #     use_proxy=True,  # Enable proxy
    #     proxy_address='123.45.67.89:8080'  # Replace with your proxy
    # )
    
    # Alternatively, without proxy
    scraper = TollRateScraper(
        batch_size=1000,
        vehicle_classes=[10, 20, 30, 40, 50],
        use_proxy=False
    )
    
    await scraper.run()

if __name__ == "__main__":
    asyncio.run(main())