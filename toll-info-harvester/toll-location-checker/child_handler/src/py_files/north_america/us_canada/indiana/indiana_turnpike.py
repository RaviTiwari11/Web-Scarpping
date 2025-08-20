import requests
from fake_useragent import UserAgent

URL = "https://www.indianatollroad.org/wp-admin/admin-ajax.php"


def get_locations():
    payload = {"action": "get_exits_json"}
    ua = UserAgent()
    headers = {
        "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
        "user-agent": ua.random,
    }

    response = requests.post(
        URL,
        headers=headers,
        data=payload,
        timeout=100,
    ).json()
    return "barrier_number", response
