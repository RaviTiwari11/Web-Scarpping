import json
import logging
import warnings

import yaml

from child_handler.app import child_handler
from src.loggers import get_logger

PARENT_CONFIG = "us_canada"
CHILD_CONFIG_ID_LIST = [7]


def get_config(child_config_id):
    with open("parent_handler/config.yml", "r", encoding="utf-8") as file:
        config_data = yaml.safe_load(file)
    config_dict = config_data[PARENT_CONFIG]
    with open(
        f"parent_handler/{config_dict['config_path']}", "r", encoding="utf-8"
    ) as file:
        config_data = yaml.safe_load(file)
    for i in config_data:
        if i["id"] == child_config_id:
            val_dict = i
            break
    return {
        "region": PARENT_CONFIG,
        "config_dict": config_dict,
        "val_dict": val_dict,
    }


def main():
    for child_config_id in CHILD_CONFIG_ID_LIST:
        event_dict = get_config(child_config_id)
        with open("test_sqs.json", "w", encoding="utf-8-sig") as file:
            json.dump(event_dict, file, indent=2)

        child_handler(event_dict, None)


warnings.filterwarnings("ignore")

logger = get_logger()
file_handler = logging.FileHandler("log.log", mode="w")
file_format = logging.Formatter(
    "%(asctime)s - [%(levelname)s] - [%(event_region)s|%(event_id)s|%(event_country)s] - (%(filename)s).%(funcName)s - %(message)s"
)
file_handler.setFormatter(file_format)
logger.addHandler(file_handler)
logger.setLevel(logging.INFO)

main()
