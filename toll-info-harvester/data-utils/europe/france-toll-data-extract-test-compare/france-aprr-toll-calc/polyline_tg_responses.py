import requests
import json
import csv

def load_data_from_file(file_path):
    with open(file_path, 'r') as file:
        data = json.load(file)
        return data

def make_tollguru_request(encoded_polyline, vehicle_type, api_key):
    url = "https://apis.tollguru.com/toll/v2/complete-polyline-from-mapping-service"
    
    payload = json.dumps({
      "polyline": encoded_polyline,
      "vehicleType": vehicle_type
    })
    headers = {
      'x-api-key': api_key,
      'Content-Type': 'application/json'
    }

    response = requests.request("POST", url, headers=headers, data=payload)
    return response.json()

def main():
    polyline_file = "toll_costs.json"  # Path to the JSON file
    vehicle_types = ["2AxlesAuto", "2AxlesMotorcycle", "2AxlesTruck", "3AxlesTruck", "2AxlesRv"]
    api_key = "api_key_here"  # Replace this with your actual API key

    try:
        data = load_data_from_file(polyline_file)
        all_responses = {}
        csv_data = {}

        for entry in data:
            id_ = entry.get('id', '')
            csv_data[id_] = {'id': id_}
        
        for vehicle_type in vehicle_types:
            for entry in data:
                encoded_polyline = entry.get('encoded_polyline', '')
                id_ = entry.get('id', '')
                response_json = make_tollguru_request(encoded_polyline, vehicle_type, api_key)
                tag_and_cash_value = response_json['route']['costs'].get('tagAndCash', None)
                
                if id_ not in all_responses:
                    all_responses[id_] = {}
                all_responses[id_][vehicle_type] = response_json
                
                csv_data[id_][vehicle_type] = tag_and_cash_value
        
        # Write to CSV
        output_csv_file = "tollguru_responses.csv"
        with open(output_csv_file, 'w', newline='') as csvfile:
            fieldnames = ['id'] + vehicle_types
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            for row in csv_data.values():
                writer.writerow(row)
        
        # Write to JSON
        output_json_file = "tollguru_responses.json"
        with open(output_json_file, 'w') as jsonfile:
            json.dump(all_responses, jsonfile, indent=4)
        
        print(f"Responses saved to {output_csv_file} and {output_json_file}")
        
    except ValueError as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
