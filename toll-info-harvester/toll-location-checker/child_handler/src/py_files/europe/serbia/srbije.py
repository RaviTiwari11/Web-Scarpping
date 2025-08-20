import requests

URL = "https://www.putevi-srbije.rs/index.php?option=com_ajax&plugin=istorelocator&tmpl=component&format=json&showDirections=primary&lat=0&lng=0&maxdistance=&limit=100&source=csv&file=naplatne-stanice.csv&category="


def get_locations():
    response = requests.get(URL, timeout=100).json()
    return "id", response["data"][0]["locations"]
