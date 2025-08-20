import requests

URL = "https://www.neaodos.gr/map-pix/api/tolls"


def get_locations():
    response = requests.get(URL, timeout=100).json()
    return None, response["data"]
