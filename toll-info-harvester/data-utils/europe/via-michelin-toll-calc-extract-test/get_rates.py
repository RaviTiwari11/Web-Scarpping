import aiohttp
import asyncio
import json
import pandas as pd

async def scrape_via_michelin(session, start_id, end_id, start_lat, start_lon, end_lat, end_lon):
    url = f"https://api.michelin.com/maps/routes/v1/standard/calculateRoute/{start_lon},{start_lat};{end_lon},{end_lat}?vehicle=public_bus&geometries=polyline&unit=metric"
    headers = {
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Connection': 'keep-alive',
        'If-None-Match': 'W/"4fe22-rZGIDBONQZEwhBirygxLDlKT+C8"',
        'Origin': 'https://www.viamichelin.com',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'cross-site',
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
        'apiKey': 'gNBNYEzkhAcA0ZMJyEtFeAwJdXOTvZDT',
        'sec-ch-ua': '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"'
    }
    async with session.get(url, headers=headers) as response:
        data = await response.json()
        key = f"{start_id}_{end_id}"
        try:
            first_route = data['routes'][0]  # Extract the first route
            first_route['key'] = key  # Add key to the first route dictionary
            return first_route
        except KeyError:
            print(f"No 'routes' key found for {key}")
            return None

async def main():
    df = pd.read_csv('input-coords.csv', encoding='utf-8')
    # df = pd.read_csv('test.csv', encoding='utf-8')

    async with aiohttp.ClientSession() as session:
        tasks = []
        all_data = {}
        for index, row in df.iterrows():
            start_id = row['start_LocId']
            end_id = row['end_LocId']
            start_lat = row['start_lat']
            start_lon = row['start_lon']
            end_lat = row['end_lat']
            end_lon = row['end_lon']
            task = asyncio.create_task(scrape_via_michelin(session, start_id, end_id, start_lat, start_lon, end_lat, end_lon))
            tasks.append(task)
        responses = await asyncio.gather(*tasks)
        for response in responses:
            if response is not None:
                all_data[response['key']] = response  # Store the first route in all_data using the 'key' from the response

    with open('01-asf-missing-combinations.json', 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=4)
    print("JSON created")

if __name__ == "__main__":
    asyncio.run(main())