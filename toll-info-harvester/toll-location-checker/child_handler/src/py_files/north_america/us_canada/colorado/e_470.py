import requests

URL = "https://www.e-470.com/app/themes/fru_timber/calculator/data.json"


def get_locations():
    response = requests.get(URL, timeout=100).json()
    return "name", [*response["plazas"], *response["intersections"]]
