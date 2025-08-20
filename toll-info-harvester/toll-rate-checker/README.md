# Toll Rate Checker

A robust ETL (Extract, Transform, Load) system for monitoring and tracking toll rates across various countries. The system automatically scrapes toll rate information from various sources, detects changes, and maintains a historical record of toll rates.

## 🌟 Features

- Automated toll rate monitoring across multiple regions
- Support for various data extraction methods (HTML tables, PDFs, images)
- Change detection and notification system
- Historical data tracking
- Proxy support for reliable data collection
- Comprehensive logging and monitoring
- AWS Lambda-based serverless architecture

## 🏗️ Architecture

The system consists of three main components:

### 1. Parent Handler
- Manages the scheduling and orchestration of toll rate collection
- Triggers child handlers based on configured schedules
- Handles regional configuration management

### 2. Child Handler
- Performs the actual data collection for individual toll facilities
- Executes the ETL pipeline for each toll road/bridge
- Handles error recovery and retries

### 3. Log Handler
- Manages logging and monitoring
- Tracks execution status and results
- Maintains audit trails

## 📁 Project Structure

```
├── child_handler/          # Child Lambda function code
├── log_handler/           # Logging Lambda function code
├── parent_handler/        # Parent Lambda function code
│   └── region_configs/   # Regional configuration files
├── src/                  # Core ETL functionality
│   ├── extractors.py    # Data extraction modules
│   ├── transformers.py  # Data transformation modules
│   ├── loaders.py      # Data loading modules
│   └── etl_flow.py     # Main ETL pipeline
```

## 🔧 Configuration

The system uses YAML configuration files to define:
- Toll facility information
- Data extraction methods
- Transformation rules
- Loading specifications
- Schedule settings

Example configuration structure is available in `parent_handler/region_configs/`.

## 🚀 Deployment

The system is designed to run on AWS Lambda with the following requirements:

1. AWS Lambda functions
2. S3 bucket for data storage
3. CloudFront for data distribution
4. Google Sheets API for logging (optional)

### Prerequisites

- Python 3.8+
- AWS CLI
- Docker (for local development)
- Required Python packages (see requirements.txt)

### Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure AWS credentials:
```bash
aws configure
```

3. Deploy using SAM:
```bash
sam build
sam deploy
```

## 📊 Data Flow

1. Parent handler triggers based on configured schedules
2. Child handlers collect toll rate data from configured sources
3. Data is processed through the ETL pipeline:
   - Extraction from various sources (HTML, PDF, images)
   - Transformation into standardized format
   - Loading into S3 storage
4. Change detection system compares new data with historical records
5. Notifications are sent when changes are detected
6. Logs are maintained in Google Sheets for monitoring

## 🔍 Monitoring

The system provides multiple monitoring points:
- AWS CloudWatch logs
- Google Sheets logging
- Change detection notifications via Google Chat
- S3 data versioning
