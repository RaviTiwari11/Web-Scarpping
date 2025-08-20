import requests
import json
import csv
import pandas as pd
from itertools import combinations
from typing import List, Tuple, Dict
from pathlib import Path
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('toll_plaza_processor.log'),
        logging.StreamHandler()
    ]
)

class TollPlazaProcessor:
    def __init__(self, base_dir: str = 'toll_plazas'):
        """Initialize processor with directory paths."""
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        
        self.json_file = self.base_dir / 'caselli.json'
        self.csv_file = self.base_dir / 'caselli.csv'
        self.combinations_file = self.base_dir / 'station_combinations.csv'

    def download_toll_plaza_data(self) -> bool:
        """Download toll plaza data from API."""
        url = "https://viabilita.autostrade.it/json/caselli.json"
        
        try:
            logging.info("Downloading toll plaza data...")
            response = requests.get(url)
            response.raise_for_status()
            
            data = response.json()
            
            # Save JSON
            with open(self.json_file, 'w') as f:
                json.dump(data, f, indent=4)
            logging.info(f"Data saved to {self.json_file}")
            
            # Process and save CSV
            results = data.get("results", [])
            if not results:
                logging.error("No results found in the data")
                return False
            
            # Flatten address data
            for result in results:
                address = result.pop('address', {})
                result.update(address)
            
            # Save CSV
            keys = results[0].keys()
            with open(self.csv_file, 'w', newline='') as f:
                dict_writer = csv.DictWriter(f, fieldnames=keys)
                dict_writer.writeheader()
                dict_writer.writerows(results)
            
            logging.info(f"Data saved to {self.csv_file}")
            return True
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Failed to download data: {e}")
            return False
        except Exception as e:
            logging.error(f"Error processing data: {e}")
            return False

    def create_special_station_row(self, c_ret: int) -> dict:
        """Create a data row for special station 997."""
        return {
            'c_stz': 997,
            'c_ret': c_ret,
            'description': 'Special Station 997',
            'entrata': 'Special Entry',
            'uscita': 'Special Exit',
            'type': 'SPECIAL',
            'c_str': 'SPECIAL'
        }

    def get_row_data(self, row) -> dict:
        """Extract relevant data from a DataFrame row."""
        return {
            'description': row['description'],
            'entrata': row['entrata'],
            'uscita': row['uscita'],
            'type': row['type'],
            'c_str': row['c_str']
        }

    def generate_station_combinations(self) -> bool:
        """Generate station combinations from CSV data."""
        try:
            df = pd.read_csv(self.csv_file)
            logging.info(f"Loaded {len(df)} rows from {self.csv_file}")
            
            combinations_data = []
            special_station = 997
            
            # Process each c_ret group
            for c_ret, group in df.groupby('c_ret'):
                logging.info(f"Processing group with c_ret = {c_ret}")
                
                special_row_data = self.create_special_station_row(c_ret)
                stations = sorted(group['c_stz'].unique())
                
                # Generate 997 combinations
                non_special_stations = [s for s in stations if s != special_station]
                for station in non_special_stations:
                    station_row = group[group['c_stz'] == station].iloc[0]
                    station_data = self.get_row_data(station_row)
                    
                    combinations_data.append({
                        'start_station': station,
                        'end_station': special_station,
                        'c_ret': c_ret,
                        'start_description': station_data['description'],
                        'end_description': special_row_data['description'],
                        'start_entrata': station_data['entrata'],
                        'end_uscita': special_row_data['uscita'],
                        'start_type': station_data['type'],
                        'end_type': special_row_data['type'],
                        'start_c_str': station_data['c_str'],
                        'end_c_str': special_row_data['c_str'],
                        'involves_997': True
                    })
                
                # Generate regular combinations
                processed_pairs = set()
                for start_stz, end_stz in combinations(stations, 2):
                    pair_key = (min(start_stz, end_stz), max(start_stz, end_stz))
                    if pair_key not in processed_pairs and start_stz != special_station and end_stz != special_station:
                        processed_pairs.add(pair_key)
                        
                        start_row = group[group['c_stz'] == start_stz].iloc[0]
                        end_row = group[group['c_stz'] == end_stz].iloc[0]
                        
                        start_data = self.get_row_data(start_row)
                        end_data = self.get_row_data(end_row)
                        
                        combinations_data.append({
                            'start_station': start_stz,
                            'end_station': end_stz,
                            'c_ret': c_ret,
                            'start_description': start_data['description'],
                            'end_description': end_data['description'],
                            'start_entrata': start_data['entrata'],
                            'end_uscita': end_data['uscita'],
                            'start_type': start_data['type'],
                            'end_type': end_data['type'],
                            'start_c_str': start_data['c_str'],
                            'end_c_str': end_data['c_str'],
                            'involves_997': False
                        })
            
            # Create and save final DataFrame
            combinations_df = pd.DataFrame(combinations_data)
            combinations_df['is_same_road'] = combinations_df['start_c_str'] == combinations_df['end_c_str']
            combinations_df['pair_id'] = range(1, len(combinations_df) + 1)
            
            combinations_df.to_csv(self.combinations_file, index=False)
            
            # Log statistics
            self._log_statistics(combinations_df)
            
            return True
            
        except Exception as e:
            logging.error(f"Error generating combinations: {e}")
            return False

    def _log_statistics(self, df: pd.DataFrame):
        """Log summary statistics for the combinations."""
        logging.info("\nCombinations Statistics:")
        logging.info(f"Total combinations generated: {len(df)}")
        logging.info(f"Unique start stations: {df['start_station'].nunique()}")
        logging.info(f"Unique end stations: {df['end_station'].nunique()}")
        logging.info("\nCombinations per c_ret value:")
        logging.info(df['c_ret'].value_counts().to_string())
        logging.info(f"\nSame road combinations: {df['is_same_road'].sum()}")
        logging.info(f"Different road combinations: {(~df['is_same_road']).sum()}")
        logging.info(f"Combinations with station 997: {df['involves_997'].sum()}")

def main():
    """Main function to run the entire process."""
    processor = TollPlazaProcessor()
    
    # Download and process data
    if processor.download_toll_plaza_data():
        logging.info("Successfully downloaded toll plaza data")
        
        # Generate combinations
        if processor.generate_station_combinations():
            logging.info("Successfully generated station combinations")
        else:
            logging.error("Failed to generate station combinations")
    else:
        logging.error("Failed to download toll plaza data")

if __name__ == "__main__":
    main()