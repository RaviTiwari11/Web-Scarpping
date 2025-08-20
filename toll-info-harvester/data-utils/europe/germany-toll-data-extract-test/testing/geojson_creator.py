import json
import polyline
from typing import Dict, List
import pandas as pd
from shapely.geometry import LineString, mapping
from geojson import Feature, FeatureCollection, dump

def decode_google_polyline(encoded_polyline: str) -> List[List[float]]:
    """
    Decode a Google encoded polyline into a list of coordinates
    """
    decoded_points = polyline.decode(encoded_polyline)
    # Convert from [lat, lng] to [lng, lat] for GeoJSON
    return [[lng, lat] for lat, lng in decoded_points]

def create_route_feature(coordinates: List[List[float]], properties: Dict) -> Feature:
    """
    Create a GeoJSON Feature from coordinates and properties
    """
    line_string = LineString(coordinates)
    return Feature(
        geometry=mapping(line_string),
        properties=properties
    )

def process_routes_to_geojson(routes_json_path: str, output_path: str):
    """
    Convert all routes from JSON file to a single GeoJSON file
    """
    try:
        # Read routes JSON
        print("Reading routes data...")
        with open(routes_json_path, 'r') as f:
            routes_data = json.load(f)
        
        features = []
        route_count = len(routes_data)
        print(f"Processing {route_count} routes...")
        
        for case_id, route_data in routes_data.items():
            try:
                # Get the encoded polyline
                encoded_polyline = route_data['encoded_polyline']
                
                # Decode the polyline to coordinates
                coordinates = decode_google_polyline(encoded_polyline)
                
                # Get metadata if available
                metadata = route_data.get('metadata', {})
                toll = route_data.get('toll', 0)
                
                # Create properties for this route
                properties = {
                    'case_id': case_id,
                    'toll': toll,
                    'distance_meters': metadata.get('distance_meters', 0),
                    'duration_seconds': metadata.get('duration_seconds', 0),
                    'estimated_arrival': metadata.get('estimated_arrival', ''),
                    'source': 'MapTrip API'
                }
                
                # Create feature
                feature = create_route_feature(coordinates, properties)
                features.append(feature)
                
                print(f"Processed route {case_id}")
                
            except Exception as e:
                print(f"Error processing route {case_id}: {str(e)}")
                continue
        
        # Create FeatureCollection
        feature_collection = FeatureCollection(features)
        
        # Write to GeoJSON file
        with open(output_path, 'w') as f:
            dump(feature_collection, f)
        
        print(f"\nSuccessfully created GeoJSON with {len(features)} routes")
        print(f"Output saved to: {output_path}")
        
    except Exception as e:
        print(f"Error processing routes: {str(e)}")

def main():
    # Configuration
    ROUTES_JSON_PATH = "output/route_results.json"
    OUTPUT_GEOJSON_PATH = "routes.geojson"
    
    process_routes_to_geojson(ROUTES_JSON_PATH, OUTPUT_GEOJSON_PATH)

if __name__ == "__main__":
    main()