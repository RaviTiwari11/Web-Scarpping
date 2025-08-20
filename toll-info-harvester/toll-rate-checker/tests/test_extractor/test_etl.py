import pytest

from src.extractors import (
    DataFrameExtractor,
    DataFrameListExtractor,
    ImageExtractor,
    PdfExtractor,
    SoupExtractor,
    get_extractor,
)


@pytest.fixture
def html_response():
    return "<html><body><p>Hello, world!</p></body></html>"


@pytest.fixture
def table_html_response():
    return "<table><tr><td>1</td><td>2</td></tr><tr><td>3</td><td>4</td></tr></table>"


@pytest.fixture
def table_html_response_list():
    return [
        "<table><tr><td>1</td><td>2</td></tr><tr><td>3</td><td>4</td></tr></table>",
        "<table><tr><td>5</td><td>6</td></tr><tr><td>7</td><td>8</td></tr></table>",
    ]


@pytest.fixture
def pdf_response():
    return "<html><body><a href='https://example.com/example.pdf'>Example PDF</a></body></html>"


@pytest.fixture
def image_response():
    return "<html><body><img src='https://example.com/example.jpg'></body></html>"


def test_soup_extractor(html_response):
    extractor_params = {"type": "soup", "kwargs": {"xpath": "//p"}}
    extractor = get_extractor(extractor_params, html_response)
    assert isinstance(extractor, SoupExtractor)
    assert extractor.extract_data() == "Hello, world!"


def test_dataframe_extractor(table_html_response):
    extractor_params = {"type": "dataframe"}
    extractor = get_extractor(extractor_params, table_html_response)
    assert isinstance(extractor, DataFrameExtractor)
    assert extractor.extract_data() == [[1, 2], [3, 4]]


def test_dataframe_list_extractor(table_html_response_list):
    extractor_params = {
        "type": "dataframe_list",
        "kwargs": {"table_info": {"table1": 0, "table2": 1}},
    }
    extractor = get_extractor(extractor_params, table_html_response_list)
    assert isinstance(extractor, DataFrameListExtractor)
    assert extractor.extract_data() == [[[1, 2], [3, 4]], [[5, 6], [7, 8]]]


def test_pdf_extractor(pdf_response):
    extractor_params = {
        "type": "pdf",
        "kwargs": {"xpath": "//a", "slug": "https://example.com.pdf"},
    }
    extractor = get_extractor(extractor_params, pdf_response)
    assert isinstance(extractor, PdfExtractor)
    assert extractor.extract_data() == "https://example.com/example.pdf"


def test_image_extractor(image_response):
    extractor_params = {
        "type": "image",
        "kwargs": {"xpath": "//img", "slug": "https://example.com/"},
    }
    extractor = get_extractor(extractor_params, image_response)
    assert isinstance(extractor, ImageExtractor)
    assert extractor.extract_data() == "https://example.com/example.jpg"
