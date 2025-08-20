import asyncio
import platform
from itertools import product
from pathlib import Path

import aiohttp
import cloudscraper
import requests
from fake_useragent import UserAgent
from playwright.sync_api import sync_playwright

from .loggers import get_logger

logger = get_logger()


class GetRequest:
    def __init__(self, url, proxy_server, **kwargs):
        self.url = url
        self.verify = kwargs.get("verify", True)
        self.proxy_server = proxy_server
        self.selenium = kwargs.get("selenium", False)
        self.wait_element_xpath = kwargs.get("wait_element_xpath", None)
        self.use_cloudscraper = kwargs.get("use_cloudscraper", False)

        logger.info(f"Initialized GetRequest with URL: {self.url}")
        logger.info(f"Verify SSL: {self.verify}")
        logger.info(f"Proxy: {self.proxy_server}")
        logger.info(f"Selenium mode: {self.selenium}")
        logger.info(f"Wait for XPath: {self.wait_element_xpath}")
        logger.info(f"Use cloudscraper: {self.use_cloudscraper}")

    def get_request_response(self):
        """Returns get response object"""
        logger.info("Using requests")

        ua = UserAgent()
        headers = {"User-Agent": ua.random}

        proxies = (
            {"http": self.proxy_server, "https": self.proxy_server}
            if self.proxy_server
            else None
        )

        response = requests.get(
            self.url,
            stream=True,
            headers=headers,
            verify=self.verify,
            proxies=proxies,
            timeout=200,
        )
        logger.info(f"Response status code: {response.status_code}")
        response.raise_for_status()
        return response.text

    def get_response_with_playwright(self):
        logger.info("Using playwright")

        # proxy = {"server": self.proxy_server} if self.proxy_server else None
        with sync_playwright() as p:
            browser = p.firefox.launch(headless=True)
            # browser = p.firefox.launch(headless=True, proxy=proxy)
            context = browser.new_context(ignore_https_errors=True)
            page = context.new_page()
            # page.set_default_timeout()
            page.goto(self.url)
            page.wait_for_load_state("domcontentloaded")
            if self.wait_element_xpath:
                page.wait_for_selector(self.wait_element_xpath)
            source = page.content()
            browser.close()
            return source

    def get_cloudscraper_response(self):
        logger.info("Using cloudscraper")

        ua = UserAgent()
        headers = {"User-Agent": ua.random}

        proxies = (
            {"http": self.proxy_server, "https": self.proxy_server}
            if self.proxy_server
            else None
        )
        scraper = cloudscraper.create_scraper()  # returns a CloudScraper instance
        response = scraper.get(self.url, headers=headers, proxies=proxies)
        logger.info(f"Response status code: {response.status_code}")
        response.raise_for_status()
        return response.text

    def get_response(self):
        if self.selenium:
            return self.get_response_with_playwright()
        if self.use_cloudscraper:
            return self.get_cloudscraper_response()
        return self.get_request_response()


class PostRequest:
    def __init__(self, url, proxy_server, **kwargs):
        self.url = url
        self.verify = kwargs.get("verify", True)
        self.proxy_server = proxy_server
        self.selenium = kwargs.get("selenium", False)
        self.wait_element_xpath = kwargs.get("wait_element_xpath", None)
        self.params = kwargs.get("post_request_params")

    def get_response(self):
        output = asyncio.run(make_post_requests(self.url, self.params))
        return output


async def get_post_request(url, params):
    """Returns True if the proxy is working, False otherwise"""
    try:
        # Send a request to a website using the proxy
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=params) as response:
                html = await response.text()
                await asyncio.sleep(2)
                return html
    except:
        return None, params


async def make_post_requests(url, param_list_dict):
    combination_list = [
        dict(zip(param_list_dict.keys(), v)) for v in product(*param_list_dict.values())
    ]

    tasks = [asyncio.create_task(get_post_request(url, i)) for i in combination_list]

    # wait for the first task to complete
    done, pending = await asyncio.wait(tasks)

    # get the result of the first completed task
    if pending:
        print("async couldn't get all the combinations")
    return [i.result() for i in done]


def get_url_response(url_params, proxy_server):
    request_type = url_params["request_type"]
    url = url_params["url"]
    kwargs = url_params.get("kwargs", {})
    if request_type == "GET":
        return GetRequest(url, proxy_server, **kwargs).get_response()
    if request_type == "POST":
        return PostRequest(url, proxy_server, **kwargs).get_response()


def get_geckodriver_path():
    os_system = platform.system().lower()
    dir_path = Path(__file__).parent

    if "darwin" in os_system:
        return dir_path / "geckodriver/mac/geckodriver"
    if "windows" in os_system:
        return dir_path / "geckodriver/windows/geckodriver.exe"
    if "linux" in os_system:
        return dir_path / "geckodriver/linux/geckodriver"
