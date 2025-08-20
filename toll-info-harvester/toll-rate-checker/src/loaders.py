import io
import json
from urllib.parse import quote

from .loggers import get_logger

logger = get_logger()


def get_loader(loader_type, data, s3_client, s3_bucket, key):
    """selecting transformer object based on the input"""
    if loader_type in ["dataframe", "json", "soup"]:
        return JsonLoader(data, s3_client, s3_bucket, key)
    if loader_type in ["pdf", "image"]:
        return BytesLoader(data, s3_client, s3_bucket, key)


class JsonLoader:
    def __init__(self, data, s3_client, s3_bucket, key):
        logger.info("JsonLoader initialized")
        self.data = data
        self.s3_client = s3_client
        self.key = f"{key}"
        self.s3_bucket = s3_bucket

        logger.info(f"Key: {self.key}")
        logger.info(f"S3 bucket: {self.s3_bucket}")

    def load_data(self):
        bytes_data = json.dumps(self.data, indent=2, sort_keys=True).encode("utf-8")
        self.s3_client.upload_fileobj(io.BytesIO(bytes_data), self.s3_bucket, self.key)


class BytesLoader:
    def __init__(self, data, s3_client, s3_bucket, key):
        logger.info("BytesLoader initialized")
        self.data = data
        self.s3_client = s3_client
        self.key = f"{key}"
        self.s3_bucket = s3_bucket

        logger.info(f"Key: {self.key}")
        logger.info(f"S3 bucket: {self.s3_bucket}")

    def load_data(self):
        pdf_bytes = self.data["data_bytes"]
        check_for_ascii = len(self.data["data_url"]) == len(
            self.data["data_url"].encode()
        )
        meta = {
            "Metadata": {
                "url": (
                    self.data["data_url"]
                    if check_for_ascii
                    else quote(self.data["data_url"], safe="/:.-")
                )
            }
        }

        self.s3_client.upload_fileobj(
            io.BytesIO(pdf_bytes), self.s3_bucket, self.key, ExtraArgs=meta
        )
