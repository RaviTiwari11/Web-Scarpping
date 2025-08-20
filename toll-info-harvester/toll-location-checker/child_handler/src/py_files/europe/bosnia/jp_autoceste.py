import requests

URL = "https://jpacbackend.rutmap.com/points/getPoints/LOC/15.758289348122048,42.27861530316062,19.73371065187996,45.69452505958219,7.26,131;150;154"


def get_locations():
    response = requests.get(URL, timeout=100).json()
    return "id", [i["geometry"] for i in response["data"]["features"]]
