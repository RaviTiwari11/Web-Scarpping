# Toll Configuration YAML Documentation

## File Structure
The configuration is a list of dictionaries, where each dictionary represents a specific toll road.

## Meta Parameters

### `id` (Integer)
- **Description**: Unique identifier for each toll road entry
- **Data Type**: Integer
- **Example**: 1, 2, 3, etc.

### `country` (String)
- **Description**: Country where the toll road is located
- **Data Type**: String

### `state` (String) (Optional)
- **Description**: First level division of a country
- **Data Type**: String
- **Example**: "Alabama", "California", "Texas", etc.

### `road_name` (String)
- **Description**: Name of the specific road, bridge, or highway
- **Data Type**: String

## URL Parameters (`url_params`)

### `url` (String)
- **Description**: Web URL for retrieving toll rate information
- **Data Type**: String

### `request_type` (String)
- **Description**: HTTP method for retrieving data
- **Data Type**: String
- **Accepted Values**: "GET"

### Optional `kwargs` (Dictionary)
Additional configuration for URL request:
- `proxy` (Boolean): Use proxy server
- `verify` (Boolean): SSL certificate verification
- `selenium` (Boolean): Use Selenium for web scraping
- `wait_element_xpath` (String): XPath for waiting element in Selenium
- `use_cloudscraper` (Boolean): Use CloudScraper for bypassing protections

## Extractor Parameters (`extractor_params`)

### `type` (String)
- **Description**: Type of data extraction method
- **Data Type**: String
- **Accepted Values**: 
  - "dataframe": Extract tabular data
  - "soup": Extract using BeautifulSoup
  - "pdf": Extract from PDF
  - "image": Extract from image
  - "soup": Extract using BeautifulSoup

### Optional `kwargs` (Dictionary)
Extraction-specific parameters:
- `xpath` (String): XML/HTML path for extraction
- `table_info` (Dictionary): Specific table or data location
- `attrs` (String): HTML attribute to extract
- `slug` (String): Base URL for relative links

## Transformer Parameters (`transformer_params`)

### `type` (String)
- **Description**: Type of data transformation
- **Data Type**: String
- **Accepted Values**: Matches extractor type

### Optional `kwargs` (Dictionary)
Transformation-specific parameters:
- `table_info` (Dictionary): Mapping of data tables or specific rows/columns
- `verify` (Boolean): Additional verification flag
- Other transformation-specific configurations

## Loader Parameters (`loader_params`)

### `type` (String)
- **Description**: Format for storing extracted data
- **Data Type**: String
- **Accepted Values**: 
  - "json": JSON format
  - "pdf": PDF format
  - "image": Image format

### `ext` (String)
- **Description**: File extension for saved data
- **Data Type**: String
- **Accepted Values**: 
  - "json"
  - "pdf"
  - "jpg"
  - "png"