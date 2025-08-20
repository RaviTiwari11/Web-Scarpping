## Overview
- Toll Data Download provides a generic and flexible solution for efficiently downloading tolls data and locations from various websites.

- The project utilizes POST and GET requests to fetch data, including images, structured tables, toll calculators, and other relevant information.

- Downloaded data is stored in intermediate files, and IP rotation is implemented to overcome IP blocking issues on certain toll websites.

## Workflow
Toll Data Download follows a structured workflow comprising the following steps:

![Screenshot 2023-11-28 at 8 37 22 PM](https://github.com/mapup/dt-download-tolls/assets/136601419/6256db67-d5ff-4c43-b438-bff161cc9823)

### Data Retrieval
We will send HTTP POST or GET requests to relevant toll websites to extract data, which includes images, structured tables, and toll calculators. Will be working on the logic for getting the tags, XPATH using Requests, BeautifulSoup, Selenium.

### Handling IP Blocking
To circumvent IP blocking issues, we want to implement an IP rotation mechanism. If the primary IP gets blocked, an alternative IP will be used to ensure uninterrupted data retrieval.

### Data Storage
First we will get the list of origin-destination ID combinations, process and store them. Retrieve the IDs and send requests to API for all combination IDs. The downloaded data is temporarily stored in intermediate csv files in S3 for further processing and transformation. These files will serve as a backup in case of any issues during data processing.

### Data Processing and Transformation
The retrieved data will undergo various processing and transformation steps to convert it into a standardized format (OD matrix). Any inconsistencies or irregularities in the data can be addressed during this stage.


### Data Integrity Check
For files such as PDFs and images, an MD5/Hash checksum mechanism can be applied to verify data integrity. This ensures that the downloaded files are not corrupted during the download process.

### Detecting Data Changes
We plan to employ CSV-diff and JSON-diff techniques to identify changes in tabular and structured data, respectively. By comparing the current data with the previous instance, any modifications, additions, or deletions are recognized.

### Testing with Pytest
To ensure the correctness of various functions and components, we have to utilize Pytest, a popular testing framework in Python. Unit tests and integration tests implementation is vital to validate the functionality and performance of the code.

### Uploading to S3 Bucket
The processed and transformed data will be uploaded to an S3 bucket for secure and scalable storage. S3 provides a reliable storage solution for large volumes of data.

### Automating and Orchestration with Prefect
The project employs Prefect, an open-source workflow automation and orchestration tool, to automate and manage the entire toll data download process. Prefect allows scheduling, monitoring, and logging of workflows, enabling seamless execution of tasks and data processing steps.

### Push Notifications
Upon completing the data processing and detecting changes, push notifications will be triggered to notify relevant stakeholders about any updates or modifications in the toll data.
