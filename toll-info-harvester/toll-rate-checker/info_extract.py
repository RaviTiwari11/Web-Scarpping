import yaml
import csv

# Input and output paths
input_file = '/Users/ravishankartiwari/Documents/toll-info-harvester/toll-rate-checker/parent_handler/region_configs/config_latin_america.yml'
output_file = '/Users/ravishankartiwari/Documents/toll-info-harvester/output.csv'

# Read the YAML file
with open(input_file, 'r', encoding='utf-8') as file:
    data = yaml.safe_load(file)

# Open CSV file for writing
with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
    fieldnames = ['country', 'road_name', 'url']
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()

    # Iterate through each entry
    for item in data:
        country = item.get('country', '')
        road_name = item.get('road_name', '')
        url = item.get('url_params', {}).get('url', '')
        
        writer.writerow({
            'country': country,
            'road_name': road_name,
            'url': url
        })

print("CSV file created successfully.")
