import requests

URL = "https://secure.thetollroads.com/v1/mobile/payGo2?uniqueID=5504b60f-279f-4e24-a7c3-0fb5cf951d5b&action=loclist"


def get_locations():
    response = requests.get(URL, timeout=100).json()
    return "loc_id", response["info"]
