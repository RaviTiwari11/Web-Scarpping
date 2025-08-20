from app.config import set_config_variable, ROOT_DIR, S3_BUCKET, S3_DIR, LOADER_TYPE
import sys

sys.path.append(str(ROOT_DIR))
import requests
import pandas as pd
import re
from tenacity import retry, stop_after_attempt, wait_fixed
import aiohttp
import httpx
import anyio
import asyncio
from itertools import combinations, product, permutations
import numpy as np
from pathlib import Path
from s3path import S3Path
from datetime import datetime
import awswrangler as wr
import os
from dotenv import load_dotenv

load_dotenv()


def make_get_request(URL, headers=None, payload=None, proxies=False, timeout=None,max_retries=None):
    if proxies and max_retries:
        proxies = {
                "http": os.getenv("US_PROXY_HTTP"),
                "https": os.getenv("US_PROXY_HTTPS")
            }
        for i in range(max_retries):
            try:
                response = requests.get(URL, data=payload, headers=headers, proxies=proxies,timeout=timeout)
                if response.status_code == 200:
                    return response
            except Exception as e:
                print(f'error :{e}. Retrying {i+1}/{max_retries}.')
        print('max retries reached')
        return None
    elif proxies == False and max_retries:
        for i in range(max_retries):
            try:
                response = requests.get(URL, data=payload, headers=headers,timeout=timeout)
                if response.status_code == 200:
                    return response
            except Exception as e:
                print(f'error :{e}. Retrying {i+1}/{max_retries}.')
        print('max retries reached')
        return None
    else:
        response = requests.get(URL, data=payload, headers=headers,timeout=timeout)
        response.raise_for_status()  # Raises stored HTTPError, if one occurred.
        return response


def make_post_request(URL, headers=None, payload=None, proxies=False,timeout=None,max_retries=None):
    if proxies and max_retries:
        proxies = {
                "http": os.getenv("US_PROXY_HTTP"),
                "https": os.getenv("US_PROXY_HTTPS")
            }
        for i in range(max_retries):
            try:
                response = requests.post(URL, data=payload, headers=headers, proxies=proxies,timeout=timeout)
                if response.status_code == 200:
                    return response
            except Exception as e:
                print(f'error :{e}. Retrying {i+1}/{max_retries}.')
        print('max retries reached')
        return None
    elif proxies == False and max_retries:
        for i in range(max_retries):
            try:
                response = requests.post(URL, data=payload, headers=headers,timeout=timeout)
                if response.status_code == 200:
                    return response
            except Exception as e:
                print(f'error :{e}. Retrying {i+1}/{max_retries}.')
        print('max retries reached')
        return None
    else:
        response = requests.post(URL, data=payload, headers=headers,timeout=timeout)
        response.raise_for_status()  # Raises stored HTTPError, if one occurred.
        return response


def combinations_to_dict(elements, element_keys, keys, iterables):
    for values in product(*iterables, permutations(elements, len(element_keys))):
        # Merge keys with corresponding values, and add combinations
        yield {**dict(zip(keys, values[:-1])), **dict(zip(element_keys, values[-1]))}


@retry(stop=stop_after_attempt(30), wait=wait_fixed(30))
async def make_async_post_request(
    session,
    URL,
    headers,
    response_type,
    payload=None,
    max_retries=1,
    use_proxy=False,
    msg=None,
):
    if use_proxy:
        proxies = os.getenv("US_PROXY_HTTP")

        for retry in range(max_retries):
            try:
                async with session.post(
                    URL, data=payload, headers=headers, proxy=proxies
                ) as response:
                    response.raise_for_status()
                    if response.status == 200 and msg in await response.text():
                        return await response.text()

            except Exception as e:
                # print(f"Proxy failed: {e}. Retrying {retry+1}/{max_retries}.")
                print(f"Proxy failed: {type(e).__name__}: {e}. Retrying {retry+1}/{max_retries}.")
                await asyncio.sleep(3)


        print("max retries reached")
        return None

    if response_type == "text":
        for retry in range(max_retries):
            try:
                async with session.post(URL, data=payload, headers=headers) as response:
                    response.raise_for_status()
                    if response.status == 200 and msg in await response.text():
                        return await response.text()
            except Exception as e:
                print(f"Error occurred: {e}. Retrying {retry+1}/{max_retries}.")
                await asyncio.sleep(3)
        print(f"Failed to get response after {max_retries} attempts.")
        return None

    elif response_type == "json":
        retries = 0
        while retries < max_retries:
            try:
                async with session.post(URL, data=payload, headers=headers) as response:
                    response.raise_for_status()
                    json_content = await response.json()
                    if response.status == 200 and json_content != {}:
                        return json_content
            except (aiohttp.ClientResponseError, aiohttp.ClientConnectorError) as e:
                print(f"Error occurred: {e}. Retrying {retries + 1}/{max_retries}.")
                await asyncio.sleep(3)
                retries += 1
            except Exception as e:
                print(f"Error occurred: {e}. Retrying {retries + 1}/{max_retries}.")
                await asyncio.sleep(3)
                retries += 1

        print(f"Failed to get response after {max_retries} attempts.")
        return None


@retry(stop=stop_after_attempt(30), wait=wait_fixed(30))
async def make_async_get_request(
    session,
    URL,
    headers,
    response_type,
    payload=None,
    max_retries=1,
    use_proxy=False,
    msg=None,
):
    if use_proxy:
        proxies = os.getenv("US_PROXY_HTTP")

        for retry in range(max_retries):
            try:
                async with session.get(
                    URL, data=payload, headers=headers, proxy=proxies
                ) as response:
                    response.raise_for_status()
                    if response.status == 200 and msg in await response.text():
                        return await response.text()

            except Exception as e:
                # print(f"Proxy failed: {e}. Retrying {retry+1}/{max_retries}.")
                print(f"Proxy failed: {type(e).__name__}: {e}. Retrying {retry+1}/{max_retries}.")
                await asyncio.sleep(3)

        print("max retries reached")
        return None

    if response_type == "text":
        for retry in range(max_retries):
            try:
                async with session.get(URL, data=payload, headers=headers) as response:
                    response.raise_for_status()
                    if response.status == 200 and msg in await response.text():
                        return await response.text()
            except Exception as e:
                print(f"Error occurred: {e}. Retrying {retry+1}/{max_retries}.")
                await asyncio.sleep(3)
        print(f"Failed to get response after {max_retries} attempts.")
        return None

    elif response_type == "json":
        retries = 0
        while retries < max_retries:
            try:
                async with session.get(URL, data=payload, headers=headers) as response:
                    response.raise_for_status()
                    json_content = await response.json()
                    if response.status == 200 and json_content != {}:
                        return json_content
            except (aiohttp.ClientResponseError, aiohttp.ClientConnectorError) as e:
                print(f"Error occurred: {e}. Retrying {retries + 1}/{max_retries}.")
                await asyncio.sleep(3)
                retries += 1
            except Exception as e:
                print(f"Error occurred: {e}. Retrying {retries + 1}/{max_retries}.")
                await asyncio.sleep(3)
                retries += 1

        print(f"Failed to get response after {max_retries} attempts.")
        return None
