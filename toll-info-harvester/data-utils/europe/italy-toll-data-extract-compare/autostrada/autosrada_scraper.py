import pandas as pd
import aiohttp
import asyncio
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Set, List, Optional
import logging
from aiohttp import ClientTimeout
from tqdm.asyncio import tqdm
import random
from itertools import cycle

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('toll_fetcher.log'),
        logging.StreamHandler()
    ]
)

class ProxyManager:
    def __init__(self, proxy_file: str = None, proxy_list: List[str] = None):
        """Initialize ProxyManager with either a file containing proxies or a list of proxies."""
        if proxy_file:
            with open(proxy_file, 'r') as f:
                self.proxies = [line.strip() for line in f if line.strip()]
        elif proxy_list:
            self.proxies = proxy_list
        else:
            raise ValueError("Either proxy_file or proxy_list must be provided")
        
        self.proxy_cycle = cycle(self.proxies)
        self.proxy_stats = {proxy: {'success': 0, 'failure': 0} for proxy in self.proxies}
        logging.info(f"Initialized ProxyManager with {len(self.proxies)} proxies")
    
    def get_next_proxy(self) -> str:
        """Get next proxy from rotation."""
        return next(self.proxy_cycle)
    
    def update_stats(self, proxy: str, success: bool):
        """Update success/failure statistics for a proxy."""
        if success:
            self.proxy_stats[proxy]['success'] += 1
        else:
            self.proxy_stats[proxy]['failure'] += 1
    
    def get_stats(self) -> Dict:
        """Get proxy usage statistics."""
        return self.proxy_stats

class ResponseCache:
    def __init__(self, json_file: str, cache_duration_days: int = 30):
        self.json_file = json_file
        self.cache_duration = timedelta(days=cache_duration_days)
        self.data = self._load_cache()

    def _load_cache(self) -> dict:
        if Path(self.json_file).exists():
            with open(self.json_file, 'r') as f:
                return json.load(f)
        return {}

    def save(self):
        with open(self.json_file, 'w') as f:
            json.dump(self.data, f, indent=2)

    def get(self, key: str) -> Optional[dict]:
        if key in self.data:
            cached_data = self.data[key]
            if 'timestamp' in cached_data and 'response' in cached_data:
                cache_time = datetime.fromisoformat(cached_data['timestamp'])
                if datetime.now() - cache_time < self.cache_duration:
                    return cached_data
        return None

    def set(self, key: str, value: dict):
        self.data[key] = value

async def fetch_toll_rate(session: aiohttp.ClientSession, 
                         start_station: int, 
                         end_station: int, 
                         c_ret: int,
                         use_proxy: bool = False,
                         proxy_manager: Optional[ProxyManager] = None,
                         max_retries: int = 3) -> dict:
    """Fetch toll rate using aiohttp session with optional proxy support."""
    url = "https://q2ntznmgzf.execute-api.eu-central-1.amazonaws.com/tolling"
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/json',
        'origin': 'https://viabilita.autostrade.it',
        'referer': 'https://viabilita.autostrade.it/',
        'sec-ch-ua': '"Chromium";v="130", "Google Chrome";v="130", "Not?A_Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'cross-site',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
    }
    
    payload = {
        "cStzIni": start_station,
        "cStzFin": end_station,
        "cRet": c_ret
    }
    
    for retry in range(max_retries):
        try:
            proxy = None
            if use_proxy and proxy_manager:
                proxy = proxy_manager.get_next_proxy()
            
            async with session.post(url, 
                                  headers=headers, 
                                  json=payload,
                                  proxy=proxy if use_proxy else None,
                                  timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    if use_proxy and proxy_manager:
                        proxy_manager.update_stats(proxy, True)
                    return {
                        'success': True,
                        'data': data,
                        'error': None,
                        'proxy_used': proxy if use_proxy else None
                    }
                else:
                    if use_proxy and proxy_manager:
                        proxy_manager.update_stats(proxy, False)
                    if retry == max_retries - 1:
                        return {
                            'success': False,
                            'data': None,
                            'error': f'HTTP {response.status}',
                            'proxy_used': proxy if use_proxy else None
                        }
        except Exception as e:
            if use_proxy and proxy_manager:
                proxy_manager.update_stats(proxy, False)
            if retry == max_retries - 1:
                return {
                    'success': False,
                    'data': None,
                    'error': str(e),
                    'proxy_used': proxy if use_proxy else None
                }
            await asyncio.sleep(1)
    
    return {
        'success': False,
        'data': None,
        'error': 'Max retries exceeded',
        'proxy_used': proxy if use_proxy else None
    }

async def process_combinations_chunk(session: aiohttp.ClientSession,
                                  chunk: pd.DataFrame,
                                  cache: ResponseCache,
                                  use_proxy: bool,
                                  proxy_manager: Optional[ProxyManager],
                                  semaphore: asyncio.Semaphore) -> Dict[str, bool]:
    """Process a chunk of combinations concurrently."""
    async def process_single(row):
        async with semaphore:
            key = f"{row['start_station']}_{row['end_station']}_{row['c_ret']}"
            
            cached_response = cache.get(key)
            if cached_response is not None:
                return key, True
            
            result = await fetch_toll_rate(
                session,
                int(row['start_station']),
                int(row['end_station']),
                int(row['c_ret']),
                use_proxy,
                proxy_manager
            )
            
            if result['success']:
                cache.set(key, {
                    'timestamp': datetime.now().isoformat(),
                    'response': result['data'],
                    'metadata': {
                        'start_description': row['start_description'],
                        'end_description': row['end_description'],
                        'involves_997': row['involves_997'],
                        'is_same_road': row['is_same_road'],
                        'proxy_used': result['proxy_used']
                    }
                })
                return key, True
            else:
                cache.set(key, {
                    'timestamp': datetime.now().isoformat(),
                    'error': result['error'],
                    'metadata': {
                        'start_description': row['start_description'],
                        'end_description': row['end_description'],
                        'involves_997': row['involves_997'],
                        'is_same_road': row['is_same_road'],
                        'proxy_used': result['proxy_used']
                    }
                })
                return key, False
    
    tasks = [process_single(row) for _, row in chunk.iterrows()]
    results = await tqdm.gather(*tasks)
    return dict(results)

async def process_toll_rates(input_file: str, 
                           json_file: str, 
                           missing_file: str,
                           use_proxy: bool = False,
                           proxy_manager: Optional[ProxyManager] = None,
                           concurrent_requests: int = 10,
                           chunk_size: int = 100,
                           cache_duration_days: int = 30):
    """Process toll rates concurrently using aiohttp with optional proxy support."""
    df = pd.read_csv(input_file)
    cache = ResponseCache(json_file, cache_duration_days)
    logging.info(f"Loaded {len(df)} combinations from {input_file}")
    
    # Filter out combinations that have valid cached responses
    df_to_process = pd.DataFrame([row for _, row in df.iterrows() 
                                if cache.get(f"{row['start_station']}_{row['end_station']}_{row['c_ret']}") is None])
    
    if df_to_process.empty:
        logging.info("All combinations have valid cached responses")
        return
    
    logging.info(f"Processing {len(df_to_process)} combinations")
    
    semaphore = asyncio.Semaphore(concurrent_requests)
    conn = aiohttp.TCPConnector(ssl=False)
    
    async with aiohttp.ClientSession(connector=conn) as session:
        for i in range(0, len(df_to_process), chunk_size):
            chunk = df_to_process.iloc[i:i + chunk_size]
            logging.info(f"Processing chunk {i//chunk_size + 1}/{len(df_to_process)//chunk_size + 1}")
            
            results = await process_combinations_chunk(
                session, 
                chunk, 
                cache, 
                use_proxy,
                proxy_manager, 
                semaphore
            )
            
            cache.save()
            
            success_count = sum(1 for success in results.values() if success)
            logging.info(f"Chunk completed. Success: {success_count}/{len(results)}")
    
    # Log proxy statistics if using proxies
    if use_proxy and proxy_manager:
        logging.info("\nProxy Statistics:")
        for proxy, stats in proxy_manager.get_stats().items():
            success_rate = stats['success'] / (stats['success'] + stats['failure']) * 100 if stats['success'] + stats['failure'] > 0 else 0
            logging.info(f"Proxy {proxy}: Success rate {success_rate:.2f}% ({stats['success']}/{stats['success'] + stats['failure']} requests)")
    
    # Save missing combinations
    missing_df = pd.DataFrame([row for _, row in df.iterrows() 
                             if cache.get(f"{row['start_station']}_{row['end_station']}_{row['c_ret']}") is None or
                             'error' in cache.get(f"{row['start_station']}_{row['end_station']}_{row['c_ret']}")])
    
    if not missing_df.empty:
        missing_df.to_csv(missing_file, index=False)
        logging.info(f"Saved {len(missing_df)} missing combinations to {missing_file}")

def main():
    """Main function to fetch toll rates."""
    
    output_dir = f"toll_rates_{datetime.now().strftime('%Y%m%d')}"
    # Configuration
    input_file = "toll_plazas/station_combinations.csv"
    json_file = f"{output_dir}/toll_rates.json"
    missing_file = f"{output_dir}/missing_combinations.csv"
    
    # Proxy configuration
    use_proxy = False  # Set to True to enable proxy usage
    proxy_list = [
        "http://proxy1:port",
        "http://proxy2:port",
        "http://proxy3:port"
    ]
    
    # Processing options
    concurrent_requests = 10
    chunk_size = 500
    cache_duration_days = 30
    
    logging.info("Starting toll rate fetching...")
    
    # Initialize proxy manager if using proxies
    proxy_manager = None
    if use_proxy:
        try:
            proxy_manager = ProxyManager(proxy_list=proxy_list)
            logging.info("Proxy manager initialized successfully")
        except Exception as e:
            logging.error(f"Failed to initialize proxy manager: {e}")
            logging.info("Continuing without proxy support")
            use_proxy = False
    
    try:
        asyncio.run(process_toll_rates(
            input_file=input_file,
            json_file=json_file,
            missing_file=missing_file,
            use_proxy=use_proxy,
            proxy_manager=proxy_manager,
            concurrent_requests=concurrent_requests,
            chunk_size=chunk_size,
            cache_duration_days=cache_duration_days
        ))
        logging.info("Process completed successfully!")
    except Exception as e:
        logging.error(f"Process failed: {e}")
    finally:
        if use_proxy and proxy_manager:
            logging.info("Final Proxy Statistics:")
            for proxy, stats in proxy_manager.get_stats().items():
                success_rate = stats['success'] / (stats['success'] + stats['failure']) * 100 if stats['success'] + stats['failure'] > 0 else 0
                logging.info(f"Proxy {proxy}: Success rate {success_rate:.2f}% ({stats['success']}/{stats['success'] + stats['failure']} requests)")

if __name__ == "__main__":
    main()
    
    