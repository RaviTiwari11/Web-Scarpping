import json
import re

import requests

URL = (
    "https://www.ositran.gob.pe/anterior/tarifas-de-peajes-en-carreteras-concesionadas/"
)


def transform(response_text):
    pattern = r"var peajes = JSON\.parse\(\'(.*?)\'\);"
    match = re.search(pattern, response_text, re.DOTALL)

    extracted_json = match.group(1)
    return json.loads(extracted_json)


def make_request():
    response = requests.get(URL, timeout=100)
    return response.text


def get_locations():
    response_text = make_request()
    response_json = transform(response_text)
    return "id", response_json
