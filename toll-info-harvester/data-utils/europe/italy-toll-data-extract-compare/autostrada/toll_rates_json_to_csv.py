import json
import pandas as pd
from typing import Dict, List
import logging
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('json_to_csv_converter.log'),
        logging.StreamHandler()
    ]
)

def parse_toll_record(key: str, data: Dict) -> Dict:
    """
    Parse a single toll record from the JSON data.
    
    Args:
        key: The composite key (start_station_end_station_c_ret)
        data: The toll record data
    
    Returns:
        Dictionary containing parsed data
    """
    # Split the key into components
    start_station, end_station, c_ret = map(int, key.split('_'))
    
    # Initialize the base record
    record = {
        'start_station': start_station,
        'end_station': end_station,
        'c_ret': c_ret,
        'timestamp': data['timestamp'],
        'start_description': data['metadata']['start_description'],
        'end_description': data['metadata']['end_description'],
        'involves_997': data['metadata']['involves_997'],
        'is_same_road': data['metadata']['is_same_road'],
        'proxy_used': data['metadata']['proxy_used']
    }
    
    # Add toll costs and kilometers for each vehicle class
    if 'response' in data and 'results' in data['response'] and data['response']['results']:
        costi = data['response']['results'][0]['costiPedaggio']
        for cost in costi:
            class_type = cost['tDesCla']
            record[f'toll_class_{class_type}'] = cost['euro']
            record[f'km_class_{class_type}'] = cost['km']
    
    return record

def convert_json_to_csv(input_json: str, output_csv: str, error_csv: str):
    """
    Convert toll rates JSON file to CSV format.
    
    Args:
        input_json: Path to input JSON file
        output_csv: Path to output CSV file for successful records
        error_csv: Path to output CSV file for error records
    """
    logging.info(f"Starting conversion from {input_json}")
    
    try:
        # Load JSON data
        with open(input_json, 'r') as f:
            data = json.load(f)
        
        logging.info(f"Loaded {len(data)} records from JSON")
        
        # Process records
        successful_records = []
        error_records = []
        
        for key, record in data.items():
            try:
                if 'error' in record:
                    # Handle error records
                    error_records.append({
                        'key': key,
                        'timestamp': record['timestamp'],
                        'error': record['error'],
                        'start_description': record['metadata']['start_description'],
                        'end_description': record['metadata']['end_description'],
                        'involves_997': record['metadata']['involves_997'],
                        'is_same_road': record['metadata']['is_same_road'],
                        'proxy_used': record['metadata']['proxy_used']
                    })
                else:
                    # Parse successful records
                    parsed_record = parse_toll_record(key, record)
                    successful_records.append(parsed_record)
            except Exception as e:
                logging.error(f"Error processing record {key}: {e}")
                error_records.append({
                    'key': key,
                    'error': str(e)
                })
        
        # Convert to DataFrames and save
        if successful_records:
            success_df = pd.DataFrame(successful_records)
            
            # Reorder columns for better readability
            column_order = [
                'start_station', 'end_station', 'c_ret',
                'start_description', 'end_description',
                'toll_class_A', 'km_class_A',
                'toll_class_B', 'km_class_B',
                'toll_class_3', 'km_class_3',
                'toll_class_4', 'km_class_4',
                'toll_class_5', 'km_class_5',
                'timestamp', 'involves_997', 'is_same_road', 'proxy_used'
            ]
            
            # Only include columns that exist in the DataFrame
            final_column_order = [col for col in column_order if col in success_df.columns]
            success_df = success_df[final_column_order]
            
            success_df.to_csv(output_csv, index=False)
            logging.info(f"Saved {len(success_df)} successful records to {output_csv}")
        
        if error_records:
            error_df = pd.DataFrame(error_records)
            error_df.to_csv(error_csv, index=False)
            logging.info(f"Saved {len(error_df)} error records to {error_csv}")
        
        # Print summary statistics
        logging.info("\nConversion Summary:")
        logging.info(f"Total records processed: {len(data)}")
        logging.info(f"Successful records: {len(successful_records)}")
        logging.info(f"Error records: {len(error_records)}")
        
        if successful_records:
            success_df = pd.DataFrame(successful_records)
            logging.info("\nToll Statistics:")
            for vehicle_class in ['A', 'B', '3', '4', '5']:
                toll_col = f'toll_class_{vehicle_class}'
                if toll_col in success_df.columns:
                    logging.info(f"\nClass {vehicle_class}:")
                    logging.info(f"Average toll: {success_df[toll_col].mean():.2f}")
                    logging.info(f"Max toll: {success_df[toll_col].max():.2f}")
                    logging.info(f"Min toll: {success_df[toll_col].min():.2f}")
        
    except Exception as e:
        logging.error(f"Error during conversion: {e}")
        raise

def main():
    """Main function to convert toll rates JSON to CSV."""
    
    output_dir = f"toll_rates_{datetime.now().strftime('%Y%m%d')}"
    input_json = f"{output_dir}/toll_rates.json"
    output_csv = f"{output_dir}/toll_rates_data.csv"
    error_csv = f"{output_dir}/toll_rates_errors.csv"
    
    try:
        convert_json_to_csv(input_json, output_csv, error_csv)
        logging.info("Conversion completed successfully!")
    except Exception as e:
        logging.error(f"Conversion failed: {e}")

if __name__ == "__main__":
    main()