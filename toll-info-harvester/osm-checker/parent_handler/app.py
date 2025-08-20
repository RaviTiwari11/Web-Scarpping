import json

import boto3
import yaml


def parent_handler(event, context):
    print("inside main")
    aws_lambda = boto3.client("lambda")

    with open("config.yml", "r", encoding="utf-8") as file:
        config_data = yaml.safe_load(file)

    for val_dict in config_data:
        try:
            aws_lambda.invoke(
                FunctionName="osm-checker-child",
                InvocationType="Event",
                Payload=json.dumps(val_dict),
            )
            print(f"working on id - {val_dict['id']} - {val_dict['country']}")
            print("message sent")
        except Exception as e:
            print(e)
            continue
