import os
import json
import csv
import pandas as pd

# Specify the folder paths containing the JSON files
folder_path_1 = 'output-data/output-json-journey'
folder_path_2 = 'output-data/output-intersections'

# Specify the output CSV file path
output_file = 'output-data/hungary-combined-data.csv'

# Define the attributes to extract
attributes = ['distanceMeter', 'paidHighwayLength', 'paidMotorwayLength', 'paidPrice']
tariff_attributes = ['infrastructure', 'external', 'netTotal', 'vat', 'total']

# Define the attributes to convert from meters to kilometers
convert_to_km = ['distanceMeter', 'paidHighwayLength', 'paidMotorwayLength']

def process_json_files(folder_path):
    data = []
    
    # Iterate over the JSON files in the folder
    for file_name in os.listdir(folder_path):
        if file_name.endswith('.json'):
            file_path = os.path.join(folder_path, file_name)
            
            # Read the JSON file
            with open(file_path, 'r') as json_file:
                json_data = json.load(json_file)
            
            # Extract the desired attributes from the first dictionary in the list
            if json_data:
                item = json_data[0]
                row = {'file_id': os.path.splitext(file_name)[0]}
                
                # Extract main attributes
                paid_segment_length = 0.0
                for attr in attributes:
                    value = item.get(attr, '')
                    if attr in convert_to_km:
                        # Convert meters to kilometers
                        value = float(value) / 1000 if value else 0.0
                        if attr in ['paidHighwayLength', 'paidMotorwayLength']:
                            paid_segment_length += value if value else 0.0
                    row[attr] = value
                
                # Add the paidSegment_length to the row
                row['paidSegment_length (km)'] = paid_segment_length
                
                # Extract tariff attributes
                tariff = item.get('tariff', {})
                for attr in tariff_attributes:
                    row[attr] = tariff.get(attr, '')
                
                data.append(row)
    
    return data

def process_csv_files(folder_path):
    data = []
    
    # Iterate over each CSV file in the folder
    for filename in os.listdir(folder_path):
        if filename.endswith('.csv'):
            # Read the CSV file into a pandas DataFrame
            file_path = os.path.join(folder_path, filename)
            df = pd.read_csv(file_path)
            
            # Calculate the total road segment length by multiplying with intersection count
            df['total_length'] = df['road_segment_length'] * df['intersection_count']
            
            # Convert lengths from meters to kilometers
            df['total_length'] = df['total_length'] / 1000
            df['road_segment_length'] = df['road_segment_length'] / 1000
            
            # Group the data by road type and calculate the sum of total_length and calculated_fee
            road_type_summary = df.groupby('road_type')[['total_length', 'calculated_fee']].sum()
            
            # Create a dictionary to store the summary data for the current file
            file_summary = {
                'file_id': os.path.splitext(filename)[0],
                'total_road_length_km': df['total_length'].sum(),
                'total_fee': df['calculated_fee'].sum()
            }
            
            # Add the road type summary to the file_summary dictionary
            for road_type, summary in road_type_summary.iterrows():
                file_summary[road_type + '_km'] = summary['total_length']
                file_summary[road_type + '_fee'] = summary['calculated_fee']
            
            data.append(file_summary)
    
    return data

# Process JSON files from folder 1
json_data = process_json_files(folder_path_1)

# Process CSV files from folder 2
csv_data = process_csv_files(folder_path_2)

# Combine the data from JSON and CSV files
combined_data = []

# Iterate over the JSON data and merge with the corresponding CSV data
for json_row in json_data:
    file_id = json_row['file_id']
    csv_row = next((row for row in csv_data if row['file_id'] == file_id), None)
    
    if csv_row:
        # Merge the JSON and CSV data into a single row
        combined_row = {**json_row, **csv_row}
        
        # Calculate the difference and percentage difference
        combined_row['length_diff'] = combined_row.get('paidSegment_length (km)', 0) - combined_row.get('total_road_length_km', 0)
        # combined_row['length_diff_percent'] = (combined_row['length_diff'] / combined_row.get('total_road_length_km', 1)) * 100
        
        combined_data.append(combined_row)

# Create a DataFrame from the combined data
combined_df = pd.DataFrame(combined_data)

# Save the combined DataFrame to the output CSV file
combined_df.to_csv(output_file, index=False)