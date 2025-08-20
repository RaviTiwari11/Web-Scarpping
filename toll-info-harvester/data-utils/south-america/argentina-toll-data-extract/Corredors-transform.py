import pandas as pd
from datetime import datetime


current_date = datetime.now().strftime('%Y-%m-%d')
df = pd.read_csv(f'../02-toll-data/02-tolls&maps/Argentina-gov/argentina-gov-toll-rates-{current_date}.csv')
df['Tarifa'] = pd.to_numeric(df['Tarifa'].str[1:].str.replace(",", ""))

temp = df[~ df['Acceso o ruta'].isin(['Acceso Norte', 'Acceso Riccheri - Tramo IX CVSA', 'Acceso Oeste', 'RN Nº 12 - Corredor Vial N° 18','RN Nº 14 - Corredor Vial N° 18','RN Nº 174 - Corredor Vial N° 18'])].iloc[:, [0, 1, 2, 3, 5]]

temp = temp.pivot_table(index=['Peaje', 'Acceso o ruta', 'Modo de pago'], columns='Ejes de vehículo', values='Tarifa', aggfunc='first').reset_index()


temp.to_csv(f'../02-toll-data/02-tolls&maps/Corredors/Corredors-{current_date}.csv', index=False, encoding='utf-8-sig')
