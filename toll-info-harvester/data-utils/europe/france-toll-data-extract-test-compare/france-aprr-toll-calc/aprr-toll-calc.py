import requests
import json
import csv
import polyline
import pandas as pd
from shapely.geometry import LineString
from shapely import wkt, wkb
import simplekml

def read_csv(file_path):
    """
    Read the CSV file and return a list of dictionaries containing start and end coordinates, and location IDs.
    """
    data = []
    with open(file_path, mode='r') as file:
        csv_reader = csv.DictReader(file)
        for row in csv_reader:
            data.append({
                'start_lat': row.get('start_lat', ''),
                'start_lon': row.get('start_lon', ''),
                'end_lat': row.get('end_lat', ''),
                'end_lon': row.get('end_lon', ''),
                'start_loc_id': row.get('start_loc_id', ''),
                'end_loc_id': row.get('end_loc_id', '')
            })
    return data

def create_payload(start_lat, start_lon, end_lat, end_lon):
    """
    Create the JSON payload for the request.
    """
    step_list = f"1:e:{start_lon}:{start_lat};1:e:{end_lon}:{end_lat}"
    payload = json.dumps({
        "params": {
            "stepList": step_list,
            "itit": 0,
            "db": "172211",
            "distUnit": "m",
            "multipleIti": True,
            "countServices": False,
            "filterMethod": "or",
            "veht": "108"
        },
        "services": []
    })
    return payload

def send_request(payload):
    """
    Send the POST request to the API and return the response.
    """
    url = "https://voyage.aprr.fr/api/aprr/map/get/itinerary"
    headers = {}

    response = requests.request("POST", url, headers=headers, data=payload)

    if response.status_code == 200:
        try:
            return response.json()
        except json.JSONDecodeError:
            print(f"Failed to decode JSON response: {response.text}")
            return None
    else:
        print(f"Request failed with status code {response.status_code}: {response.text}")
        return None

def decode_polyline(polyline_str):
    """
    Decode a polyline string into a Shapely LineString and reverse the coordinates to (latitude, longitude).
    """
    try:
        coords = polyline.decode(polyline_str)
        coords = [(lat, lon) for lon, lat in coords]  # Reverse the order to (latitude, longitude)
        return LineString(coords)
    except (ValueError, TypeError) as e:
        print(f"Error decoding polyline: {polyline_str} -> {e}")
        return None

def find_intersections(route_linestring, wkt_lines):
    """
    Find intersections between the route LineString and WKT LineStrings.
    """
    intersections = []
    seen_wkts = set()
    for _, row in wkt_lines.iterrows():
        try:
            wkt_linestring = wkt.loads(row['WKT'])
        except ValueError:
            print(f"Invalid WKT LineString: {row['WKT']}")
            continue

        if route_linestring.intersects(wkt_linestring):
            if row['WKT'] not in seen_wkts:
                intersections.append({
                    'geo_fence_id_pk': row['geo_fence_id_pk'],
                    'intersected_wkt': row['WKT']
                })
                seen_wkts.add(row['WKT'])
                # print(f"Intersection found with geo_fence_id_pk: {row['geo_fence_id_pk']}")
    return intersections

def process_intersections(response_data, wkt_lines):
    """
    Process intersections and extract toll costs.
    """
    all_toll_costs = []
    geo_fence_id_pks = set()
    
    for data in response_data:
        polyline_str = data.get('itineraryTrace')
        if not polyline_str:
            print(f"No itineraryTrace found for data: {data}")
            continue

        route_linestring = decode_polyline(polyline_str)
        if route_linestring is None:
            continue
        
        print(f"Decoded route LineString: {route_linestring}")

        intersections = find_intersections(route_linestring, wkt_lines)
        for intersection in intersections:
            geo_fence_id_pks.add(intersection['geo_fence_id_pk'])
        
        try:
            toll_cost = data['summary']['tollCost']
            all_toll_costs.append(toll_cost)
            print(f"Toll cost found: {toll_cost}")
        except KeyError:
            print(f"Toll cost not found for: {data}")
            continue

    return {
        'geo_fence_id_pks': list(geo_fence_id_pks),
        'all_toll_costs': all_toll_costs
    }

def create_kml_file(unique_id, route_linestring, intersections, toll_costs):
    """
    Create a KML file for the route polyline and intersections, with toll costs as values.
    """
    kml = simplekml.Kml()
    route_coords = list(route_linestring.coords)
    kml.newlinestring(name=f"Route {unique_id}", coords=route_coords)

    for idx, intersection in enumerate(intersections):
        wkt_linestring = wkt.loads(intersection)
        intersection_coords = list(wkt_linestring.coords)
        kml.newlinestring(name=f"Intersection {idx}", coords=intersection_coords)

    for idx, toll_cost in enumerate(toll_costs):
        toll_cost_str = f"Toll cost {idx}: {toll_cost}"
        kml.newpoint(name=toll_cost_str, coords=[route_coords[idx]])

    kml_file_path = f"{unique_id}.kml"
    kml.save(kml_file_path)
    print(f"KML file saved: {kml_file_path}")

def read_wkb_csv(file_path):
    """
    Read the CSV file containing WKB LineStrings and convert them to WKT.
    """
    data = pd.read_csv(file_path)
    data['WKT'] = data['wkb_linestring'].apply(lambda wkb_hex: wkb.loads(bytes.fromhex(wkb_hex)).wkt)
    return data[['geo_fence_id_pk', 'WKT']]

def process_requests(file_path, wkt_file_path, toll_cost_output_file, json_output_file):
    """
    Read the CSV file, create payloads, send requests, save responses to a single JSON file,
    and process the responses for intersections and toll costs.
    """
    data = read_csv(file_path)
    wkt_df = read_wkb_csv(wkt_file_path)
    print(f"WKT LineStrings loaded: {len(wkt_df)}")
    all_responses = {}
    
    for entry in data:
        unique_id = f"{entry['start_loc_id']}_{entry['end_loc_id']}"
        payload = create_payload(entry['start_lat'], entry['start_lon'], entry['end_lat'], entry['end_lon'])
        response = send_request(payload)
        if response is not None:
            all_responses[unique_id] = response
        else:
            print(f"Request for ID {unique_id} failed.")
    
    # Save all responses to a JSON file
    # response_output_file = 'aprr_responses.json'
    # with open(response_output_file, 'w') as outfile:
    #     json.dump(all_responses, outfile, indent=4)
    # print(f"All responses saved to {response_output_file}")

    # Now process the saved responses for intersections and toll costs
    results = []
    json_results = []
    for unique_id, response_data in all_responses.items():
        for idx, data in enumerate(response_data):
            current_id = f"{unique_id}_{idx}"
            all_intersections = set()
            geo_fence_id_pks = set()
            all_toll_costs = {}
            
            polyline_str = data.get('itineraryTrace')
            if not polyline_str:
                print(f"No itineraryTrace found for data: {data}")
                continue

            route_linestring = decode_polyline(polyline_str)
            if route_linestring is None:
                continue

            intersections = find_intersections(route_linestring, wkt_df)
            for intersection in intersections:
                all_intersections.add(intersection['intersected_wkt'])
                geo_fence_id_pks.add(intersection['geo_fence_id_pk'])
            
            try:
                toll_cost = data['summary']['tollCost']
                # Divide all toll cost attributes by 100
                for key in toll_cost.keys():
                    toll_cost[key] = toll_cost[key] / 100
                all_toll_costs.update(toll_cost)
                print(f"Toll cost found: {toll_cost}")
            except KeyError:
                print(f"Toll cost not found for: {data}")
                continue
            
            result = {
                'id': current_id,
                'geo_fence_id_pks': ', '.join(map(str, geo_fence_id_pks))
            }
            result.update(all_toll_costs)
            results.append(result)

            json_result = {
                'id': current_id,
                'encoded_polyline': polyline_str,
                'geo_fence_id_pks': list(geo_fence_id_pks),
                'toll_cost': {key: toll_cost.get(key) for key in toll_cost.keys()}
            }
            json_results.append(json_result)
            
            # Create KML file for the route and intersections
            # create_kml_file(current_id, route_linestring, all_intersections, [toll_cost])
    
    results_df = pd.DataFrame(results)
    results_df.to_csv(toll_cost_output_file, index=False)
    print(f"Results saved to {toll_cost_output_file}")

    with open(json_output_file, 'w') as jsonfile:
        json.dump(json_results, jsonfile, indent=4)
    print(f"JSON results saved to {json_output_file}")

# INPUT PATHS
csv_file_path = 'coordinates.csv'
wkt_file_path = '/Users/surajkumar/Library/CloudStorage/GoogleDrive-surajk@mapup.ai/Shared drives/data-europe/france/02-toll-data/01-summary/geo-fence-france-2024-05-23.csv'

# OUTPUT PATHS

toll_cost_output_file = 'toll_costs.csv'
json_output_file = 'toll_costs.json'
process_requests(csv_file_path, wkt_file_path, toll_cost_output_file, json_output_file)
