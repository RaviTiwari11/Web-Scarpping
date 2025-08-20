import asyncio

import aiohttp
import pandas as pd
import requests


async def check_proxy(url, proxy):
    """Returns True if the proxy is working, False otherwise"""
    try:
        # Send a request to a website using the proxy
        async with aiohttp.ClientSession() as session:
            async with session.get(url, proxy=proxy, ssl=False) as response:
                print(response)
                return proxy, response.status == 200
    except:
        return proxy, False


async def run_proxy_getter(url):
    proxy_website = "https://www.sslproxies.org/"

    response = requests.get(proxy_website, timeout=200)

    proxy_df = pd.read_html(response.content)[0]

    def add_proxy_dict(x):
        proxy_string = f"{x['IP Address']}:{x['Port']}"
        return f"http://{proxy_string}"

    proxy_df["proxy_string"] = proxy_df.apply(add_proxy_dict, axis=1)

    proxy_list = proxy_df["proxy_string"].to_list()
    # Create a list of tasks to run in parallel
    tasks = [asyncio.create_task(check_proxy(url, proxy)) for proxy in proxy_list]

    while tasks:
        # wait for the first task to complete
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

        # get the result of the first completed task
        for task in done:
            proxy, status = task.result()
            if status:
                # exit the event loop as soon as a working proxy is found
                print(f"Working proxy found: {proxy}")
                return proxy
            else:
                # remove the failed task from the list
                tasks.remove(task)
                # if there are no more tasks, exit the event loop
                if not tasks:
                    print("No working proxies found")
                    return None
