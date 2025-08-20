import json
import warnings

import requests
import yaml

from child_handler.src.etl_flow import etl

warnings.filterwarnings("ignore")

CONFIG_ID = 49
NOTIFY = False
DEBUG = True


def notify(message):
    url = "https://chat.googleapis.com/v1/spaces/AAAA2GU9Vog/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=dLU8atc9kKKj5BI5v-phGPFT9Yg4vXv90_knputjJHo"
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    requests.request(
        "POST",
        url,
        headers=headers,
        data=json.dumps({"text": message}),
        timeout=100,
    )


def get_config():
    with open("parent_handler/config.yml", "r", encoding="utf-8") as file:
        config_data = yaml.safe_load(file)
    for i in config_data:
        if i["id"] == CONFIG_ID:
            return i


def main():
    event_dict = get_config()
    print(f"working on id - {event_dict['id']} - {event_dict['country']}")
    with open("test_sqs.json", "w", encoding="utf-8-sig") as file:
        json.dump(event_dict, file, indent=2)

    if DEBUG:
        etl(event_dict)
        return

    try:
        etl(event_dict)
    except Exception as e:
        print(e)
        message = f"OSM check for the country - {event_dict['country']} failed.\nError is {e}\n"
        if NOTIFY:
            notify(message)


main()
