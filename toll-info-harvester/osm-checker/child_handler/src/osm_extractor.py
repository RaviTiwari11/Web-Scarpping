import base64
import io
import json
import os
import re
import time
from datetime import datetime

import boto3
import fiona
import geopandas
import gspread
import numpy as np
import pandas as pd
import requests
from geopy.geocoders import Nominatim
from google.oauth2.service_account import Credentials
from pytz import timezone
from shapely import wkt
from shapely.geometry import Point

S3_BUCKET = "dzone-data"
S3_CLIENT = boto3.client("s3")
GSHEET_CREDS = os.environ.get("GSHEET_CREDS")

fiona.drvsupport.supported_drivers["kml"] = (
    "rw"  # enable KML support which is disabled by default
)
fiona.drvsupport.supported_drivers["KML"] = (
    "rw"  # enable KML support which is disabled by default
)


class OsmExtractor:
    def __init__(self, event_dict, osm_logger, osm_tags=None) -> None:
        """
        Initializes an instance of the class with the given event dictionary, OSM logger, and optional OSM tags.

        Args:
            event_dict (dict): A dictionary containing event information.
            osm_logger (logging.Logger): The logger object for OSM.
            osm_tags (dict, optional): A dictionary of OSM tags. Defaults to None.
        """
        self.event_dict = event_dict
        self.osm_logger = osm_logger
        self.folder_path = (
            f"{self.event_dict['s3_root']}/"
            f"{self.clean_s3_key(self.event_dict['country'])}"
        )
        if osm_tags:
            self.osm_tags = osm_tags
        else:
            self.osm_tags = {
                "highway": "toll_gantry",
                "barrier": "toll_booth",
                "toll": "yes",
            }
        self.osm_logger.info("Working on the country: %s", self.event_dict["country"])

    def dump_logs(self, status, markers=None, kml_url=None, error=None):
        scopes = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

        credentials_data = json.loads(base64.b64decode(GSHEET_CREDS).decode("utf-8"))
        credentials = Credentials.from_service_account_info(
            credentials_data, scopes=scopes
        )
        client = gspread.authorize(credentials)

        spreadsheet = client.open(self.event_dict["gsheet_title"])
        worksheet = spreadsheet.worksheet(self.event_dict["gsheet_name"])

        logs_data = [
            datetime.now(timezone("Asia/Kolkata")).strftime("%-m/%-d/%Y"),
            self.event_dict["id"],
            self.event_dict["region"],
            self.event_dict["country"],
            status,
            markers,
            kml_url,
            error,
        ]
        worksheet.insert_row(logs_data, 2)

    def create_s3_key(self, file_name, ext):
        """
        Creates a key for a file in the S3 bucket.

        Args:
            file_name (str): The name of the file.
            ext (str): The file extension.

        Returns:
            str: The S3 key for the file.

        Example:
            create_s3_key("data", "csv")
            # Returns: "folder_path/2022_01_01/data_2022_01_01.csv"
        """
        date_string = datetime.now(timezone("Asia/Kolkata")).strftime("%Y_%m_%d")
        return f"{self.folder_path}/{date_string}/{file_name}_{date_string}.{ext}"

    def notify(self, message):
        url = "https://chat.googleapis.com/v1/spaces/AAAA2GU9Vog/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=dLU8atc9kKKj5BI5v-phGPFT9Yg4vXv90_knputjJHo"
        headers = {"Content-Type": "application/json; charset=UTF-8"}
        requests.request(
            "POST",
            url,
            headers=headers,
            data=json.dumps({"text": message}),
            timeout=100,
        )

    def get_file_list(self) -> list:
        """
        Retrieves a list of file keys from the S3 bucket.

        Returns:
            list: A sorted list of file keys.
        """
        response = S3_CLIENT.list_objects(Bucket=S3_BUCKET, Prefix=self.folder_path)
        key_list = [
            obj["Key"]
            for obj in response.get("Contents", [])
            if "csv_data_" in obj["Key"]
        ]
        return sorted(key_list, reverse=True)

    def get_data_from_s3(self, key):
        """
        Retrieves data from an S3 bucket using the provided key.

        Args:
            key (str): The key of the file in the S3 bucket.

        Returns:
            pandas.DataFrame: The data read from the CSV file in the S3 bucket.

        Raises:
            Exception: If there is an error downloading the file from the S3 bucket.

        """
        data_buffer = io.BytesIO()
        S3_CLIENT.download_fileobj(S3_BUCKET, key, data_buffer)
        data_buffer.seek(0)
        return pd.read_csv(data_buffer, encoding="utf-8-sig")

    def upload_data_to_s3(self, data, filename, ext):
        """
        Uploads data to an S3 bucket.

        Args:
            data (pandas.DataFrame or geopandas.GeoDataFrame): The data to be uploaded.
            filename (str): The name of the file.
            ext (str): The file extension. Must be either "csv" or "kml".

        Raises:
            ValueError: If the file extension is not "csv" or "kml".

        This function uploads the given data to an S3 bucket. It first writes the data to a BytesIO buffer
        based on the file extension. If the file extension is "csv", it uses the pandas `to_csv` method to
        write the data to the buffer. If the file extension is "kml", it uses the geopandas `to_file` method
        to write the data to the buffer. The buffer is then uploaded to the S3 bucket using the `upload_fileobj`
        method of the S3 client. Finally, it logs a message indicating that the file has been created.

        Note:
            The function assumes that the S3 bucket and client have been properly configured and are accessible
            in the scope of the function.
        """
        data_buffer = io.BytesIO()
        if ext == "csv":
            data.to_csv(
                data_buffer, index=False, header=True, mode="w", encoding="utf-8-sig"
            )
        if ext == "kml":
            data.to_file(data_buffer, driver="KML")

        data_buffer.seek(0)
        key = self.create_s3_key(filename, ext)
        S3_CLIENT.upload_fileobj(data_buffer, S3_BUCKET, key)
        self.osm_logger.info("%s file is created", key.split("/")[-1])

    def get_area_id(self):
        """
        Retrieves the area ID based on the event dictionary.

        This function checks if the event dictionary contains the key "osm_query". If it does, it uses the Nominatim
        geocoding service to retrieve the location information based on the query. It then extracts the "osm_id" from
        the location's raw data and returns it.

        If the event dictionary does not contain the key "osm_query", it returns the value associated with the key
        "area_id" from the event dictionary.

        Returns:
            int or None: The area ID extracted from the location's raw data or the value associated with the key
            "area_id" from the event dictionary. Returns None if neither of the above conditions are met.
        """
        if self.event_dict.get("osm_query"):
            geolocator = Nominatim(user_agent="osm_checker")
            location = geolocator.geocode(self.event_dict["osm_query"])
            return location.raw.get("osm_id")

        return self.event_dict.get("area_id")

    def generate_overpass_query(self) -> str:
        """
        Generates an Overpass query string based on the given OSM tags.

        Returns:
            str: The generated Overpass query string.
        """
        area_id = self.get_area_id() + 3600000000
        area_string = f"area({area_id})->.searchArea"

        components = []
        for key, val in self.osm_tags.items():
            for i in ("node",):
                # for i in ("node", "way", "relation"):
                if isinstance(val, bool):
                    query_line = f"{i}['{key}'](area.searchArea);"
                else:
                    query_line = f"{i}['{key}'='{val}'](area.searchArea);"
                components.append(query_line)
        component_line = "".join(components)
        query_string = (
            f"[out:json][timeout:2000];{area_string};({component_line});out center;"
        )
        return query_string

    def send_request(self):
        """
        Sends a POST request to the Overpass API with the generated Overpass query and returns the response JSON.

        This function generates an Overpass query using the `generate_overpass_query` method and sends a POST request
        to the Overpass API with the generated query. It sets the necessary headers and includes the query in the
        request data. The function then retries the request up to 3 times with exponential backoff if a
        `requests.exceptions.RequestException` is raised. If the maximum number of retries is reached, an exception
        is raised with the error message from the server.

        Returns:
            dict: The JSON response from the Overpass API.

        Raises:
            Exception: If the maximum number of retries is reached and the data could not be fetched.

        """
        payload = self.generate_overpass_query()

        headers = requests.utils.default_headers()
        headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.80 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )

        url = "https://overpass-api.de/api/interpreter"
        data = {"data": payload}

        for i in range(2, 5):
            try:
                response = requests.post(
                    url,
                    data=data,
                    headers=headers,
                )
                self.osm_logger.debug("Query prepared is %s", response.request.body)
                response.raise_for_status
                return response.json()
            except requests.exceptions.RequestException as error:
                self.osm_logger.exception("Following error is received %s", error)
                self.osm_logger.info("Trying for the %d time", i)
                time.sleep(5 * (2**i))
                continue

        self.osm_logger.error("Max retries completed. Couldn't fetch the data")
        raise Exception(f"Error from the server is {error}")

    def extract_osm_data(self) -> list:
        """
        Extracts OSM data from the response received from the Overpass API.

        Returns:
            list: A list of dictionaries containing the extracted OSM data.
        """
        response = self.send_request()

        def fill_na(row):
            if np.isnan(row["lat"]) and np.isnan(row["lon"]):
                row["lat"] = row["center"]["lat"]
                row["lon"] = row["center"]["lon"]
            return row

        df = pd.DataFrame(response["elements"])
        if "center" in df.columns:
            df.loc[:, ["lat", "lon"]] = df[["lat", "lon", "center"]].apply(
                lambda x: fill_na(x), axis=1
            )
        csv_file_path = self.create_s3_key("csv_data", "csv")
        df["geometry"] = [Point(y, x) for x, y in zip(df.lat, df.lon)]
        df["barrier"] = df["tags"].apply(lambda x: x.get("barrier"))
        df["highway"] = df["tags"].apply(lambda x: x.get("highway"))
        df["name"] = df["tags"].apply(lambda x: x.get("name"))
        df["operator"] = df["tags"].apply(lambda x: x.get("operator"))
        df = df[["type", "id", "barrier", "name", "operator", "geometry"]]

        self.upload_data_to_s3(df, "csv_data", "csv")
        self.osm_logger.info(
            "completed extraction of osm data. %s is created",
            csv_file_path.split("/")[-1],
        )

    def convert_to_kml(self, is_gdf=None, gdf=None, file_name=None) -> None:
        """
        Converts the given GeoDataFrame to KML format and uploads it to S3.

        Args:
            is_gdf (bool, optional): Indicates whether the input is already a GeoDataFrame. Defaults to None.
            gdf (geopandas.GeoDataFrame, optional): The GeoDataFrame to be converted. Defaults to None.
            file_name (str, optional): The name of the file to be uploaded. If not provided, the default name "kml_data" will be used. Defaults to None.
        """
        csv_path = self.create_s3_key("csv_data", "csv")
        if not is_gdf:
            df = self.get_data_from_s3(csv_path)
            gdf = self.convert_df_to_gdf(df)
        if file_name:
            self.upload_data_to_s3(gdf, file_name, "kml")
        else:
            self.upload_data_to_s3(gdf, "kml_data", "kml")

    def compare_osm_data(self, compare_with_old=True) -> geopandas.GeoDataFrame:
        """
        Compare the OSM data between two CSV files and return the markers that have changed.

        Args:
            compare_with_old (bool, optional): Flag indicating whether to compare the new data with the old data or vice versa. Defaults to True.

        Returns:
            geopandas.GeoDataFrame: A GeoDataFrame containing the markers that have changed between the two files.
        """
        csv_list = self.get_file_list()

        self.osm_logger.info(
            "Comparing the files %s and %s",
            csv_list[0].split("/")[-1],
            csv_list[1].split("/")[-1],
        )
        # Projecting the data to mercator for adding buffer of 10m
        old_df = self.get_data_from_s3(csv_list[0])
        old_gdf = self.convert_df_to_gdf(old_df).to_crs(epsg=3395)

        new_df = self.get_data_from_s3(csv_list[1])
        new_gdf = self.convert_df_to_gdf(new_df).to_crs(epsg=3395)
        if not compare_with_old:
            old_gdf, new_gdf = new_gdf, old_gdf
        old_gdf["geometry"] = old_gdf.buffer(10).unary_union
        delta_markers = new_gdf[new_gdf.geometry.disjoint(old_gdf.geometry)]
        return delta_markers.to_crs(epsg=4326)

    def run(self) -> None:
        """
        Runs the whole process.
        """
        self.extract_osm_data()
        self.convert_to_kml()

        if len(self.get_file_list()) >= 2:
            old_delta_markers = self.compare_osm_data()
            new_delta_markers = self.compare_osm_data(False)
            if old_delta_markers.empty and new_delta_markers.empty:
                self.osm_logger.info("No markers changes observed in this download")
                message = f"Country: {self.event_dict['country']}\nNo markers changes observed"
                # self.notify(message)
                self.dump_logs(status="No change detected")

            if not old_delta_markers.empty:
                self.osm_logger.info(
                    "%d markers are present in old data but not in new data",
                    old_delta_markers.shape[0],
                )
                self.convert_to_kml(
                    is_gdf=True, gdf=old_delta_markers, file_name="old_delta_markers"
                )

                key = self.create_s3_key("old_delta_markers", "kml")
                cdn_url = f"https://d3vnvmso61o1d2.cloudfront.net/{key.replace('osm-checker-data/','')}"
                message = f"Country: {self.event_dict['country']}\n{old_delta_markers.shape[0]} markers deleted\n{cdn_url}"
                self.notify(message)
                self.dump_logs(
                    status="Change detected",
                    markers=f"{old_delta_markers.shape[0]} markers deleted",
                    kml_url=cdn_url,
                )

            if not new_delta_markers.empty:
                self.osm_logger.info(
                    "%d markers are present in new data but not in old data",
                    new_delta_markers.shape[0],
                )
                self.convert_to_kml(
                    is_gdf=True, gdf=new_delta_markers, file_name="new_delta_markers"
                )

                key = self.create_s3_key("new_delta_markers", "kml")
                cdn_url = f"https://d3vnvmso61o1d2.cloudfront.net/{key.replace('osm-checker-data/','')}"
                message = f"Country: {self.event_dict['country']}\n{new_delta_markers.shape[0]} markers added\n{cdn_url}"
                self.notify(message)
                self.dump_logs(
                    status="Change detected",
                    markers=f"{new_delta_markers.shape[0]} markers added",
                    kml_url=cdn_url,
                )
        else:
            self.osm_logger.info("Ran for this first time in this download")
            message = f"Country: {self.event_dict['country']}\nRan for the first time"
            self.notify(message)
            self.dump_logs(status="Ran for the first time")

    @staticmethod
    def convert_df_to_gdf(df) -> geopandas.GeoDataFrame:
        df["geometry"] = df["geometry"].apply(wkt.loads)
        gdf = geopandas.GeoDataFrame(df, crs="epsg:4326")
        return gdf

    @staticmethod
    def clean_s3_key(s3_key):
        cleaned_string = re.sub(r"[^a-zA-Z0-9 ]", " ", s3_key)
        cleaned_string = re.sub("\s+", " ", cleaned_string).strip()

        cleaned_string = re.sub("\s", "_", cleaned_string)
        cleaned_string = re.sub("-", "_", cleaned_string)

        return cleaned_string.lower()
