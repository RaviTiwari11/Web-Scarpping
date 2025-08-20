import aiohttp
import asyncio
from tqdm import tqdm
import os
import json
import time
from urllib.parse import quote

# Create directories
os.makedirs('toll_features/json', exist_ok=True)
os.makedirs('toll_features/failed', exist_ok=True)

# Germany extent in Web Mercator
GERMANY_EXTENT = {
    "xmin": 654216.8550000004,
    "ymin": 6005497.3521,
    "xmax": 1670757.5018999986,
    "ymax": 7343225.739399999
}

def generate_grid(cell_size=39135.7):
    """Generate a grid of bounding boxes"""
    boxes = []
    x = GERMANY_EXTENT["xmin"]
    while x < GERMANY_EXTENT["xmax"]:
        y = GERMANY_EXTENT["ymin"]
        while y < GERMANY_EXTENT["ymax"]:
            box = {
                "xmin": x,
                "ymin": y,
                "xmax": min(x + cell_size, GERMANY_EXTENT["xmax"]),
                "ymax": min(y + cell_size, GERMANY_EXTENT["ymax"])
            }
            boxes.append(box)
            y += cell_size
        x += cell_size
    return boxes

def create_query_url(bbox, format_type="json"):
    """Create query URL for a given bounding box"""
    base_url = "https://webgis.toll-collect.de/server/rest/services/Hosted/MauttabelleMobilithek/FeatureServer/0/query"
    
    geometry = {
        "xmin": bbox["xmin"],
        "ymin": bbox["ymin"],
        "xmax": bbox["xmax"],
        "ymax": bbox["ymax"],
        "spatialReference": {"wkid": 102100}
    }
    
    params = {
        "f": format_type,
        "where": "1=1",
        "returnGeometry": "true",
        "spatialRel": "esriSpatialRelIntersects",
        "geometry": json.dumps(geometry),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "102100",
        "outFields": "*",
        "outSR": "102100"
    }
    
    query_string = "&".join([f"{k}={quote(str(v))}" for k, v in params.items()])
    return f"{base_url}?{query_string}"

async def create_session():
    """Create an aiohttp session"""
    connector = aiohttp.TCPConnector(limit=0, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=60)
    return aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://webgis.toll-collect.de/',
            'Origin': 'https://webgis.toll-collect.de'
        }
    )

async def download_features(session, bbox, semaphore, retry_count=3):
    """Download features in JSON format"""
    url = create_query_url(bbox, "json")
    output_file = f'toll_features/json/features_{bbox["xmin"]}_{bbox["ymin"]}.json'
    
    if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
        return bbox, True, "existing"
    
    for attempt in range(retry_count):
        async with semaphore:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if 'features' in data and len(data['features']) > 0:
                            with open(output_file, 'w') as f:
                                json.dump(data, f)
                            return bbox, True, f"success_{len(data['features'])}"
                        else:
                            return bbox, False, "no_features"
                    
                    elif response.status == 429:  # Too Many Requests
                        wait_time = 2 ** attempt
                        print(f"Rate limited, waiting {wait_time} seconds...")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        print(f"Status {response.status} for bbox {bbox}")
                        if attempt < retry_count - 1:
                            await asyncio.sleep(2)
                            continue
                        return bbox, False, f"status_{response.status}"
                        
            except Exception as e:
                print(f"Error for bbox {bbox}: {str(e)}")
                if attempt < retry_count - 1:
                    await asyncio.sleep(2)
                    continue
                return bbox, False, f"error_{str(e)[:50]}"
    
    return bbox, False, "max_retries"

async def process_boxes(boxes, concurrent_limit=3):
    """Process all bounding boxes"""
    semaphore = asyncio.Semaphore(concurrent_limit)
    results = []
    status_counts = {}
    total_features = 0
    
    async with await create_session() as session:
        tasks = [download_features(session, box, semaphore) for box in boxes]
        
        with tqdm(total=len(boxes), desc="Processing boxes") as pbar:
            for task in asyncio.as_completed(tasks):
                bbox, success, status = await task
                results.append((bbox, success, status))
                
                # Update status counts
                status_counts[status] = status_counts.get(status, 0) + 1
                
                # Update feature count if successful
                if success and status.startswith("success_"):
                    try:
                        features_count = int(status.split("_")[1])
                        total_features += features_count
                    except:
                        pass
                
                pbar.update(1)
                
                # Print progress every 10 boxes
                if len(results) % 10 == 0:
                    print("\nProgress Update:")
                    print(f"Processed: {len(results)}/{len(boxes)} boxes")
                    print(f"Total features: {total_features}")
                    print("\nStatus Counts:")
                    for status_type, count in status_counts.items():
                        print(f"{status_type}: {count}")
                    print("\n")
    
    return results, status_counts, total_features

async def main():
    print("Starting feature extraction...")
    
    # Generate grid
    boxes = generate_grid()
    print(f"Generated {len(boxes)} bounding boxes")
    
    # Process boxes
    start_time = time.time()
    results, status_counts, total_features = await process_boxes(boxes)
    
    # Process results
    successful = [r for r in results if r[1]]
    failed = [r for r in results if not r[1]]
    
    # Save results
    with open('toll_features/successful.json', 'w') as f:
        json.dump(successful, f)
    with open('toll_features/failed/failed.json', 'w') as f:
        json.dump(failed, f)
    
    # Print summary
    duration = time.time() - start_time
    print(f"\nExtraction complete!")
    print(f"Time taken: {duration:.2f} seconds")
    print(f"Successful downloads: {len(successful)}")
    print(f"Failed downloads: {len(failed)}")
    print(f"Total features extracted: {total_features}")
    print("\nStatus Counts:")
    for status, count in status_counts.items():
        print(f"{status}: {count}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nScript interrupted by user")
    except Exception as e:
        print(f"\nError: {str(e)}")