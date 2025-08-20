from datetime import datetime

import requests

URL = "https://dibkunnskapapi.azure-api.net/api/bomstasjoner/GetBomstasjoner"


def tranform(response_json):
    for i in response_json:
        for j in i["Avgifter"]:
            if j["Rushstart"]:
                j["Rushstart"] = datetime.strptime(
                    j["Rushstart"], "%Y-%m-%dT%H:%M:%S"
                ).strftime("%H:%M:%S")
            if j["Rushstop"]:
                j["Rushstop"] = datetime.strptime(
                    j["Rushstop"], "%Y-%m-%dT%H:%M:%S"
                ).strftime("%H:%M:%S")

    for dictionary in response_json:
        navn = dictionary["Navn"]
        vegnr = dictionary["Vegnr"]
        dictionary["loc_id"] = f"{navn} {vegnr}"
    return response_json


def get_locations():
    headers = {
        "Ocp-Apim-Subscription-Key": "5896465cf03d4dd8ac065e1d2a6f2556",
    }

    response = requests.get(URL, headers=headers, timeout=100).json()
    result = tranform(response)
    return "loc_id", result
