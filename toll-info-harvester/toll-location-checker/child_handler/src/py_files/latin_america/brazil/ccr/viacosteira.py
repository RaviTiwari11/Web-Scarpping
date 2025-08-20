import requests

URL = "https://rodovias.grupoccr.com.br/bin/tollMap/"


def get_locations():
    params = {"action": "tolls", "id": "viacosteira"}
    response = requests.get(URL, params=params, timeout=100).json()
    return None, response
