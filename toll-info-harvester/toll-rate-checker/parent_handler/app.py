import json
from datetime import datetime

import boto3
import yaml
from croniter import croniter

from loggers import event_country_var, event_id_var, event_region_var, get_logger

logger = get_logger()


def check_cron(event_datetime, cron_string):
    logger.info(f"Cron string: {cron_string}")
    cron = croniter(cron_string)
    return event_datetime.time() == cron.get_next(datetime).time()


def get_config(event):
    with open("config.yml", "r", encoding="utf-8") as file:
        config_data = yaml.safe_load(file)
    if event.get("config_region"):
        return event["config_region"], config_data[event["config_region"]]

    event_time = event["time"]
    logger.info(f"Event time: {event_time}")
    event_datetime = datetime.strptime(event_time, "%Y-%m-%dT%H:%M:%SZ")
    logger.info(f"Event datetime: {event_datetime}")

    for key, value in config_data.items():
        if check_cron(event_datetime, value["cron_string"]):
            return key, value
    return "us_canada", config_data["us_canada"]


def parent_handler(event, context):
    logger.info("Parent lambda triggered")
    logger.info(f"Event passed: {event}")

    aws_lambda = boto3.client("lambda")

    region, config_dict = get_config(event)
    event_region_var.set(region)
    logger.info(f"Working on {region}")

    with open(config_dict["config_path"], "r", encoding="utf-8") as file:
        config_data = yaml.safe_load(file)

    for val_dict in config_data:
        event_dict = {
            "region": region,
            "config_dict": config_dict,
            "val_dict": val_dict,
        }

        event_id_var.set(val_dict["id"])
        event_country_var.set(val_dict["country"])
        logger.info(f"Triggering child lambda for id - {val_dict['id']}")

        try:
            message_body = json.dumps(event_dict)
            aws_lambda.invoke(
                FunctionName="toll-rate-checker-child",
                InvocationType="Event",
                Payload=message_body,
            )
            logger.info(f"Child lambda triggered for id - {val_dict['id']}")

        except Exception as e:
            logger.error(e)
            continue
