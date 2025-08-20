import json
import re
from time import sleep

import requests

URL = "https://www.ksturnpike.com/js/app.446bfdc6.js"
PROXIES = {
    "http": "http://lapjokcw-US-rotate:4g0gx9z364al@p.webshare.io:80/",
    "https": "http://lapjokcw-US-rotate:4g0gx9z364al@p.webshare.io:80/",
}
RETRIES = 3
DELAY = 30


def transform(response_text):
    pattern = r"var rr=(\[.*?\]),lr"
    match = re.search(pattern, response_text, re.DOTALL)

    extracted_json = match.group(1)

    corrected_input = extracted_json.replace("[{", "[{").replace("}]", "}]")
    corrected_input = corrected_input.replace("&#8209;", "-")

    corrected_input = (
        corrected_input.replace("group:", '"group":')
        .replace(",type:", ',"type":')
        .replace(",title:", ',"title":')
        .replace(",toll_id:", ',"toll_id":')
        .replace(",value:", ',"value":')
        .replace(",milepost:", ',"milepost":')
        .replace(",parking:", ',"parking":')
        .replace(",position:", ',"position":')
        .replace(",tornadoShelter:", ',"tornadoShelter":')
        .replace(",camera:", ',"camera":')
        .replace("lat:", '"lat":')
        .replace("lng:", '"lng":')
        .replace("parkingComm:", '"parkingComm":')
        .replace("parkingOther:", '"parkingOther":')
        .replace("parkingCommOutside", '"parkingCommOutside"')
    )

    corrected_input = re.sub(r'"group":\[[\s\S]*?\],?', '"group":"",', corrected_input)

    return json.loads(corrected_input)


def make_request():
    attempt = 0

    while attempt < RETRIES:
        try:
            print(f"Attempt {attempt} of {RETRIES}")
            response = requests.get(
                URL,
                proxies=PROXIES,
                timeout=100,
            )
            return response.text

        except Exception as e:
            print(e)
            attempt += 1

            if attempt < RETRIES:
                sleep(DELAY)
            else:
                print("Max retries exceeded, no more attempts.")
                raise Exception("Max retries exceeded with no successful response.")
    return None


def get_locations():
    response_text = make_request()
    response_json = transform(response_text)

    return "milepost", response_json
