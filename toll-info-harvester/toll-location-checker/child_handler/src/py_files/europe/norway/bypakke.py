import re

import requests

URL = "https://bypakkenedreglomma.no/map/google-map.js"


def transform(response_text):
    pattern = r'\[\{\s*lat:\s*([\d\.]+),\s*lng:\s*([\d\.]+)\s*\},\s*"(.+?)"\]'
    matches = re.findall(pattern, response_text, re.DOTALL)

    locations = []
    for match in matches:
        lat, lng, name = match
        location = {
            "coordinates": {"lat": float(lat), "lng": float(lng)},
            "name": name.strip(),
        }

        id_match = re.search(r"(\d+)\.\s*" + re.escape(name.strip()), response_text)
        if id_match:
            location["id"] = int(id_match.group(1))

        locations.append(location)

    return locations


def get_locations():
    response = requests.get(URL, timeout=100)
    response_json = transform(response.text)
    return "name", response_json
