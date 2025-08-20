"""Contains path and other API keys
"""

from pathlib import Path
import os

root_dir = Path(__file__).parent


brisbane_rate_url = "https://www.linkt.com.au/using-toll-roads/about-brisbane-toll-roads/toll-pricing/brisbane"
location_url = "https://www.linkt.com.au/using-toll-roads/about-brisbane-toll-roads/toll-pricing/brisbane"

BRISBANE = {
    "RATE_URL": brisbane_rate_url,
    "LOCATION_URL": location_url,
    "headers": {
        "authority": "www.linkt.com.au",
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "en-GB,en-US;q=0.9,en;q=0.8",
        "cache-control": "max-age=0",
        "cookie": '_ga=GA1.3.624433088.1693229245; _ga=GA1.4.624433088.1693229245; aam_uuid=28556042672246151473416704256007153242; _fbp=fb.2.1693229245416.2097375867; _hjSessionUser_606205=eyJpZCI6IjgxZGM3ZDA1LTA3OTctNWQ1MS1hODQ3LTVlY2ZkM2Q5ODFiMCIsImNyZWF0ZWQiOjE2OTMyMjkyNDUyOTgsImV4aXN0aW5nIjp0cnVlfQ==; aam_aa=aamaa%3D13696508; AAMC_tcl_0=REGION%7C9%7CAMSYNCSOP%7C%7CAMSYNCS%7C; affinity="6eb21862773b97b4"; visid_incap_1640685=ZSpb2IqTQc2aCQ3aRYmCrcqpymUAAAAAQUIPAAAAAABGEf0EcLJiTBqJVP7a3pBz; nlbi_1640685=s/XtXb8a0RpnfDxDYFPTLAAAAABWQPXBX1vBeIGVTAfVq/iS; at_check=true; _gid=GA1.3.993757800.1707780556; _gid=GA1.4.993757800.1707780556; s_cc=true; insidecurrentloggedin=false; AMCVS_7A0DBB1A56CC37127F000101%40AdobeOrg=1; AMCV_7A0DBB1A56CC37127F000101%40AdobeOrg=179643557%7CMCIDTS%7C19767%7CMCMID%7C28236236893638766753450936341359298034%7CMCAAMLH-1708410741%7C9%7CMCAAMB-1708410741%7CRKhpRz8krg2tLO6pguXWp5olkAcUniQYPHaMWWgdJ3xzPWQmdj0y%7CMCOPTOUT-1707813141s%7CNONE%7CMCAID%7CNONE%7CMCSYNCSOP%7C411-19605%7CvVersion%7C5.5.0; s_nr30=1707805941060-New; mbox=PC#688008d6398e401198d0230b10cb0f34.35_0#1771138730|session#5cb5dfc62843438fbeb8bf94f278776f#1707895790; _ga_BYJ5FPQRN7=GS1.3.1707893748.40.1.1707893929.38.0.0; _ga_BYJ5FPQRN7=GS1.4.1707893748.40.1.1707893929.38.0.0; inside-au9=85643177-eef0f19b288f7905d78ab07e2956b8eeda8c35e0559749afc11669189134c371-0-0; s_sq=transurban-website-prd%3D%2526c.%2526a.%2526activitymap.%2526page%253Dhttps%25253A%25252F%25252Fwww.linkt.com.au%25252Fusing-toll-roads%25252Ftoll-calculator%25252Fbrisbane%2526link%253DSelect%252520route%252520Brisbane%252520Toowoomba%252520Please%252520select%252520your%252520entry%252520and%252520exit%252520point%252520below%252520Where%252520are%252520you%252520entering%25253F%2525201.%252520Ipswich%252520Mwy%2525202.%252520Formatio%2526region%253Dmain%2526.activitymap%2526.a%2526.c%2526pid%253Dhttps%25253A%25252F%25252Fwww.linkt.com.au%25252Fusing-toll-roads%25252Ftoll-calculator%25252Fbrisbane%2526oid%253DfunctionJr%252528%252529%25257B%25257D%2526oidt%253D2%2526ot%253DDIV; incap_ses_1330_1640685=PMh0Rneluw4TMYs63xx1EmMPzWUAAAAAsmQzzMVeykE1EHVpWUKtwQ==; nlbi_1640685_2147483392=AFUSHy6Q6BpwDPavYFPTLAAAAADqNW9akkHDFDr92i9VwZCN; reese84=3:NTt04LFavTYJDesK37fUew==:R7zbI26Rj7t8bCjfco19lAqTKO8GHRPBR/+Z7aFaSNEsOFG/dkgmbZGzm3i+WQN17H0zb7JeI5uln7jyPvbEZGFyzK6+j/hNYaUZ24cQ6a1KhwixhTm/aIlhigPi3+2K8xUyMXV4YeyAVDKyjxucqQhwFvOU7niEBfZHaX+PbyPwccHj9/NmT6NXodxO3OgrltFMjBaADegsB6OC0TX70M41WaXc2CYHF3zYr/QMP9og5zER5ftWb/e92QA7UpU4Oz2+BWqnqHx5wHRTwwfSsSLWzfpV84cSmZCN1FKPcM88gFxuHEX97av2zOp69o32WE/l4J61QThNDVwb2IJzaeRQqvMx0oPfGcmnp/aK+dhCEfPYhbeSpqXRFt7OGffoQOoKzlmKH/DjT5drBzEDk8ZsHvyDxCUk0BkpT2Ps5Qc/6hgSBQEquytHZTH9VqCzOXmZpERi1VfTnj7A/vvhzw==:QpyY55VPB49H+WuD2VhMX/yANIOewqNvS9MW485Kqeg=; s_nr=1707939068549-Repeat; incap_ses_1330_1640685=ePQYBk+wCEuIZIw63xx1EpoUzWUAAAAAPgKxSzIAAVXbk7IhBg3diw==; nlbi_1640685=AgL+EEUCgFP5SqjyYFPTLAAAAAA6fe9G31kRPXjhL04lveBv; visid_incap_1640685=2ARbQj4ET/yzfdilyNyqLKMKzWUAAAAAQUIPAAAAAAAi6/0Lm/F3TqKWkHv17+9c; affinity="00fb45edbb402dbc"',
        "if-modified-since": "Wed, 14 Feb 2024 05:20:45 GMT",
        "if-none-match": 'W/"15b9a-61150ac447c25-gzip"',
        "sec-ch-ua": '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    },
}

sydney_input_path = root_dir / "sydney" / "test_cases" / "input"
sydney_output_path = root_dir / "sydney" / "test_cases" / "output"
sydney_url = "https://www.linkt.com.au/using-toll-roads/toll-calculator/sydney"
sydney_location_url = "https://rms-apps.cartodb.com/api/v2/sql?q=SELECT%20ID%2C%20REFERENCE%2C%20TOLLGATE_CODE%2C%20MOTORWAY%2C%20TOLL_TYPE%2C%20LATITUDE%2C%20LONGITUDE%20FROM%20tcm_toll_gantries%20ORDER%20BY%20REFERENCE&api_key=pJmMr2lVOZuUMLnPo2DuKw&format=json"
sydney_rate_url = (
    "https://www.nsw.gov.au/driving-boating-and-transport/tolling/toll-costs-by-road"
)

SYDNEY = {
    "URL": sydney_url,
    "INPUT_PATH": sydney_input_path,
    "OUTPUT_PATH": sydney_output_path,
    "RATE_URL": sydney_rate_url,
    "LOCATION_URL": sydney_location_url,
    "headers": {
        "authority": "rms-apps.cartodb.com",
        "accept": "application/json, text/javascript, */*; q=0.01",
        "accept-language": "en-US,en;q=0.9",
        "origin": "https://roads-waterways.transport.nsw.gov.au",
    },
}

melbourne_input_path = root_dir / "melbourne" / "test_cases" / "input"
melbourne_output_path = root_dir / "melbourne" / "test_cases" / "output"
melbourne_url = "https://www.linkt.com.au/using-toll-roads/toll-calculator/melbourne"
melbourne_location_url = (
    "https://www.linkt.com.au/using-toll-roads/toll-calculator/melbourne"
)
melbourne_rate_url = (
    "https://www.linkt.com.au/using-toll-roads/toll-calculator/melbourne"
)

MELBOURNE = {
    "URL": melbourne_url,
    "INPUT_PATH": melbourne_input_path,
    "OUTPUT_PATH": melbourne_output_path,
    "RATE_URL": melbourne_rate_url,
    "LOCATION_URL": melbourne_location_url,
    "headers": {
        "authority": "www.linkt.com.au",
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "en-GB,en-US;q=0.9,en;q=0.8",
        "cache-control": "max-age=0",
        "cookie": '_ga=GA1.3.624433088.1693229245; _ga=GA1.4.624433088.1693229245; aam_uuid=28556042672246151473416704256007153242; _fbp=fb.2.1693229245416.2097375867; _hjSessionUser_606205=eyJpZCI6IjgxZGM3ZDA1LTA3OTctNWQ1MS1hODQ3LTVlY2ZkM2Q5ODFiMCIsImNyZWF0ZWQiOjE2OTMyMjkyNDUyOTgsImV4aXN0aW5nIjp0cnVlfQ==; aam_aa=aamaa%3D13696508; AAMC_tcl_0=REGION%7C9%7CAMSYNCSOP%7C%7CAMSYNCS%7C; affinity="6eb21862773b97b4"; visid_incap_1640685=ZSpb2IqTQc2aCQ3aRYmCrcqpymUAAAAAQUIPAAAAAABGEf0EcLJiTBqJVP7a3pBz; nlbi_1640685=s/XtXb8a0RpnfDxDYFPTLAAAAABWQPXBX1vBeIGVTAfVq/iS; at_check=true; _gid=GA1.3.993757800.1707780556; _gid=GA1.4.993757800.1707780556; s_cc=true; insidecurrentloggedin=false; AMCVS_7A0DBB1A56CC37127F000101%40AdobeOrg=1; AMCV_7A0DBB1A56CC37127F000101%40AdobeOrg=179643557%7CMCIDTS%7C19767%7CMCMID%7C28236236893638766753450936341359298034%7CMCAAMLH-1708410741%7C9%7CMCAAMB-1708410741%7CRKhpRz8krg2tLO6pguXWp5olkAcUniQYPHaMWWgdJ3xzPWQmdj0y%7CMCOPTOUT-1707813141s%7CNONE%7CMCAID%7CNONE%7CMCSYNCSOP%7C411-19605%7CvVersion%7C5.5.0; s_nr30=1707805941060-New; mbox=PC#688008d6398e401198d0230b10cb0f34.35_0#1771138730|session#5cb5dfc62843438fbeb8bf94f278776f#1707895790; _ga_BYJ5FPQRN7=GS1.3.1707893748.40.1.1707893929.38.0.0; _ga_BYJ5FPQRN7=GS1.4.1707893748.40.1.1707893929.38.0.0; inside-au9=85643177-eef0f19b288f7905d78ab07e2956b8eeda8c35e0559749afc11669189134c371-0-0; s_sq=transurban-website-prd%3D%2526c.%2526a.%2526activitymap.%2526page%253Dhttps%25253A%25252F%25252Fwww.linkt.com.au%25252Fusing-toll-roads%25252Ftoll-calculator%25252Fbrisbane%2526link%253DSelect%252520route%252520Brisbane%252520Toowoomba%252520Please%252520select%252520your%252520entry%252520and%252520exit%252520point%252520below%252520Where%252520are%252520you%252520entering%25253F%2525201.%252520Ipswich%252520Mwy%2525202.%252520Formatio%2526region%253Dmain%2526.activitymap%2526.a%2526.c%2526pid%253Dhttps%25253A%25252F%25252Fwww.linkt.com.au%25252Fusing-toll-roads%25252Ftoll-calculator%25252Fbrisbane%2526oid%253DfunctionJr%252528%252529%25257B%25257D%2526oidt%253D2%2526ot%253DDIV; incap_ses_1330_1640685=PMh0Rneluw4TMYs63xx1EmMPzWUAAAAAsmQzzMVeykE1EHVpWUKtwQ==; nlbi_1640685_2147483392=AFUSHy6Q6BpwDPavYFPTLAAAAADqNW9akkHDFDr92i9VwZCN; reese84=3:NTt04LFavTYJDesK37fUew==:R7zbI26Rj7t8bCjfco19lAqTKO8GHRPBR/+Z7aFaSNEsOFG/dkgmbZGzm3i+WQN17H0zb7JeI5uln7jyPvbEZGFyzK6+j/hNYaUZ24cQ6a1KhwixhTm/aIlhigPi3+2K8xUyMXV4YeyAVDKyjxucqQhwFvOU7niEBfZHaX+PbyPwccHj9/NmT6NXodxO3OgrltFMjBaADegsB6OC0TX70M41WaXc2CYHF3zYr/QMP9og5zER5ftWb/e92QA7UpU4Oz2+BWqnqHx5wHRTwwfSsSLWzfpV84cSmZCN1FKPcM88gFxuHEX97av2zOp69o32WE/l4J61QThNDVwb2IJzaeRQqvMx0oPfGcmnp/aK+dhCEfPYhbeSpqXRFt7OGffoQOoKzlmKH/DjT5drBzEDk8ZsHvyDxCUk0BkpT2Ps5Qc/6hgSBQEquytHZTH9VqCzOXmZpERi1VfTnj7A/vvhzw==:QpyY55VPB49H+WuD2VhMX/yANIOewqNvS9MW485Kqeg=; s_nr=1707939068549-Repeat; incap_ses_1330_1640685=ePQYBk+wCEuIZIw63xx1EpoUzWUAAAAAPgKxSzIAAVXbk7IhBg3diw==; nlbi_1640685=AgL+EEUCgFP5SqjyYFPTLAAAAAA6fe9G31kRPXjhL04lveBv; visid_incap_1640685=2ARbQj4ET/yzfdilyNyqLKMKzWUAAAAAQUIPAAAAAAAi6/0Lm/F3TqKWkHv17+9c; affinity="00fb45edbb402dbc"',
        "if-modified-since": "Wed, 14 Feb 2024 05:20:45 GMT",
        "if-none-match": 'W/"15b9a-61150ac447c25-gzip"',
        "sec-ch-ua": '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    },
}

NEWZELAND = {
    "URL": "https://www.nzta.govt.nz/roads-and-rail/toll-roads/toll-road-information/tolls-and-fees/",
    "headers": {
        "Cookie": "incap_ses_739_508956=4JvuGXuWDGRivp/9l3RBCtRcDWYAAAAA8sfcrziIhHX3nCiQJ+LIiw==; visid_incap_508956=BVHqmwCEQKGV3DGxROUSGNRcDWYAAAAAQUIPAAAAAAC6eSupuD6d/vmarpCwk1ar"
    },
}

# test worspace hook - https://chat.googleapis.com/v1/spaces/AAAA8Z8xiL4/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=AeUBKfWaFygANSzlCKRZzAf6U48jiX7g8LFEOOFehmU
# Australia alerts workspace hook - https://chat.googleapis.com/v1/spaces/AAAAxTNLQCI/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=6tTd-7YUSafUzsvJVE8vLyZOUhS7sRcU3FurR3dZDuc

# webhook_url = 'https://chat.googleapis.com/v1/spaces/AAAA8Z8xiL4/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=AeUBKfWaFygANSzlCKRZzAf6U48jiX7g8LFEOOFehmU'
webhook_url = "https://chat.googleapis.com/v1/spaces/AAAAxTNLQCI/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=6tTd-7YUSafUzsvJVE8vLyZOUhS7sRcU3FurR3dZDuc"
# WEBHOOK_URL = "https://chat.googleapis.com/v1/spaces/AAAAxTNLQCI/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=6tTd-7YUSafUzsvJVE8vLyZOUhS7sRcU3FurR3dZDuc"
# webhook_url = os.getenv("WEBHOOK_URL", webhook_url)
WEBHOOK = {"URL": webhook_url}
