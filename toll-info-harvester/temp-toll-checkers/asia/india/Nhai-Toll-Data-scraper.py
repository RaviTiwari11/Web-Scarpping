##### Created by Saransh Jain ######
##### Fixed by Ravi for getting exact vehicles type rate in the output ######
import csv
from datetime import datetime
from time import sleep

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

output_file_name = r'data-asia/india/02-toll-data/NHAI/01-Scripts-for-NHAI/NHAI-data-scraped-files/NHAI-data-' + datetime.today().strftime('%Y-%m-%d') + '.csv'

def fetching_ids():
    ''' Fetching number of ids in the NHAI data '''
    options = webdriver.ChromeOptions()
    options.add_argument('headless')

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.get("https://tis.nhai.gov.in/tollplazasataglance.aspx?language=en#")
    sleep(2)

    html2 = driver.execute_script("return document.documentElement.innerHTML;")
    sleep(5)
    driver.close()

    temp_list_of_ids = html2.split('TollPlazaPopup(')
    temp_list_of_ids = temp_list_of_ids[2:]
    list_of_ids = []

    for id in temp_list_of_ids:
        list_of_ids.append(int(id.split(')')[0]))
    list_of_ids.sort()
    return list_of_ids

def remove_duplicates(input_file):
    import pandas as pd
    data = pd.read_csv(input_file, encoding='utf-8')
    data.drop_duplicates(inplace=True)
    data.to_csv(output_file_name, index=False)

nhai_id = fetching_ids()
header = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/56.0.2924.76 Safari/537.36',
    "Upgrade-Insecure-Requests": "1", "DNT": "1",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate"}

with open(output_file_name, mode='w', encoding='utf-8') as file:
    writer = csv.writer(file, delimiter=',', lineterminator='\n')
    writer.writerow(
        ["state", "highway", "Toll_Plazas_Name", "category", 'Single Journey', 'Return Journey', 'Monthly Pass',
         'Commercial Vehicle Registered within the district of plaza', 'Concessions', "fee_effective", "due_revision",
         "section_stretch", "toll_id", "Tollable length"])

    for i in range(len(nhai_id)):
        URL = 'https://tis.nhai.gov.in/TollInformation?TollPlazaID=' + str(nhai_id[i])

        try:
            response = requests.get(URL, headers=header, verify=False)
        except:
            print("Sleeping")
            sleep(120)
            response = requests.get(URL, headers=header, verify=False)
        print(URL)
        if "<div id='Messages'>" in response.text:
            print('exists')
            soup = BeautifulSoup(response.content, "html.parser")
            info = soup.find('div', id='Messages')

            para1 = info.findAll("p")[0]
            plaza_name = para1.find('lable').text.rstrip().strip()
            plaza_temp = plaza_name.split('( ')
            plaza_name = plaza_temp[0].strip()

            location_info = para1.text

            directions = para1.find_all('b')[1].text.rstrip().strip().split("in")
            highway = directions[0]
            state_temp = directions[1].split("Stretch")
            state = state_temp[0].strip()

            stretch = location_info.split("Stretch : ")
            stretch = stretch[1].split("<br>")
            stretch = stretch[0].split("Tollable Length")
            stretch2 = stretch[1].strip()
            stretch = stretch[0].strip()
            stretch2 = stretch2.split(':')[1].strip()

            para2 = info.findAll("p")[1]
            update_info_dict = {i.text.rstrip().strip(":").strip(): (str(i.next_sibling).split()[0]) for i in
                                para2.find_all('b')}
            dates = []

            for due_revision, fee_effective in update_info_dict.items():
                fee = fee_effective.split("Fee")
                dates.append(fee[0])

            rates_table = info.find('table')
            rates = []
            for count, row in enumerate(rates_table.find_all('tr')):
                if count == 0:
                    rates.append([cell.text.rstrip().strip() for cell in row.find_all('th')])
                else:
                    temp_list = []
                    try:
                        temp_list.append(row.find('th').text.rstrip().strip())
                        temp_list.extend([cell.text.rstrip().strip() for cell in row.find_all('td')])
                        rates.append(temp_list)
                    except:
                        continue

            concessions = info.find('div', class_='cant-notifi')
            concessions = concessions.text
            concessions = concessions[11:]
            
            if len(rates) >= 2:
                del rates[0]
                for category in rates:
                    if len(category) == 4:
                        category.append("NA")
                
                vehicle_types = ["Car/Jeep/Van", "LCV", "Bus/Truck", "Upto 3 Axle Vehicle", "4 to 6 Axle", "HCM/EME", "7 or more Axle"]
                
                writer.writerow(
                    [state, highway, plaza_name, "Motorcycle", 0, 0, 0, 0,
                     concessions, dates[0], dates[1], stretch, nhai_id[i], stretch2])

                for vehicle in vehicle_types:
                    rate_found = False
                    for rate in rates:
                        if rate[0] == vehicle:
                            writer.writerow(
                                [state, highway, plaza_name, vehicle, rate[1], rate[2], rate[3], rate[4],
                                 concessions, dates[0], dates[1], stretch, nhai_id[i], stretch2])
                            rate_found = True
                            break
                    if not rate_found:
                        writer.writerow(
                            [state, highway, plaza_name, vehicle, '', '', '', '',
                             concessions, dates[0], dates[1], stretch, nhai_id[i], stretch2])
            else:
                writer.writerow([state, highway, plaza_name, 'NA', 'NA', 'NA', 'NA', 'NA', 'NA', 'NA', 'NA', 'NA', nhai_id[i], "NA"])
        else:
            print(URL, '---------------- Not Done')

remove_duplicates(output_file_name)
