import json
import re

import requests

URL = "https://www.aegeanmotorway.gr/en/travel-info/toll-cost/?_gl=1*1lut4po*_ga*MTQ5MDQzNDMwMy4xNzEzMzU3NDEx*_up*MQ..*_ga_XYLQ4CVEQ7*MTcxMzM1NzQxMS4xLjAuMTcxMzM1NzQxMS4wLjAuMA.."


def transform(response_text):
    pattern = r"toll_stations = (\[.*?\]);"
    match = re.search(pattern, response_text, re.DOTALL)

    toll_stations_json = match.group(1)
    return json.loads(toll_stations_json)


def get_locations():
    response = requests.get(URL, timeout=100)
    response_json = transform(response.text)
    return "Id", response_json
