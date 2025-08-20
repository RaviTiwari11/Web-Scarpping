import json
from polyline import encode as polyline_encode
import simplekml
import os
import csv

input_folder_path = 'output-data/output-json-journey'
csv_output_folder_path = 'output-data/csv-output-paid-segment'
kml_output_folder_path = 'output-data/kml-output-paid-segment'

# Create the CSV and KML output folders if they don't exist
os.makedirs(csv_output_folder_path, exist_ok=True)
os.makedirs(kml_output_folder_path, exist_ok=True)

def extract_paid_segments_coordinates(json_data):
    paid_segments_coordinates = []
    paid_segments = json_data[0]["paidSegments"]
    for segment in paid_segments:
        coordinates = segment["geometry"]["coordinates"]
        edid = segment.get("edid", "")  # Extract the edid if available, otherwise use an empty string
        paid_segments_coordinates.append((coordinates, edid))
    return paid_segments_coordinates

def encode_coordinates_to_polyline(coordinates):
    polyline = polyline_encode(coordinates)
    return polyline

# Iterate over the files in the input folder
for filename in os.listdir(input_folder_path):
    if filename.startswith('output-') and filename.endswith('.json'):
        input_file_path = os.path.join(input_folder_path, filename)
        
        # Read the JSON file
        with open(input_file_path, "r") as file:
            json_data = json.load(file)
        
        # Extract the paidSegments coordinates and edid
        paid_segments_data = extract_paid_segments_coordinates(json_data)
        
        # Create a new KML object for each input file
        kml = simplekml.Kml()
        
        # Create polylines and add them to the KML object
        for i, (coordinates, edid) in enumerate(paid_segments_data):
            polyline = encode_coordinates_to_polyline(coordinates)
            name = f"Polyline {i+1}"
            description = f"{edid}"
            kml.newlinestring(name=name, description=description, coords=coordinates)
        
        # Get the ID from the filename
        file_id = filename.split('.')[0].split('-')[1:4]
        file_id = '-'.join(file_id)
        
        # Save the KML file with the corresponding ID in the KML output folder
        kml_file_path = os.path.join(kml_output_folder_path, f"paid_segments_{file_id}.kml")
        kml.save(kml_file_path)
        
        # Save the CSV file with the corresponding ID in the CSV output folder
        csv_file_path = os.path.join(csv_output_folder_path, f"output-{file_id}.csv")
        with open(csv_file_path, "w", newline='') as csv_file:
            csv_writer = csv.writer(csv_file)
            csv_writer.writerow(["Segment", "edid", "Coordinates"])
            for i, (coordinates, edid) in enumerate(paid_segments_data):
                csv_writer.writerow([f"Polyline {i+1}", edid, coordinates])