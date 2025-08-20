import json
import csv

def read_json_file(file_path):
    with open(file_path, "r") as json_file:
        data = json.load(json_file)
    return data

def find_max_categories(data):
    max_vignette_categories = 0
    max_toll_categories = 0
    for key in data:
        mentions = data[key].get("mentions", [])
        for mention in mentions:
            vignettes = mention.get("vignettes", [])
            tolls = mention.get("tolls", [])
            max_vignette_categories = max(max_vignette_categories, len(vignettes))
            max_toll_categories = max(max_toll_categories, len(tolls))
    return max_vignette_categories, max_toll_categories

def create_header(max_vignette_categories, max_toll_categories):
    header = ["key", "cost", "length", "location", "message", "odometer_distance", "odometer_time", "type", "unit", "url", "url_name"]
    for i in range(1, max_vignette_categories + 1):
        header.append(f"vignette_category_{i}")
    for i in range(1, max_toll_categories + 1):
        header.append(f"toll_category_{i}")
    return header

def extract_mentions_data(data, max_vignette_categories, max_toll_categories):
    mentions_data = []
    for key in data:
        mentions = data[key].get("mentions", [])
        for mention in mentions:
            vignettes = mention.get("vignettes", [])
            tolls = mention.get("tolls", [])
            row_data = [
                key,
                mention.get("cost", ""),
                mention.get("length", ""),
                mention.get("location", ""),
                mention.get("message", ""),
                mention.get("odometer_distance", ""),
                mention.get("odometer_time", ""),
                mention.get("type", ""),
                mention.get("unit", ""),
                mention.get("url", ""),
                mention.get("url_name", "")
            ]
            for i in range(1, max_vignette_categories + 1):
                vignette = next((v for v in vignettes if v["category"] == i), None)
                row_data.append(vignette["value"] if vignette else "")
            for i in range(1, max_toll_categories + 1):
                toll = next((t for t in tolls if t["category"] == i), None)
                row_data.append(toll["value"] if toll else "")
            mentions_data.append(row_data)
    return mentions_data

def save_to_csv(file_path, header, data):
    with open(file_path, "w", newline="", encoding='utf-8-sig') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(header)
        writer.writerows(data)

def extract_geometry_data(data):
    geometry_data = {}
    for key in data:
        geometry_data[key] = data[key].get("geometry", "")
    return geometry_data

def save_to_json(file_path, data):
    with open(file_path, "w") as json_file:
        json.dump(data, json_file, indent=4)

def main():
    #INPUT PATHS
    json_file_path = "01-asf-missing-combinations.json"
    csv_file_path = "via-michelin-01-asf.csv"
    geometry_json_file_path = "polyline_data.json"
    
    data = read_json_file(json_file_path)
    max_vignette_categories, max_toll_categories = find_max_categories(data)
    header = create_header(max_vignette_categories, max_toll_categories)
    mentions_data = extract_mentions_data(data, max_vignette_categories, max_toll_categories)
    save_to_csv(csv_file_path, header, mentions_data)
    
    geometry_data = extract_geometry_data(data)
    save_to_json(geometry_json_file_path, geometry_data)
    
    print("Mentions data extracted and saved to", csv_file_path)
    print("Geometry data extracted and saved to", geometry_json_file_path)

if __name__ == "__main__":
    main()