import asyncio
import json

import aiohttp
import pandas as pd
import requests


async def check_proxy_new(url, proxy):
    """Returns True if the proxy is working, False otherwise"""
    try:
        # Send a request to a website using the proxy
        async with aiohttp.ClientSession() as session:
            async with session.get(url, proxy=proxy, ssl=False) as response:
                print(response)
                return proxy, response.status == 200
    except:
        return proxy, False


async def run_proxy_getter_new(url):
    proxy_website = "https://www.us-proxy.org/"

    response = requests.get(proxy_website, timeout=200)

    proxy_df = pd.read_html(response.content)[0]

    def add_proxy_dict(x):
        proxy_string = f"{x['IP Address']}:{x['Port']}"
        return f"http://{proxy_string}"

    proxy_df["proxy_string"] = proxy_df.apply(add_proxy_dict, axis=1)

    proxy_list = proxy_df["proxy_string"].to_list()
    # Create a list of tasks to run in parallel
    tasks = [asyncio.create_task(check_proxy_new(url, proxy)) for proxy in proxy_list]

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


working_proxy = asyncio.run(
    run_proxy_getter_new("https://www.invias.gov.co/index.php/listado-tarifas-peajes-2")
)
proxies = {
    "http": working_proxy,
    "https": working_proxy,
}


df_list = []


# url = f'https://hermes.invias.gov.co/arcgis/rest/services/SEIV_GEIV/Peajes_INVIAS/FeatureServer/0/query?f=json&where=1%3D1&returnGeometry=false&spatialRel=esriSpatialRelIntersects&outFields=*&orderByFields=objectid%20ASC&outSR=102100&resultOffset={offset}&resultRecordCount=1000'

url_new = "https://hermes.invias.gov.co/arcgis/rest/services/Mapa_Carreteras/Mapa_de_Carreteras/MapServer/1/query?f=json&where=(1%3D1)&returnGeometry=false&spatialRel=esriSpatialRelIntersects&outFields=*&orderByFields=objectid%20ASC&outSR=102100&resultOffset=0&resultRecordCount=1000"

# url_new_2 = "https://hermes.invias.gov.co/arcgis/rest/services/Mapa_Carreteras/Mapa_de_Carreteras/MapServer/1/query?f=json&returnGeometry=true&spatialRel=esriSpatialRelIntersects&maxAllowableOffset=2445&geometry=%7B%22xmin%22%3A-8766409.899972957%2C%22ymin%22%3A0.000004995614290237427%2C%22xmax%22%3A-7514065.628548961%2C%22ymax%22%3A1252344.271428991%2C%22spatialReference%22%3A%7B%22wkid%22%3A102100%7D%7D&geometryType=esriGeometryEnvelope&inSR=102100&outFields=*&outSR=102100"

r = requests.get(url_new, proxies=proxies)
features = json.loads(r.text)["features"]
df = pd.json_normalize(features)
df_list.append(df)


columbia_toll_data = pd.concat(df_list)
columbia_toll_data.to_csv(r"columbia_oct_2024.csv", encoding="utf-8-sig", index=False)
