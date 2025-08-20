import json

import yaml

CONFIG_ID = 48


def get_config():
    with open("parent_handler/parent_config.yml", "r", encoding="utf-8") as file:
        parent_config_data = yaml.safe_load(file)
    with open("parent_handler/child_config.yml", "r", encoding="utf-8") as file:
        child_config_data = yaml.safe_load(file)
    for i in child_config_data:
        if i["id"] == CONFIG_ID:
            return i | parent_config_data.get(i["region"])


event_dict = get_config()
with open("test_sqs.json", "w", encoding="utf-8-sig") as file:
    json.dump(event_dict, file, indent=2)
