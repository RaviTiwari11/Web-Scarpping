from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent
LOADER_TYPE = "S3"
S3_BUCKET = "dzone-data"
S3_DIR = "us-download-tolls"
MODE = "DOWNLOAD"
# config.p


def set_config_variable(value):
    global MODE
    MODE = value


def get_config_variable():
    return MODE
