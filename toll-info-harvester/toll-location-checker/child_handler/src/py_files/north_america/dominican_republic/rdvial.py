import json

import lxml.html
import requests

URL = "https://rdvial.gob.do/peajes/"


def transform(response_text):
    parsed_response = lxml.html.fromstring(response_text)
    element = parsed_response.xpath(
        "//div[@id='wpmapblock_153ead85' and @data-settings]"
    )[0]

    extracted_json = element.get("data-settings")
    return json.loads(extracted_json)["map_marker"]


def make_request():
    response = requests.get(URL, timeout=100)
    return response.text


def get_locations():
    response_text = make_request()
    response_json = transform(response_text)
    return "title", response_json
