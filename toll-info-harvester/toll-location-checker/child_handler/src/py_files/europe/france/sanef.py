import requests

URL = "https://www.autoroutes.sanef.com/api/map/poi"


def transform(json_data):
    peages = [item for item in json_data if item["type"] == "Peage"]
    return peages


def get_locations():
    headers = {
        "Authorization": "Basic dGhvbWFzLm1lbmdhOmFsdGVyd2F5",
    }
    response = requests.get(URL, headers=headers, timeout=100).json()
    response_json = transform(response)
    return "id", response_json
