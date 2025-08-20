import json
import warnings

import requests
import yaml

from child_handler.src.etl_flow import etl

warnings.filterwarnings("ignore")

CONFIG_ID = 1
NOTIFY = False
DEBUG = True


def notify(message, url):
    headers = {"Content-Type": "application/json; charset=UTF-8"}
    requests.request(
        "POST",
        url,
        headers=headers,
        data=json.dumps({"text": message}),
        timeout=100,
    )


def get_config():
    with open("parent_handler/parent_config.yml", "r", encoding="utf-8") as file:
        parent_config_data = yaml.safe_load(file)
    with open("parent_handler/child_config.yml", "r", encoding="utf-8") as file:
        child_config_data = yaml.safe_load(file)
    for i in child_config_data:
        if i["id"] == CONFIG_ID:
            return i | parent_config_data.get(i["region"])


def main():
    event_dict = get_config()
    print(
        f"working on id - {event_dict['id']} -  {event_dict['country']} - {event_dict['script']}"
    )
    with open("test_sqs.json", "w", encoding="utf-8-sig") as file:
        json.dump(event_dict, file, indent=2)

    if DEBUG:
        etl(event_dict)
        return

    try:
        etl(event_dict)
    except Exception as e:
        print(e)
        message = f"Toll location check for the script - {event_dict['script']} failed.\nError is {e}\n"
        if NOTIFY:
            notify(message, event_dict["gchat_link"])


main()
