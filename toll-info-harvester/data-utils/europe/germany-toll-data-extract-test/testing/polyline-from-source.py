import requests
import json
import time
import pandas as pd
from typing import List, Tuple, Dict
import polyline  # for encoding coordinates

def parse_coordinates(coord_str: str) -> Tuple[float, float]:
    """Parse coordinates string into latitude and longitude."""
    # Remove any whitespace and split by comma
    lat, lon = coord_str.replace(' ', '').split(',')
    return float(lat), float(lon)

def encode_coordinates(coordinates: List[List[float]]) -> str:
    """Convert coordinates array to encoded polyline format."""
    # Rearrange coordinates from [lon, lat] to [lat, lon] for polyline encoding
    points = [[coord[1], coord[0]] for coord in coordinates]
    return polyline.encode(points)

def make_route_request(start_coords: Tuple[float, float], end_coords: Tuple[float, float], 
                      vehicle_type: str, bearer_token: str) -> Dict:
    """Make a request to MapTrip API for route information."""
    url = "https://api.maptrip.de/v1/route"
    
    headers = {
        'accept': 'application/json',
        'accept-language': 'en-US,en;q=0.9',
        'authorization': f'Bearer {bearer_token}',
        'origin': 'https://staging.infoware.de',
        'priority': 'u=1, i',
        'referer': 'https://staging.infoware.de/',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
    }
    
    # Convert coordinates to API format
    from_param = f"{start_coords[0]},{start_coords[1]}"
    to_param = f"{end_coords[0]},{end_coords[1]}"
    
    params = {
        'provider': 'HERE',
        'from': from_param,
        'to': to_param,
        'vehicle': 'truck'  # You might want to map vehicle_type to API's accepted values
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()[0]  # Get first route from response
    except requests.exceptions.RequestException as e:
        print(f"Error making request: {e}")
        return None

def process_routes(input_file: str, output_file: str, bearer_token: str):
    """Process routes and save results to JSON file."""
    
    try:
        # Read input CSV
        df = pd.read_csv(input_file)
        
        # Initialize results dictionary
        results = {}
        
        # Process each row
        for index, row in df.iterrows():
            case_id = str(row['case_id'])
            try:
                # Parse coordinates
                start_coords = parse_coordinates(row['start_coords'])
                end_coords = parse_coordinates(row['end_coords'])
                
                print(f"Processing route {index + 1}/{len(df)}")
                print(f"Case ID: {case_id}")
                print(f"From: {start_coords}")
                print(f"To: {end_coords}")
                print(f"Vehicle: {row['vehicle_type']}")
                
                # Make API request
                route_data = make_route_request(start_coords, end_coords, 
                                             row['vehicle_type'], bearer_token)
                
                if route_data:
                    # Extract coordinates from the geometry
                    coordinates = route_data['geometry']['features'][0]['geometry']['coordinates']
                    
                    # Create result entry
                    results[case_id] = {
                        'toll': route_data['summary']['toll'],
                        'encoded_polyline': encode_coordinates(coordinates),
                        'metadata': {
                            'country': row['country'],
                            'vehicle_type': row['vehicle_type'],
                            'distance_meters': route_data['summary']['length'],
                            'duration_seconds': route_data['summary']['drivingTime'],
                            'estimated_arrival': route_data['summary']['estimatedTimeOfArrival'],
                            'bounding_box': route_data['summary']['boundingBox'],
                            'start_coords': row['start_coords'],
                            'end_coords': row['end_coords']
                        }
                    }
                    print(f"Successfully processed route {case_id}\n")
                
                # Add delay to avoid hitting rate limits
                time.sleep(1)
                
            except Exception as e:
                print(f"Error processing case {case_id}: {e}\n")
                continue
        
        # Save results to JSON file
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
            
        print(f"\nProcessing complete. Results saved to {output_file}")
        print(f"Processed {len(results)} routes successfully")
        
    except Exception as e:
        print(f"Error processing routes: {e}")

def main():
    # Configuration
    INPUT_FILE = "input/input_test_cases.csv"
    OUTPUT_FILE = "output/route_results.json"
    BEARER_TOKEN = "eyJhbGciOiJIUzUxMiJ9.eyJzdWIiOiJ4ZWhpcG83NTg0QHR1cGFuZGEuY29tIiwiYXV0aCI6IlJPTEVfVVNFUiIsImlkIjoxMjkyNDYzLCJjb21wYW55SWQiOjEyOTQwMDksImV4cCI6MTczNDAwMzQ2MH0.mr4_nnKuBt352HugN1XW-eym9WIh-t4ikpjMAvkLA1atpPAIPXTJhpoaPos7cs-FjcgVVMe2_BQSUz3Q0LyB5A"
    
    process_routes(INPUT_FILE, OUTPUT_FILE, BEARER_TOKEN)

if __name__ == "__main__":
    main()