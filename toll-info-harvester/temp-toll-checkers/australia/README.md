[![daily_run](https://github.com/mapup/australia-toll-checker/actions/workflows/daily_run.yml/badge.svg)](https://github.com/mapup/australia-toll-checker/actions/workflows/daily_run.yml)

# Toll data checker

We have two python scripts, one is designed to scrape toll rates data and the other is to scrape toll locations from different sources for three Australian cities: Brisbane, Melbourne, and Sydney. The scraped data is then processed and compared to identify any changes in toll rates and toll locations. The scripts are organized into tasks using Prefect, a workflow automation library, to ensure a systematic data processing pipeline.

## Prerequisites

Before using these scripts, make sure you have the following dependencies installed:

- Python 3.x
- Required Python packages: `csv`, `requests`, `beautifulsoup4`, `pandas`, `prefect`
- Create a configuration file named `config.py` containing the URL endpoints for toll rate data for each city (BRISBANE, MELBOURNE, SYDNEY).

## Workflow

The scripts follows the following workflow:

1. Fetch toll data for each city from the specified URLs.
2. Process the data by extracting relevant information and saving it in CSV files.
3. Compare the newly scraped data with the previous data to detect any changes in toll data.
4. Log the results of toll rates and toll locations in `rate-status.log` and `location-status.log` files respectively.

## Automated Daily Execution

These scripts are set up to run automatically every day at 9:00 AM IST using GitHub Actions. The automation ensures that toll data is regularly updated and monitored.

## Logging

These scripts uses a logging mechanism to record their activities. The log files, `rate-status.log`and `location-status.log`, contains information about when the script was executed, which data was fetched, and whether any changes were detected.

## Customization

You can customize the scripts to meet your specific needs. Here are a few ways you can do that:

- Modify the CSV file headers to include additional information if needed.
- Adjust the data processing logic within the `process_brisbane_toll_rates`, `process_melbourne_toll_rates`, and `process_sydney_toll_rates` tasks to match the structure of the data you are scraping.
- Customize the comparison logic in the `compare_toll_rates` task to identify changes that are relevant to your use case.

## Contributing

If you want to contribute to this project, feel free to create a pull request with your changes. We welcome contributions that improve the script's functionality, performance, or usability.
