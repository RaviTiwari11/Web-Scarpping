import json
import re

import requests

URL = "https://www.maineturnpike.com/cmstemplates/MTA11/assets/js/map.js"


def transform(response_text):
    pattern = re.compile(r"\[(.*?)];", re.DOTALL)
    matches = pattern.findall(response_text)

    response_json = []
    for match in matches[:-2]:
        original_string = "[" + match + "]"

        cleaned_string = re.sub(r'<img.*?png" />', "", original_string)
        cleaned_string = re.sub(
            r"<img.*?Truck Stop Electrification Units Available", "", cleaned_string
        )
        cleaned_string = re.sub(r"<table.*?table>", "", cleaned_string)

        cleaned_string = (
            cleaned_string.replace("'", '"').replace("\r", "").replace("\n", "")
        )
        response_json.extend(json.loads(cleaned_string))

    return response_json


def make_request():
    response = requests.get(URL, timeout=100)
    return response.text


def get_locations():
    response_text = make_request()
    response_json = transform(response_text)

    return None, response_json
