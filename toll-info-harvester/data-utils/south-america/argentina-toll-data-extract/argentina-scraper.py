from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import pandas as pd
import time
from datetime import datetime
from config import ARGENTINA_URL, ARGENTINA_OUTPUT_PATH

# Initialize the Chrome WebDriver
driver = webdriver.Chrome()
# Open the webpage
driver.get(ARGENTINA_URL)

def get_tbody_content(driver):
    """
    Extract the tbody element from the webpage.
    
    Args:
        driver (webdriver.Chrome): The WebDriver instance controlling the browser.
    
    Returns:
        str: The outer HTML of the tbody element.
    """
    tbody_element = driver.find_element(By.CSS_SELECTOR, 'tbody.list#show-data')
    tbody_html = tbody_element.get_attribute('outerHTML')
    return tbody_html

def go_to_next_page(driver, current_page):
    """
    Navigate to the next page in the pagination.
    
    Args:
        driver (webdriver.Chrome): The WebDriver instance controlling the browser.
        current_page (int): The current page number to identify the next page.
    
    Returns:
        None
    """
    pagination_xpath = '//ul[@class="pagination"]/li/a'
    pages = driver.find_elements(By.XPATH, pagination_xpath)
    
    for i, page in enumerate(pages):
        if page.text == str(current_page):
            next_page = pages[i + 1]
            break
    
    driver.execute_script("arguments[0].scrollIntoView();", next_page)
    ActionChains(driver).move_to_element(next_page).click().perform()
    WebDriverWait(driver, 10).until(EC.staleness_of(next_page))

def get_table_from_page(soup):
    """
    Extract table data from the parsed HTML of the current page.
    
    Args:
        soup (BeautifulSoup): The BeautifulSoup object containing the parsed HTML.
    
    Returns:
        pd.DataFrame: A DataFrame containing the extracted table data.
    """
    data = []
    for row in soup.find_all('tr'):
        acceso = row.find('td', class_='acceso').find('h6').text
        peaje = row.find('td', class_='peaje').text.replace('Peaje', '').strip()
        ejes = row.find('td', class_='ejes').text.replace('Ejes de vehículo', '').strip()
        pago = row.find('td', class_='pago').text.replace('Modo de pago', '').strip()
        franja = row.find('td', class_='franja').text.replace('Franja Horaria', '').strip()
        tarifa = row.find('td', class_='tarifa').text.replace('Tarifa', '').strip()
        data.append([acceso, peaje, ejes, pago, franja, tarifa])

    df = pd.DataFrame(data, columns=['Acceso o ruta', 'Peaje', 'Ejes de vehículo', 'Modo de pago', 'Franja Horaria', 'Tarifa'])
    return df

all_data = []
df = pd.DataFrame()
current_page = 1
while True:
    tbody_html = get_tbody_content(driver)
    
    soup = BeautifulSoup(tbody_html, 'html.parser')
    current_page += 1
    
    temp_df = get_table_from_page(soup)
    df = pd.concat([df, temp_df], ignore_index=True)
    
    try:
        go_to_next_page(driver, current_page)
        time.sleep(0.5)
    except:
        print("No more pages.")
        break

driver.quit()

current_date = datetime.now().strftime('%Y-%m-%d')

df.to_csv(f'{ARGENTINA_OUTPUT_PATH}-{current_date}.csv', index=False, encoding='utf-8-sig')
