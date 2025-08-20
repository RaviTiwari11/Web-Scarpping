import requests

URL = "https://www.ysskoprusuveotoyolu.com.tr/tr/GirisListesiv2?dil=tr"


def get_locations():
    response = requests.get(URL, timeout=100).json()
    return "id", response
