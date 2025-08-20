import asyncio
import aiohttp
import pandas as pd
import polyline as poly
from shapely.geometry import LineString, Point
from shapely import affinity
import numpy as np
from typing import Tuple, Optional
import random
import os

async def get_routing(start: str, end: str, session: aiohttp.ClientSession, semaphore: asyncio.Semaphore, retries: int = 5, base_delay: float = 2.0) -> Optional[LineString]:
    """
    Async function to get routing data with improved retry mechanism.
    Tries an alternate URL if the main one fails.
    """
    main_url = f'https://prd.osrm.europe.car.mapup.ai/match/v1/driving/{start};{end}?overview=full&radiuses=49;49'  # Replace with your main URL
    alt_url = f'https://prd.osrm.europe.car.mapup.ai/route/v1/driving/{start};{end}?overview=full'  # Replace with the alternate URL
    urls = [main_url, alt_url]
    
    for attempt in range(1, retries + 1):
        url = urls[0] if attempt == 1 else urls[1]  # Use alternate URL if the first attempt fails
        
        try:
            print(f"Attempt {attempt} for coordinates {start} to {end} using {'main' if attempt == 1 else 'alternate'} URL")
            
            async with semaphore:
                async with session.get(url, timeout=30) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        # Check if data contains 'matchings' or 'routes' and handle accordingly
                        if 'matchings' in data and data['matchings']:
                            polyline_str = data['matchings'][0]['geometry']
                            decoded_poly = poly.decode(polyline_str, geojson=True)
                            return LineString(decoded_poly)
                        
                        elif 'routes' in data and data['routes']:
                            polyline_str = data['routes'][0]['geometry']
                            decoded_poly = poly.decode(polyline_str, geojson=True)
                            return LineString(decoded_poly)

        except Exception as e:
            print(f"Error in attempt {attempt} with URL {url}: {str(e)}")
            await asyncio.sleep(base_delay * attempt)  # Exponential backoff
    
    return None  # Return None if all attempts fail

async def process_row(row: pd.Series, session: aiohttp.ClientSession, semaphore: asyncio.Semaphore) -> Tuple[float, float, LineString, Optional[LineString]]:
    """
    Async function to process a single row of data
    """
    try:
        # Create coordinate strings
        start = f"{row['Länge Von']},{row['Breite Von']}"
        end = f"{row['Länge Nach']},{row['Breite Nach']}"
        
        # Get routing
        line = await get_routing(start, end, session, semaphore)
        if line is None:
            return np.nan, np.nan, np.nan, np.nan
        
        # Calculate center point
        center = line.interpolate(line.project(line.centroid))
        
        # Calculate perpendicular line
        buffer_size = 0.000055
        seg_line = center.buffer(buffer_size).intersection(line)
        
        if seg_line.geom_type == 'MultiLineString':
            rotate_seg = affinity.rotate(seg_line, 90, 'center')
            perp_line = LineString([Point(rotate_seg.geoms[0].coords[0]), 
                                    Point(rotate_seg.geoms[-1].coords[-1])])
        else:
            rotate_seg = affinity.rotate(seg_line, 90, 'center')
            perp_line = (LineString([Point(rotate_seg.coords[0]), Point(rotate_seg.coords[-1])])
                         if not len(rotate_seg.coords) == 2 else rotate_seg)
        
        return center.x, center.y, line, perp_line
        
    except Exception as e:
        print(f"Error processing row: {str(e)}")
        return np.nan, np.nan, np.nan, np.nan

async def process_data_in_batches(input_path: str, output_path: str, progress_path: str, batch_size: int = 5) -> None:
    """
    Async function to process the CSV data in batches with improved error handling
    """
    # Read the input CSV
    df = pd.read_csv(input_path)
    
    # Initialize new columns if they don't exist
    if 'Center_x' not in df.columns:
        df['Center_x'] = np.nan
    if 'Center_y' not in df.columns:
        df['Center_y'] = np.nan
    if 'Section_Polyline' not in df.columns:
        df['Section_Polyline'] = np.nan
    if 'wkt_linestring' not in df.columns:
        df['wkt_linestring'] = np.nan
    
    # Read progress from file if it exists, otherwise start from the first row
    if os.path.exists(progress_path):
        with open(progress_path, 'r') as f:
            start_idx = int(f.read().strip())
    else:
        start_idx = 0

    # Create a semaphore to limit concurrency
    semaphore = asyncio.Semaphore(1000)  # Limit concurrency to 20 workers
    
    # Create a session for all requests
    async with aiohttp.ClientSession() as session:
        
        # Process in batches
        total_rows = len(df)
        for start_idx in range(start_idx, total_rows, batch_size):
            end_idx = min(start_idx + batch_size, total_rows)
            print(f"\nProcessing batch {start_idx//batch_size + 1} (rows {start_idx+1} to {end_idx})")
            
            tasks = []
            indices = []
            # Process each row in the batch
            for idx in range(start_idx, end_idx):
                if pd.isna(df.loc[idx, 'Center_x']):  # Only process if not already done
                    print(f"\nProcessing row {idx+1}/{total_rows}")
                    indices.append(idx)
                    row = df.loc[idx]
                    task = asyncio.create_task(process_row(row, session, semaphore))
                    tasks.append(task)
            
            # Run all tasks concurrently
            results = await asyncio.gather(*tasks)
            
            # Update DataFrame with results
            for idx, result in zip(indices, results):
                center_x, center_y, section_line, wkt_line = result
                df.loc[idx, 'Center_x'] = center_x
                df.loc[idx, 'Center_y'] = center_y
                df.loc[idx, 'Section_Polyline'] = section_line
                df.loc[idx, 'wkt_linestring'] = wkt_line
            
            # Save after each batch to ensure no data loss
            df.to_csv(output_path, index=False)
            
            # Save progress
            with open(progress_path, 'w') as f:
                f.write(str(end_idx))
            
            print(f"Batch completed and saved. Waiting before next batch...")
            # Add a longer delay between batches
            await asyncio.sleep(random.uniform(10, 15))

def main():
    # Define your input and output paths
    input_path = '/Users/pulkitrathi/Downloads/remaining-segments-germany.csv'
    output_path = '/Users/pulkitrathi/Downloads/remaining-segments-germany-linestring.csv'
    progress_path = '/Users/pulkitrathi/Downloads/progress-remaining.txt'  # File to save progress
    
    # Process the data
    asyncio.run(process_data_in_batches(input_path, output_path, progress_path, batch_size=1000))
    print("Processing completed!")

if __name__ == "__main__":
    main()
