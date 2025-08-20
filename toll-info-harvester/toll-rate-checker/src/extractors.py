import re

import lxml.html
import pandas as pd

from .loggers import get_logger

logger = get_logger()


def get_parsed_html(html_response):
    try:
        return lxml.html.fromstring(html_response)
    except (lxml.etree.ParserError, lxml.etree.XMLSyntaxError):
        logger.info("HTML response could not be parsed. Attempting to clean it.")
        html_response = re.sub(r"[^\x00-\x7F]+", "", html_response)
        html_response = re.sub(r"[\x00-\x1F\x7F]", "", html_response)
        try:
            return lxml.html.fromstring(html_response)
        except (lxml.etree.ParserError, lxml.etree.XMLSyntaxError):
            raise ValueError("HTML response could not be parsed")


class SoupExtractor:
    """Extractor class for finding text using bs4"""

    def __init__(self, html_response: str, xpath: str):
        logger.info("SoupExtractor initialized")
        self.html_response = html_response
        self.xpath = xpath

        logger.info(f"XPath: {self.xpath}")

    def clean_text(self, text):
        text = text.replace("\xa0", " ")  # replace non-breaking spaces
        text = re.sub(r"\s+", " ", text)  # collapse multiple spaces/newlines
        return text.strip()

    def extract_data(self):
        """Returns a list of all the text from the html_response"""
        dom = get_parsed_html(self.html_response)
        final_text = dom.xpath(self.xpath)
        logger.info(f"Elements: {final_text}")
        if not final_text:
            raise ValueError(
                f"No text found in the HTML response using the provided XPath. {self.xpath}"
            )
        text_list = [self.clean_text(ele.text_content()) for ele in final_text]

        return text_list


class DataFrameExtractor:
    """Extractor class for tables in html using pandas"""

    def __init__(self, html_response, html_engine):
        logger.info("DataFrameExtractor initialized")
        self.html_response = html_response
        self.html_engine = html_engine

        logger.info(f"HTML engine: {self.html_engine}")

    def extract_data(self):
        return pd.read_html(
            self.html_response,
            flavor=self.html_engine,
            na_values="NA",
            keep_default_na=False,
        )


class DataFrameListExtractor:
    """Extractor class for tables in html using pandas"""

    def __init__(self, html_response_list, table_info):
        logger.info("DataFrameListExtractor initialized")
        self.html_response = html_response_list
        self.table_list = list(table_info.values())

        logger.info(f"Table list: {self.table_list}")

    def extract_data(self):
        response = []
        for i in self.html_response:
            df_list = pd.read_html(i, na_values="NA", keep_default_na=False)
            # filtered_df = [df_list[i] for i in self.table_list]
            response.extend(df_list)
        return response


class PdfExtractor:
    def __init__(self, response, xpath, regex_pattern=None, slug=None):
        logger.info("PdfExtractor initialized")
        self.response = response
        self.xpath = xpath
        self.regex_pattern = regex_pattern
        self.slug = slug

        logger.info(f"XPath: {self.xpath}")
        logger.info(f"Regex pattern: {self.regex_pattern}")
        logger.info(f"Slug: {self.slug}")

    def extract_url_using_regex(self, pdf_url):
        match = re.search(self.regex_pattern, pdf_url)
        if match:
            return match.group(1)
        return pdf_url

    def extract_data(self):
        dom = get_parsed_html(self.response)
        final_text = dom.xpath(self.xpath)
        logger.info(f"Elements: {final_text}")
        if not final_text:
            raise ValueError(
                f"No text found in the HTML response using the provided XPath. {self.xpath}"
            )
        final_pdf_url = dom.xpath(self.xpath)[0].get("href")

        if self.regex_pattern:
            final_pdf_url = self.extract_url_using_regex(final_pdf_url)

        if self.slug:
            final_pdf_url = self.slug + final_pdf_url

        logger.info(f"PDF URL: {final_pdf_url}")
        return final_pdf_url


class ImageExtractor:
    def __init__(self, response, xpath, attrs, slug=None):
        logger.info("ImageExtractor initialized")
        self.response = response
        self.xpath = xpath
        self.attrs = attrs
        self.slug = slug

        logger.info(f"XPath: {self.xpath}")
        logger.info(f"Attrs: {self.attrs}")
        logger.info(f"Slug: {self.slug}")

    def extract_data(self):
        dom = get_parsed_html(self.response)
        final_text = dom.xpath(self.xpath)
        logger.info(f"Elements: {final_text}")
        if not final_text:
            raise ValueError(
                f"No text found in the HTML response using the provided XPath. {self.xpath}"
            )
        final_pdf_url = dom.xpath(self.xpath)[0].get(self.attrs)

        if self.slug:
            final_pdf_url = self.slug + final_pdf_url

        logger.info(f"Image URL: {final_pdf_url}")
        return final_pdf_url


def get_extractor(extractor_params, response):
    """selecting extractor object based on the input"""
    extractor_type = extractor_params["type"]
    kwargs = extractor_params.get("kwargs", {})

    if extractor_type == "soup":
        return SoupExtractor(response, kwargs["xpath"])
    if extractor_type == "dataframe":
        return DataFrameExtractor(response, kwargs.get("html_engine"))
    if extractor_type == "dataframe_list":
        return DataFrameListExtractor(response, kwargs["table_info"])
    if extractor_type == "pdf":
        return PdfExtractor(
            response, kwargs["xpath"], kwargs.get("regex_pattern"), kwargs.get("slug")
        )
    if extractor_type == "image":
        return ImageExtractor(
            response, kwargs["xpath"], kwargs.get("attrs", "src"), kwargs.get("slug")
        )
