import requests

URL = "https://en.vegfinans.no/api/trpc/tollCompanies.getTollCompanies?batch=1&input=%7B%220%22%3A%7B%22json%22%3A%7B%22status%22%3Anull%2C%22userLocation%22%3Anull%7D%2C%22meta%22%3A%7B%22values%22%3A%7B%22userLocation%22%3A%5B%22undefined%22%5D%7D%7D%7D%7D"


def transform(json_data):
    toll_plaza_locations = []
    for i in json_data:
        toll_plaza_locations.extend(i["tollStations"])
    return toll_plaza_locations


def get_locations():
    response = requests.get(URL, timeout=100).json()
    json_data = response[0]["result"]["data"]["json"]
    result = transform(json_data)
    return "loc_id", result
