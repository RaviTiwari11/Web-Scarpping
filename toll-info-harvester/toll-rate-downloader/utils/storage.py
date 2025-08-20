import sys
from app.config import ROOT_DIR, S3_BUCKET, S3_DIR, LOADER_TYPE, get_config_variable

sys.path.append(str(ROOT_DIR))
from s3path import S3Path, Path
from datetime import datetime
import awswrangler as wr
from typing import Protocol
import pandas as pd
import app.config


class Storage(Protocol):
    def __init__(self):
        ...

    def get_recent_data(self):
        ...

    def get_csv_storage_path(self, file_name):
        ...

    def write_csv(self, df, file_name):
        ...

    def read_csv(self, file_name):
        ...


class S3Storage(Storage):
    def __init__(self, script_path):
        self.state_folder = script_path.parent.stem
        self.road_folder = script_path.stem
        self.storage_path = self.set_storage_path()

    def set_storage_path(self):
        if get_config_variable() == "CHECK":
            return S3Path(
                f"/{S3_BUCKET}/{S3_DIR}/{self.state_folder}/{self.road_folder}/check_data"
            )
        return S3Path(
            f"/{S3_BUCKET}/{S3_DIR}/{self.state_folder}/{self.road_folder}/toll_data"
        )

    def update_storage_path(self):
        self.storage_path = self.set_storage_path()

    def get_csv_storage_path(self, file_name):
        date_string = datetime.now().strftime("%Y_%m_%d")
        return (self.storage_path / date_string / file_name).as_uri()

    def get_folder_list(self):
        return sorted(
            [x for x in self.storage_path.iterdir() if x.is_dir()], reverse=True
        )

    def get_silver_data_file_list(self, s3_dir_path):
        return sorted(
            [x for x in s3_dir_path.iterdir() if "silver" in str(x)], reverse=True
        )

    def read_silver_data(self, csv_file_list):
        return wr.s3.read_csv(path=[i.as_uri() for i in csv_file_list])

    def get_recent_data(self):
        if self.get_folder_list():
            csv_file_list = self.get_silver_data_file_list(self.get_folder_list()[0])
            return self.read_silver_data(csv_file_list)
        return None

    def write_csv(self, df, file_name):
        wr.s3.to_csv(df, self.get_csv_storage_path(file_name), index=False)

    def read_csv(self, file_name):
        return wr.s3.read_csv(file_name)


class LocalStorage(Storage):
    def __init__(self, script_path):
        self.state_folder = script_path.parent.stem
        self.road_folder = script_path.stem
        self.storage_path = self.set_storage_path()
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def set_storage_path(self):
        if get_config_variable() == "CHECK":
            return (
                ROOT_DIR / "data" / self.state_folder / self.road_folder / "check_data"
            )
        return ROOT_DIR / "data" / self.state_folder / self.road_folder / "toll_data"

    def update_storage_path(self):
        self.storage_path = self.set_storage_path()

    def get_csv_storage_path(self, file_name):
        date_string = datetime.now().strftime("%Y_%m_%d")
        dir_path = self.storage_path / date_string
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path / file_name

    def get_folder_list(self):
        return sorted(
            [x for x in self.storage_path.iterdir() if x.is_dir()], reverse=True
        )

    def get_silver_data_file_list(self, dir_path):
        return sorted(
            [x for x in dir_path.iterdir() if "silver" in str(x)], reverse=True
        )

    def read_silver_data(self, file_list):
        return pd.concat([pd.read_csv(x) for x in file_list])

    def get_recent_data(self):
        if self.get_folder_list():
            csv_file_list = self.get_silver_data_file_list(self.get_folder_list()[0])
            return self.read_silver_data(csv_file_list)
        return None

    def write_csv(self, df, file_name):
        df.to_csv(self.get_csv_storage_path(file_name), index=False)

    def read_csv(self, file_name):
        return pd.read_csv(file_name)


def get_storage(script_path: Path) -> Storage:
    storage_lookup = {"S3": S3Storage, "LOCAL": LocalStorage}
    print(get_config_variable())
    return storage_lookup[LOADER_TYPE](script_path)
