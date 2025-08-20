import requests
import json
import polyline
import csv
import ast

def generate_encoded_polyline(input_file_path, output_file_path):
    # Read the JSON file
    with open(input_file_path, 'r') as file:
        json_data = json.load(file)

    # Extract the first geometry from the JSON data
    first_geometry = json_data[0]['geometry']

    # Convert the geometry to a polyline
    polyline_coordinates = first_geometry['coordinates']

    # Reverse the order of coordinates (longitude, latitude) to (latitude, longitude)
    reversed_coordinates = [(coord[1], coord[0]) for coord in polyline_coordinates]

    # Encode the polyline
    encoded_polyline = polyline.encode(reversed_coordinates)

    # Create a dictionary to store the encoded polyline
    polyline_data = {
        'encoded_polyline': encoded_polyline
    }

    # Save the encoded polyline to a JSON file
    with open(output_file_path, 'w') as file:
        json.dump(polyline_data, file, indent=4)

    print(f"Encoded polyline saved to {output_file_path}")

def calculate_route(start_coord, end_coord, euro_category, weight, vehicle_category):
    url = "https://utdijkalkulacio.hu/route-planner"
    payload = json.dumps({
        "vehicleType": "HT",
        "vehicleCategory": vehicle_category,
        "euroCategory": euro_category,
        "weight": weight,
        "axleWeight": 0,
        "height": 0,
        "width": 0,
        "length": 0,
        "useFallback": True,
        "guidance": True,
        "ferry": False,
        "motorway": True,
        "waypoints": [
            start_coord,
            end_coord
        ]
    })
    headers = {
        'accept': 'application/json',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/json',
        'cookie': '_ga=GA1.1.560918932.1706332295; language=en; tc_cookies_accepted=true; tc_vehicleType=HT; tc_vehicleCategory=J5; tc_axleWeight=0; tc_weight=40; tc_height=0; tc_width=0; tc_length=0; tc_truckEuroCategoryType=EURO6; tc_useFerry=false; tc_useMotorway=true; _ga_2WX4P02LHG=GS1.1.1713492750.14.1.1713492874.0.0.0',
        'origin': 'https://utdijkalkulacio.hu',
        'referer': 'https://utdijkalkulacio.hu/',
        'sec-ch-ua': '"Google Chrome";v="123", "Not:A-Brand";v="8", "Chromium";v="123"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36'
    }
    response = requests.request("POST", url, headers=headers, data=payload)
    return json.loads(response.text)

# Read data from CSV file
data = []
with open('input-test-cases.csv', 'r', encoding="utf-8-sig") as file:
    csv_reader = csv.DictReader(file)
    for row in csv_reader:
        entry = {}
        entry['id'] = row['id']  # Use get() with a default value of an empty string
        start_coord = ast.literal_eval(row['start_coord'])
        end_coord = ast.literal_eval(row['end_coord'])
        entry['start_coord'] = [start_coord[1], start_coord[0]]  # Swap latitude and longitude
        entry['end_coord'] = [end_coord[1], end_coord[0]]  # Swap latitude and longitude
        entry['Euro_cat'] = row['Euro_cat']
        entry['veh_cat'] = row['veh_cat']
        entry['weight'] = float(row['weight'])
        data.append(entry)

# Calculate route for each row of data
for row in data:
    case_id = row['id']
    start_coord = row['start_coord']
    end_coord = row['end_coord']
    euro_category = row['Euro_cat']
    weight = row['weight']
    vehicle_category = row['veh_cat']
    result = calculate_route(start_coord, end_coord, euro_category, weight, vehicle_category)

    # Save result to JSON file with case ID in the file name
    output_file_path = f'output-data/output-json-journey/output-{case_id}-{vehicle_category}-{euro_category}.json'
    with open(output_file_path, 'w') as file:
        json.dump(result, file, indent=4)

    # Generate encoded polyline for the result
    input_file_path = output_file_path
    output_file_path = f'output-data/polyline-json-journey/polyline-from-hungary-calc-{case_id}-{vehicle_category}-{euro_category}.json'
    generate_encoded_polyline(input_file_path, output_file_path)