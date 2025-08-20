import json
import os
from tqdm import tqdm
import glob
import csv
from pyproj import Transformer
import pandas as pd

def mercator_to_wgs84(x, y):
    """Convert Web Mercator (EPSG:3857) coordinates to WGS84 (EPSG:4326)"""
    transformer = Transformer.from_crs("EPSG:3857", "EPSG:4326")
    lat, lon = transformer.transform(x, y)
    return lon, lat

def process_files(input_dir='toll_features/json', 
                 output_geojson='toll_features/toll_points.geojson',
                 output_csv='toll_features/toll_points.csv'):
    """Convert ESRI JSON files to GeoJSON and CSV"""
    print("Starting conversion process...")
    
    # Get all JSON files
    json_files = glob.glob(os.path.join(input_dir, '*.json'))
    print(f"Found {len(json_files)} files to process")
    
    # Initialize GeoJSON structure
    geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    # Initialize list for CSV data
    csv_data = []
    
    # Process each file
    for file_path in tqdm(json_files, desc="Processing files"):
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            if 'features' in data:
                for esri_feature in data['features']:
                    # Convert coordinates
                    x, y = esri_feature["geometry"]["x"], esri_feature["geometry"]["y"]
                    lon, lat = mercator_to_wgs84(x, y)
                    
                    # Create GeoJSON feature
                    feature = {
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [lon, lat]
                        },
                        "properties": esri_feature["attributes"]
                    }
                    geojson["features"].append(feature)
                    
                    # Create CSV record
                    csv_record = {
                        "longitude": lon,
                        "latitude": lat,
                        **esri_feature["attributes"]
                    }
                    csv_data.append(csv_record)
                
        except Exception as e:
            print(f"Error processing {file_path}: {str(e)}")
    
    # Save GeoJSON
    print("\nSaving GeoJSON file...")
    try:
        with open(output_geojson, 'w') as f:
            json.dump(geojson, f)
        print(f"GeoJSON saved to: {output_geojson}")
        
        # Convert to DataFrame and save CSV
        df = pd.DataFrame(csv_data)
        
        # Reorder columns to put coordinates first
        columns = ['longitude', 'latitude'] + [col for col in df.columns if col not in ['longitude', 'latitude']]
        df = df[columns]
        
        # Save CSV
        df.to_csv(output_csv, index=False)
        print(f"CSV saved to: {output_csv}")
        
        # Print summary
        print("\nConversion Summary:")
        print(f"Total points converted: {len(csv_data)}")
        print("\nCoordinate ranges:")
        print(f"Longitude: {df['longitude'].min():.6f} to {df['longitude'].max():.6f}")
        print(f"Latitude: {df['latitude'].min():.6f} to {df['latitude'].max():.6f}")
        print("\nColumns in CSV:")
        for col in df.columns:
            print(f"- {col}")
        
    except Exception as e:
        print(f"Error saving files: {str(e)}")

if __name__ == "__main__":
    try:
        # Create output directory if it doesn't exist
        os.makedirs('toll_features', exist_ok=True)
        
        # Convert files
        process_files()
        
    except Exception as e:
        print(f"Error: {str(e)}")