import requests
from fake_useragent import UserAgent

URL = "https://ftecloudprod01.com/tollPlazas"


def get_locations():
    ua = UserAgent()
    headers = {"User-Agent": ua.random}

    response = requests.get(
        URL,
        headers=headers,
        timeout=100,
    ).json()
    return "tollPlazaId", response["tollplazas"]
