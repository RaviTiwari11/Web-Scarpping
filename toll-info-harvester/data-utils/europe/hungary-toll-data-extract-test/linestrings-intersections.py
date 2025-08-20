import json
import csv
import os
from shapely import wkb
from shapely.geometry import LineString, Point, MultiPoint
import polyline
from simplekml import Kml

# Configuration
INPUT_POLYLINE_FOLDER = "output-data/polyline-json-journey"
POLYLINE_KML_FOLDER = "output-data/kml-output-journey-polyline"
LINESTRINGS_PATH = "13-zoom-linestrings-geofence-wkb-2024-04-27.csv"
OUTPUT_FOLDER = "output-data/output-intersections"
SEGMENT_FEE_FILE = "segment_fee.csv"

def create_kml_file(polyline_coordinates, output_file):
    """
    Create a KML file from the given polyline coordinates.

    Args:
        polyline_coordinates (list): List of polyline coordinates.
        output_file (str): Path to the output KML file.
    """
    kml = Kml()
    linestring = LineString(polyline_coordinates)
    placemark = kml.newlinestring(name="Polyline", description="Encoded Polyline")
    placemark.coords = polyline_coordinates
    placemark.style.linestyle.color = 'ff0000ff'  # Blue color
    placemark.style.linestyle.width = 5
    kml.save(output_file)

def load_segment_fee_data(segment_fee_file):
    """
    Load the segment fee data from the CSV file.

    Args:
        segment_fee_file (str): Path to the segment fee CSV file.

    Returns:
        dict: A dictionary mapping (edid, veh, emission) to the segment fee value.
    """
    segment_fee_data = {}
    with open(segment_fee_file, 'r') as file:
        lines = file.readlines()
        column_names = lines[0].strip().split(',')
        for line in lines[1:]:
            values = line.strip().split(',')
            data = dict(zip(column_names, values))
            edid = data.get('edid')
            veh = data.get('veh')
            emission = data.get('emission')
            segment_fee = float(data.get('Segment fee'))
            segment_fee_data[(edid, veh, emission)] = segment_fee
    return segment_fee_data

def calculate_segment_fee(segment_fee, intersection_count, road_segment_length):
    """
    Calculate the segment fee based on the intersection count and road segment length.

    Args:
        segment_fee (float): The base segment fee.
        intersection_count (int): The number of intersections.
        road_segment_length (float): The length of the road segment in meters.

    Returns:
        float: The calculated segment fee.
    """
    road_segment_length_km = road_segment_length / 1000  # Convert meters to kilometers
    calculated_fee = segment_fee * intersection_count * road_segment_length_km
    return calculated_fee

def process_polyline_file(input_polyline_path, polyline_kml, output_file_path, segment_fee_data, veh, emission):
    """
    Process a polyline file and find intersections with linestrings from the CSV file.

    Args:
        input_polyline_path (str): Path to the input polyline JSON file.
        polyline_kml (str): Path to the output polyline KML file.
        output_file_path (str): Path to the output CSV file for intersections.
        segment_fee_data (dict): A dictionary mapping (edid, veh, emission) to the segment fee value.
        veh (str): The vehicle category.
        emission (str): The emission category.
    """
    # Load the encoded polyline from the JSON file
    with open(input_polyline_path, 'r') as json_file:
        data = json.load(json_file)
        encoded_polyline = data['encoded_polyline']

    # Decode the polyline into coordinates using the polyline library
    polyline_coordinates = polyline.decode(encoded_polyline)

    # Reverse the order of the coordinates
    polyline_coordinates = [(lng, lat) for lat, lng in polyline_coordinates]

    # Create a KML file of the polyline
    os.makedirs(POLYLINE_KML_FOLDER, exist_ok=True)
    create_kml_file(polyline_coordinates, polyline_kml)
    print(f"KML file created: {polyline_kml}")

    # Create a LineString object from the reversed polyline coordinates
    polyline_obj = LineString(polyline_coordinates)

    # Open the CSV file containing WKB linestrings
    with open(LINESTRINGS_PATH, 'r', encoding='latin-1') as csv_file:
        reader = csv.DictReader(csv_file)
        fieldnames = reader.fieldnames + ['intersection_count', 'segment_fee', 'calculated_fee']  # Add 'calculated_fee' field

        # Create a new CSV file to store the intersected linestrings
        os.makedirs(OUTPUT_FOLDER, exist_ok=True)
        with open(output_file_path, 'w', newline='') as output_file:
            writer = csv.DictWriter(output_file, fieldnames=fieldnames)
            writer.writeheader()

            # Iterate over each row in the CSV file
            for row in reader:
                # Get the WKB linestring from the 'wkb_geometry' column
                wkb_linestring = row['wkb_linestring']

                # Create a LineString object from the WKB linestring
                linestring = wkb.loads(bytes.fromhex(wkb_linestring))

                # Check if the polyline intersects with the linestring
                intersection = polyline_obj.intersection(linestring)
                if not intersection.is_empty:
                    # Count the number of intersections based on the type of intersection
                    if isinstance(intersection, LineString):
                        intersection_count = 1
                    elif isinstance(intersection, Point):
                        intersection_count = 1
                    elif isinstance(intersection, MultiPoint):
                        intersection_count = len(intersection.geoms)
                    else:
                        intersection_count = len(intersection)

                    # Get the segment fee based on edid, veh, and emission
                    edid = row['edid']
                    segment_fee = segment_fee_data.get((edid, veh, emission), 0.0)

                    # Calculate the segment fee based on intersection count and road segment length
                    road_segment_length = float(row['road_segment_length'])
                    calculated_fee = calculate_segment_fee(segment_fee, intersection_count, road_segment_length)

                    # Write the intersected linestring, all properties, intersection count, segment fee, and calculated fee to the output CSV file
                    row['wkb_linestring'] = linestring.wkb.hex()
                    row['intersection_count'] = intersection_count
                    row['segment_fee'] = segment_fee
                    row['calculated_fee'] = calculated_fee
                    writer.writerow(row)

def main():
    """
    Main function to process polyline files and find intersections with linestrings.
    """
    # Load the segment fee data from the CSV file
    segment_fee_data = load_segment_fee_data(SEGMENT_FEE_FILE)

    # Iterate over each file in the input polyline folder
    for filename in os.listdir(INPUT_POLYLINE_FOLDER):
        if filename.startswith("polyline-from-hungary-calc-") and filename.endswith(".json"):
            # Extract the case_id, vehicle_category, and euro_category from the filename
            _, case_id, vehicle_category, euro_category = filename.split(".")[0].split("-")[-4:]

            input_polyline_path = os.path.join(INPUT_POLYLINE_FOLDER, filename)
            polyline_kml = os.path.join(POLYLINE_KML_FOLDER, f"polyline_{case_id}.kml")
            output_file_path = os.path.join(OUTPUT_FOLDER, f"output-{case_id}-{vehicle_category}-{euro_category}.csv")

            process_polyline_file(input_polyline_path, polyline_kml, output_file_path, segment_fee_data, vehicle_category, euro_category)

if __name__ == "__main__":
    main()