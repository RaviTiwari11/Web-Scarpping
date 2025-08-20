import os
import csv

# Specify the paths to the folders and files
folder1 = "output-data/output-intersections"
folder2 = "output-data/csv-output-paid-segment"
road_segments_file = "13-zoom-linestrings-geofence-wkb-2024-04-27.csv"
output_file = "output-data/missing-segments-comparison.csv"

def read_edids_from_csv(file_path):
    with open(file_path, "r") as csv_file:
        reader = csv.reader(csv_file)
        headers = next(reader)
        return set(row[headers.index("edid")] for row in reader)

def get_road_segment_length(edid, road_segments):
    return float(road_segments.get(edid, 0))

def compare_csv_files(file, folder1, folder2, road_segments):
    file1_path = os.path.join(folder1, file)
    file2_path = os.path.join(folder2, file)

    edids1 = read_edids_from_csv(file1_path)
    edids2 = read_edids_from_csv(file2_path)

    missing_in_file1 = [(edid, get_road_segment_length(edid, road_segments)) for edid in edids2 - edids1]
    missing_in_file2 = [(edid, get_road_segment_length(edid, road_segments)) for edid in edids1 - edids2]

    total_length_file1 = sum(length for _, length in missing_in_file1)
    total_length_file2 = sum(length for _, length in missing_in_file2)

    return [
        file,
        [edid for edid, _ in missing_in_file1],
        [length for _, length in missing_in_file1],
        [edid for edid, _ in missing_in_file2],
        [length for _, length in missing_in_file2],
        total_length_file1,
        total_length_file2
    ]

def read_road_segments_csv(file_path):
    road_segments = {}
    with open(file_path, "r") as csv_file:
        reader = csv.reader(csv_file)
        headers = next(reader)
        for row in reader:
            edid = row[headers.index("edid")]
            length = row[headers.index("road_segment_length")]
            road_segments[edid] = length
    return road_segments

def write_comparison_results_to_csv(results, output_file, folder1, folder2):
    with open(output_file, "w", newline="") as output_csv:
        writer = csv.writer(output_csv)
        writer.writerow([
            "File Name",
            f"Missing EDIDs in {folder2}",
            f"Lengths of Missing EDIDs in {folder2}",
            f"Missing EDIDs in {folder1}",
            f"Lengths of Missing EDIDs in {folder1}",
            f"Total Length Missing in {folder2}",
            f"Total Length Missing in {folder1}"
        ])
        writer.writerows([
            [
                file,
                ", ".join(missing_edids1),
                ", ".join(str(length) for length in missing_lengths1),
                ", ".join(missing_edids2),
                ", ".join(str(length) for length in missing_lengths2),
                total_length1,
                total_length2
            ]
            for file, missing_edids1, missing_lengths1, missing_edids2, missing_lengths2, total_length1, total_length2 in results
        ])

def main():
    files1 = [file for file in os.listdir(folder1) if file.endswith(".csv")]
    road_segments = read_road_segments_csv(road_segments_file)
    results = []

    for file in files1:
        if file in os.listdir(folder2):
            comparison_result = compare_csv_files(file, folder1, folder2, road_segments)
            results.append(comparison_result)

    write_comparison_results_to_csv(results, output_file, folder1, folder2)
    print(f"Comparison results saved to {output_file}")

if __name__ == "__main__":
    main()