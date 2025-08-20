'''
Script retrieves the toll plaza list wiht names and locations from the autostrade.it website
'''

import requests
import json
import csv

url = "https://viabilita.autostrade.it/json/caselli.json"

response = requests.get(url)

if response.status_code == 200:
    data = response.json()
    
    # Save as JSON
    with open('toll_plazas/caselli.json', 'w') as json_file:
        json.dump(data, json_file, indent=4)
    print("Data saved to caselli.json")

    # Save as CSV
    results = data.get("results", [])
    if results:
        # Flatten the nested 'address' dictionary for CSV format
        for result in results:
            address = result.pop('address', {})
            result.update(address)
        
        keys = results[0].keys() if results else []
        with open('toll_plazas/caselli.csv', 'w', newline='') as csv_file:
            dict_writer = csv.DictWriter(csv_file, fieldnames=keys)
            dict_writer.writeheader()
            dict_writer.writerows(results)
        print("Data saved to caselli.csv")
    else:
        print("No results found in the data, cannot save as CSV.")
else:
    print(f"Failed to retrieve data. HTTP Status code: {response.status_code}")
