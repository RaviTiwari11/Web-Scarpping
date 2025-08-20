import numpy as np
import requests
from fake_useragent import UserAgent

from .loggers import get_logger

logger = get_logger()


def get_tranformer(transformer_params, output):
    """selecting transformer object based on the input"""
    transformer_type = transformer_params["type"]
    kwargs = transformer_params.get("kwargs", {})
    if transformer_type == "soup":
        return SoupTransformer(output)
    if transformer_type == "dataframe":
        return DataFrameTransformer(output, kwargs.get("table_info"))
    if transformer_type == "pdf":
        return PdfTransformer(
            output, kwargs.get("verify", True), kwargs.get("proxy_server")
        )


class DataFrameTransformer:
    def __init__(self, df_list, table_info):
        logger.info("DataFrameTransformer initialized")
        self.df_list = df_list
        self.table_info = table_info

        logger.info(f"DF list: {len(self.df_list)}")
        logger.info(f"Table info: {self.table_info}")

    def transform_data(self):
        for i in self.df_list:
            levels = i.columns.nlevels
            if levels > 1:
                i.columns = ["_".join(col) for col in i.columns]
        df_lookup_dict = self.table_info
        self.df_list = [i.replace(np.nan, "NA") for i in self.df_list]
        if df_lookup_dict:
            filtered_df_dict = {
                k: self.df_list[v].to_dict(orient="records")
                for k, v in df_lookup_dict.items()
            }
        else:
            filtered_df_dict = {
                f"table_{i}": self.df_list[i].to_dict(orient="records")
                for i in range(len(self.df_list))
            }
        return filtered_df_dict


class PdfTransformer:
    def __init__(self, pdf_url, verify, proxy_server):
        logger.info("PdfTransformer initialized")
        self.pdf_url = pdf_url
        self.verify = verify
        self.proxy_server = proxy_server

        logger.info(f"PDF URL: {self.pdf_url}")
        logger.info(f"Verify SSL: {self.verify}")
        logger.info(f"Proxy: {self.proxy_server}")

    def transform_data(self):
        proxies = (
            {"http": self.proxy_server, "https": self.proxy_server}
            if self.proxy_server
            else None
        )
        ua = UserAgent()
        headers = {"User-Agent": ua.random}
        response = requests.get(
            self.pdf_url,
            verify=self.verify,
            timeout=200,
            proxies=proxies,
            headers=headers,
        )
        logger.info(f"Response status code: {response.status_code}")
        response.raise_for_status()
        return {"data_url": self.pdf_url, "data_bytes": response.content}


class SoupTransformer:
    def __init__(self, output):
        logger.info("SoupTransformer initialized")
        self.output = output

    def transform_data(self):
        return self.output
