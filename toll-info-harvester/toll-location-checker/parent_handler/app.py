import json

import boto3
import yaml


def parent_handler(event, context):
    print("inside main")
    aws_lambda = boto3.client("lambda")

    with open("parent_config.yml", "r", encoding="utf-8") as file:
        parent_config_data = yaml.safe_load(file)
    with open("child_config.yml", "r", encoding="utf-8") as file:
        child_config_data = yaml.safe_load(file)

    for child_config in child_config_data:
        parent_config = parent_config_data.get(child_config["region"])
        val_dict = child_config | parent_config

        try:
            aws_lambda.invoke(
                FunctionName="toll-location-checker-child",
                InvocationType="Event",
                Payload=json.dumps(val_dict),
            )
            print(
                f"working on id - {val_dict['id']} -  {val_dict['country']} - {val_dict['script']}"
            )
            print("message sent")
        except Exception as e:
            print(e)
            continue
