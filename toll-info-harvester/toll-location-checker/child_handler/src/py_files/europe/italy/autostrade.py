import requests

URL = "https://viabilita.autostrade.it/json/caselli.json?index=0.376065417096211"


def get_locations():
    response = requests.get(URL, timeout=100).json()
    return "c_pnt_dtx_pls", response["results"]
