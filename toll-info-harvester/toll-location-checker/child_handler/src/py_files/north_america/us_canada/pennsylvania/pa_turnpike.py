import json
import re

import requests

URL = "https://www.paturnpike.com/toll-calculator"


def transform(response_text):
    pattern = r"var serverData = ({.*?});"
    match = re.search(pattern, response_text, re.DOTALL)

    extracted_json = match.group(1)
    json_data = json.loads(extracted_json)
    return json_data["tollInterchanges"]


def get_locations():
    response = requests.get(URL, timeout=100)
    response_json = transform(response.text)
    return "id", response_json
