import requests
from lxml import etree

URL = "https://www.vegamot.no/kart-1"
XPATH = '//ol[@id="Maps-2991-list"]/li[@data-lat and @data-lng]'


def transform(response_text):
    parser = etree.HTMLParser()
    tree = etree.fromstring(response_text, parser)
    toll_locations = []

    for li in tree.xpath(XPATH):
        name = li.get("data-title")
        lat = float(li.get("data-lat"))
        lon = float(li.get("data-lng"))
        toll_locations.append({"name": name, "lat": lat, "lon": lon})

    return toll_locations


def get_locations():
    response = requests.get(URL, timeout=100)
    response_json = transform(response.text)
    return "name", response_json
