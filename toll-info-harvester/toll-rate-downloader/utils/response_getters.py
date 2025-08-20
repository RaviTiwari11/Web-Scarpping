import requests
from playwright.sync_api import sync_playwright


def make_get_request(url, headers, verify=True, proxy_dict=None):
    """Returns get response object"""
    return requests.get(
        url,
        stream=True,
        headers=headers,
        verify=verify,
        proxies=proxy_dict,
        timeout=200,
    )


def make_playwright_get_request(url, verify=True, proxy_dict=None):
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True, proxy=proxy_dict)
        page = browser.new_page()
        page.goto(url)
        page.wait_for_load_state("domcontentloaded")
        source = page.content()
        browser.close()
        return source
