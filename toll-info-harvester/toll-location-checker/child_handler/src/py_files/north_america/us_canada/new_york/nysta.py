import xml.etree.ElementTree as ET
from time import sleep

import requests

URL = "https://www.thruway.ny.gov/xml/interchanges.xml"
PROXIES = {
    "http": "http://lapjokcw-US-rotate:4g0gx9z364al@p.webshare.io:80/",
    "https": "http://lapjokcw-US-rotate:4g0gx9z364al@p.webshare.io:80/",
}
RETRIES = 3
DELAY = 30


def xml_to_json(xml_data):
    root = ET.fromstring(xml_data)
    return [i.attrib for i in root]


def make_request():
    attempt = 0

    while attempt < RETRIES:
        try:
            print(f"Attempt {attempt} of {RETRIES}")
            response = requests.get(
                URL,
                proxies=PROXIES,
                timeout=100,
            )
            return response.text

        except Exception as e:
            print(e)
            attempt += 1

            if attempt < RETRIES:
                sleep(DELAY)
            else:
                print("Max retries exceeded, no more attempts.")
                raise Exception("Max retries exceeded with no successful response.")
    return None


def get_locations():
    response_text = make_request()
    json_data = xml_to_json(response_text)
    return "id", json_data
