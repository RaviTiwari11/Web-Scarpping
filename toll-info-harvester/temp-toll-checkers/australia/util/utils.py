from config import WEBHOOK
from httplib2 import Http
from json import dumps,loads
import os, glob
from base64 import b64decode
from datetime import datetime
import pytz

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError




def notify_in_google_space(message: dict) -> None:
    """
    Sends a message to a Google Space webhook for notification.

    Args:
        message (dict): The message to be sent. It should be a dictionary containing the necessary fields for the Google Space webhook.

    Returns:
        None
    """

    webhook_url: str = WEBHOOK["URL"]
    http_obj = Http()
    message_headers: dict = {'Content-Type': 'application/json; charset=UTF-8'}
    http_obj.request(uri=webhook_url, 
                     method='POST', 
                     headers=message_headers, 
                     body=dumps(message))
    # print(f'dummy-notify-to-workspace: {message}')
    

def clean_folder(folder_path):
    # Check if the folder exists
    if not os.path.exists(folder_path):
        message = {
            "text": "Folder does not exist."
        }
        notify_in_google_space(message)
        return

    # Get a list of all files in the folder
    files = glob.glob(os.path.join(folder_path, '*.csv'))

    # Check the total number of files
    total_files = len(files)
    message = {
        "text": f"Total number of files: {total_files}"
    }
    notify_in_google_space(message)

    if total_files <= 7:
        message = {
            "text": "No need to delete files; there are 7 or fewer files in the folder."
        }
        notify_in_google_space(message)
        return

    # Sort files by modified date (most recent first)
    files.sort(key=lambda x: os.path.getmtime(x), reverse=True)

    # Keep the 7 latest files and delete the others
    files_to_keep = files[:7]
    files_to_delete = files[7:]

    for file_to_delete in files_to_delete:
        try:
            os.remove(file_to_delete)
            message = {
                "text": f"Deleted: {file_to_delete}"
            }
            notify_in_google_space(message)
        except Exception as e:
            message = {
                "text": f"Error deleting {file_to_delete}: {str(e)}"
            }
            notify_in_google_space(message)
            
def date_time():
    timezone_ist = pytz.timezone('Asia/Kolkata')

    # Get the current time in IST
    now_ist = datetime.now(timezone_ist)

    return {
        "date": str(now_ist.date()),
        "time": str(now_ist.strftime('%H:%M:%S'))
    }
            
def post_log(message):
    """
    Posts a log message to a Google Spreadsheet.
    Args:
        message (dict): A dictionary containing the log message details. It should have the following keys:
            - 'Country' (str): The country of the log message.
            - 'Location' (str): The location of the log message.
            - 'task_name' (str, optional): The name of the task. Defaults to an empty string.
            - 'new-file' (str, optional): The name of the new file. Defaults to an empty string.
            - 'old-file' (str, optional): The name of the old file. Defaults to an empty string.
            - 'url' (str, optional): The URL associated with the log message. Defaults to an empty string.
            - 'Error' (str, optional): The error message. Defaults to an empty string.
            - 'Status' (str, optional): The status of the log message. Defaults to an empty string.
    """

    
    time_meta = date_time()
    date = time_meta['date']
    time = time_meta['time']
    country = message['Country']
    state = message['Location']
    action = message.get('task_name','')
    new_file = message.get('new-file','')
    old_file = message.get('old-file','')
    url= message.get('url','')
    Error = message.get('Error','')
    Status = message.get('Status','')
    
  # Pass: spreadsheet_id,  range_name, value_input_option and  _values
    # URL : https://docs.google.com/spreadsheets/d/1tyPATKbK5fdAzKy_rrWz6Y25kBDxAYJCyf9OOyLcDQs/edit#gid=0
    insert_values_below_header(
        "1tyPATKbK5fdAzKy_rrWz6Y25kBDxAYJCyf9OOyLcDQs",
        "Sheet1",
        "USER_ENTERED",
        [[date,time,country,state,action,url,new_file,old_file,Status,Error]],
    ) 
        

def append_values(spreadsheet_id, range_name, value_input_option, values):
    """
    Update values in a specified range of a Google Sheet.

    Args:
        spreadsheet_id (str): The ID of the Google Sheet.
        range_name (str): The range in the Google Sheet where the values will be appended.
        value_input_option (str): The value input option.
        values (list): The values to be appended.

    Returns:
        dict or HttpError: The result of the append operation or an error if one occurred.
    """

    # Path to your service account key file
    SERVICE_ACCOUNT_FILE = './australia-logger-974203bb7cda.json'

    # Define the required scope
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

    GSHEET_CREDS = os.environ.get('GSHEET_CREDS_AUS')

    # Load the service account credentials
    try:
        # Load the service account credentials
        # cat pythongsheetsintegration-ac1f9fc539c0.json | base64
        # cat australia-logger-974203bb7cda.json | base64
        
# 
        credentials_data = loads(b64decode(GSHEET_CREDS).decode("utf-8"))
        credentials = Credentials.from_service_account_info(credentials_data, scopes=SCOPES)

        # creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
        service = build("sheets", "v4", credentials=credentials)
        
        # Get the last ID used in the first column (assuming IDs are stored in column A)
        result = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range='A:A',  # Adjust the range accordingly if your ID column is different
            majorDimension='COLUMNS'
        ).execute()
        
        # Get all the values in the ID column
        ids = result.get('values', [[]])[0] 
        
        if len(ids) <= 1:
            new_id = 0
        else:
            # Find the last used ID, default to 0 if none
            last_id = max([int(x) for x in ids if x.isdigit()]) if ids else 0 
            # Increment the last ID for the new row
            new_id = last_id + 1
    
        # Prepend the new ID to each row of values to append
        values_to_append = [[new_id] + row for row in values]

        # Append the values with the new ID
        body = {"values": values_to_append}
        append_result = service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption=value_input_option,
            body=body,
        ).execute()
        
        # Get the number of cells appended
        updatedCells = append_result.get('updates', {}).get('updatedCells', 'No cells updated')
        print(f"{updatedCells} cells appended.")
        return append_result

    except HttpError as error:
        # Print the error message if an error occurred
        print(f"ERROR: An error occurred: {error}")
        return error

def insert_values_below_header(spreadsheet_id, range_name, value_input_option, values):
    """
    Inserts values below the header of a Google Sheet.
    Args:
        spreadsheet_id (str): The ID of the Google Sheet.
        range_name (str): The range in the Google Sheet where the values will be inserted.
        value_input_option (str): The value input option.
        values (list): The values to be inserted.
    Returns:
        dict or None: The result of the insert operation or None if an error occurred.
    Raises:
        Exception: If an error occurs during the insertion process.
    """

    SERVICE_ACCOUNT_FILE = './australia-logger-974203bb7cda.json'
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
    GSHEET_CREDS = os.environ.get('GSHEET_CREDS_AUS')

    try:

        credentials_data = loads(b64decode(GSHEET_CREDS).decode("utf-8"))
        credentials = Credentials.from_service_account_info(credentials_data, scopes=SCOPES)

        # creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
        service = build("sheets", "v4", credentials=credentials)

        # creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
        # service = build("sheets", "v4", credentials=creds)

        current_id_result = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range='A2',
        ).execute()

        current_id = int(current_id_result.get('values', [[0]])[0][0])  # Default to 0 if not found
        new_id = current_id + 1  

        values_to_insert = [[new_id] + row for row in values]

        body = {"requests": [
            {"insertRange": {
                "range": {
                    "sheetId": 0,  
                    "startRowIndex": 1,
                    "endRowIndex": 2
                },
                "shiftDimension": "ROWS"
            }},
            {"updateCells": {
                "rows": [{"values": [{"userEnteredValue": {"numberValue" if isinstance(val, int) else "stringValue": val}} for val in row]} for row in values_to_insert],
                "fields": "userEnteredValue",
                "start": {"sheetId": 0, "rowIndex": 1, "columnIndex": 0}
            }}
        ]}
        request = service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body=body).execute()

        print(f"Data inserted below the header with new ID: {new_id}")
        return request
    except Exception as e:
        print(f"An error occurred: {e}")
        return None
