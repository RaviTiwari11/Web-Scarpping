import aiohttp
import asyncio
import json
import pandas as pd
import os
from datetime import datetime
import async_timeout
import polyline
from shapely.geometry import LineString, Point
from shapely.wkt import loads

# API configuration
TOLLGURU_API_KEY = 'YOUR_API_KEY'
API_URL = "https://dev.tollapi.tollguru.com/v2/complete-polyline-from-mapping-service"
MAX_CONCURRENT_REQUESTS = 5

def decode_google_polyline(encoded_polyline):
    """Decode a Google encoded polyline into a LineString"""
    decoded_points = polyline.decode(encoded_polyline)
    coordinates = [(lng, lat) for lat, lng in decoded_points]
    return LineString(coordinates)

def create_intersection_linestring(point, input_line, toll_line, buffer_distance=0.0001):
    """Create a small linestring segment at the intersection point"""
    point_buffer = point.buffer(buffer_distance)
    input_segment = input_line.intersection(point_buffer)
    toll_segment = toll_line.intersection(point_buffer)
    
    if isinstance(input_segment, Point):
        input_segment = LineString([
            (point.x - buffer_distance, point.y),
            (point.x + buffer_distance, point.y)
        ])
    if isinstance(toll_segment, Point):
        toll_segment = LineString([
            (point.x, point.y - buffer_distance),
            (point.x, point.y + buffer_distance)
        ])
    
    return input_segment.union(toll_segment)

def process_single_polyline(encoded_polyline, toll_df, case_id, output_dir):
    """Process a single encoded polyline and find its intersections"""
    print(f"Processing polyline for case_id: {case_id}")
    input_line = decode_google_polyline(encoded_polyline)
    
    intersection_data = []
    
    for idx, row in toll_df.iterrows():
        try:
            # Use WKT directly from the CSV
            toll_line = loads(row['WKT_simplified'])
            
            if input_line.intersects(toll_line):
                intersection = input_line.intersection(toll_line)
                
                intersection_points = []
                if isinstance(intersection, Point):
                    intersection_points = [intersection]
                elif isinstance(intersection, LineString):
                    intersection_points = [Point(intersection.coords[len(intersection.coords)//2])]
                else:
                    intersection_points = [point for point in intersection.geoms if isinstance(point, Point)]
                
                for point in intersection_points:
                    intersection_data.append({
                        'case_id': case_id,
                        'intersection_point': f"POINT({point.x} {point.y})",
                        'toll_loc_id': row['toll_loc_id'],
                        'geo_fence_id_pk': row['geo_fence_id_pk'],
                        'toll_system_type': row['toll_system_type'],
                        'tax_rate': row['tax_rate'],
                        'country': row['country'],
                        'toll_group1': row['toll_group1'],
                        'toll_group2': row['toll_group2'],
                        'currency_code': row['currency_code'],
                        'toll_loc_name': row['toll_loc_name'],
                        'road_name': row['road_name'],
                        'system_meta': row['system_meta'],
                        'road_segment_length': row['road_segment_length'],
                        'wkt_linestring': row['WKT_simplified'],
                    })
                    
        except Exception as e:
            print(f"Error processing toll_loc_id {row.get('toll_loc_id', 'unknown')}: {str(e)}")
            continue

    return intersection_data

def process_routes_from_json(routes_data, toll_df, output_dir):
    """Process all routes and create summary"""
    all_intersections = []
    summary_data = []
    
    for case_id, route_data in routes_data.items():
        print(f"\nProcessing case ID: {case_id}")
        encoded_polyline = route_data['encoded_polyline']
        
        intersection_data = process_single_polyline(encoded_polyline, toll_df, case_id, output_dir)
        if intersection_data:
            all_intersections.extend(intersection_data)
            
            # Get metadata if available
            metadata = route_data.get('metadata', {})
            distance_meters = metadata.get('distance_meters', 0)
            duration_seconds = metadata.get('duration_seconds', 0)
            
            # Calculate summary for this case
            total_length = sum(item['road_segment_length'] for item in intersection_data)
            summary_data.append({
                'case_id': case_id,
                'total_road_segment_length': total_length,
                'intersection_count': len(intersection_data),
                'toll_value': route_data.get('toll', 0),
                'route_distance_meters': distance_meters,
                'route_duration_seconds': duration_seconds
            })
    
    if all_intersections:
        # Save combined intersections
        combined_df = pd.DataFrame(all_intersections)
        combined_output_path = os.path.join(output_dir, "route_intersections.csv")
        combined_df.to_csv(combined_output_path, index=False)
        print(f"Combined intersections saved to {combined_output_path}")
        
        # Save summary
        summary_df = pd.DataFrame(summary_data)
        summary_output_path = os.path.join(output_dir, "route_summary.csv")
        summary_df.to_csv(summary_output_path, index=False)
        print(f"Summary saved to {summary_output_path}")
        
        return combined_df, summary_df
    return None, None

async def save_json_file(data, directory, filename):
    """Save JSON data to file"""
    os.makedirs(directory, exist_ok=True)
    file_path = os.path.join(directory, filename)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)
    return file_path

async def process_single_case(session, row, polyline_data, semaphore):
    """Process a single test case with TollGuru API"""
    case_id = row['case_id']
    case_id_str = str(case_id)

    if case_id_str not in polyline_data:
        print(f"No polyline found for case_id {case_id}")
        return None

    encoded_polyline = polyline_data[case_id_str].get('encoded_polyline')
    if not encoded_polyline:
        print(f"No encoded polyline found for case_id {case_id}")
        return None

    payload = {
        "mapProvider": "osm",
        "polyline": encoded_polyline,
        "vehicle": {
            "type": row['vehicle_type'],
            "weight": {
                "value": float(row['weight_value']),
                "unit": "tonnes"
            },
            "axles": int(row['axles']),
            "emissionClass": row['Euro_class']
        },
        "units": {
            "currency": "EUR"
        }
    }

    headers = {
        'x-api-key': TOLLGURU_API_KEY,
        'Content-Type': 'application/json'
    }

    try:
        async with semaphore:
            async with async_timeout.timeout(30):
                async with session.post(API_URL, json=payload, headers=headers) as response:
                    response_json = await response.json()
                    
                    # Save response
                    response_dir = os.path.join('output/api_data')
                    response_file = f'response_{case_id}.json'
                    await save_json_file(response_json, response_dir, response_file)
                    print(f"Saved response for case {case_id}")
                    
                    costs = response_json['route']['costs']
                    distance = response_json['route']['distance']
                    
                    return {
                        'case_id': case_id,
                        'distance_text': distance.get('text'),
                        'distance_metric': distance.get('metric'),
                        'distance_value': distance.get('value'),
                        'fuel_cost': costs.get('fuel'),
                        'tag_cost': costs.get('tag'),
                        'cash_cost': costs.get('cash'),
                        'license_plate_cost': costs.get('licensePlate'),
                        'prepaid_card_cost': costs.get('prepaidCard'),
                        'tag_and_cash_cost': costs.get('tagAndCash'),
                        'minimum_toll_cost': costs.get('minimumTollCost'),
                        'maximum_toll_cost': costs.get('maximumTollCost')
                    }

    except Exception as e:
        print(f"Error processing case {case_id}: {e}")
        return None

async def main():
    # Configuration
    csv_file = 'input/input_test_cases.csv'
    polylines_file = 'output/route_results.json'
    toll_csv_path = "output_simplified.csv"
    output_dir = "output"
    
    # Create output directories
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs('output/api_data', exist_ok=True)

    # Process intersections
    print("Processing intersections...")
    toll_df = pd.read_csv(toll_csv_path)
    with open(polylines_file, 'r') as f:
        routes_data = json.load(f)
    
    intersections_df, summary_df = process_routes_from_json(routes_data, toll_df, output_dir)

    # Process API calls
    print("\nProcessing API calls...")
    input_df = pd.read_csv(csv_file)
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    async with aiohttp.ClientSession() as session:
        tasks = []
        for _, row in input_df.iterrows():
            task = asyncio.ensure_future(
                process_single_case(session, row, routes_data, semaphore)
            )
            tasks.append(task)

        api_results = [r for r in await asyncio.gather(*tasks) if r is not None]

    if api_results:
        api_df = pd.DataFrame(api_results)
        api_df.to_csv(os.path.join(output_dir, 'api_results.csv'), index=False)
        print("API results saved")

    # Merge the results based on case_id
    if intersections_df is not None and len(api_results) > 0:
        api_df = pd.DataFrame(api_results)
        
        # Merge summary with API results
        if summary_df is not None:
            summary_df['case_id'] = summary_df['case_id'].astype(str)
            api_df['case_id'] = api_df['case_id'].astype(str)
            
            merged_df = pd.merge(
                summary_df,
                api_df,
                on='case_id',
                how='outer',
                suffixes=('_summary', '_api')
            )
            
            merged_df.to_csv(os.path.join(output_dir, 'merged_results.csv'), index=False)
            print("\nMerged results saved to results/merged_results.csv")

if __name__ == "__main__":
    asyncio.run(main())