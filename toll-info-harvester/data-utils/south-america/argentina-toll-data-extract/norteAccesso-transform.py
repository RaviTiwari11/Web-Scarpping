import pandas as pd
from datetime import datetime

# Read the scraped file
current_date = datetime.now().strftime('%Y-%m-%d')
df = pd.read_csv(f'../02-toll-data/02-tolls&maps/Argentina-gov/argentina-gov-toll-rates-{current_date}.csv')

# Convert toll rates into numeric
df['Tarifa'] = pd.to_numeric(df['Tarifa'].str[1:].str.replace(",", ""))

norte = df[df['Acceso o ruta'] == 'Acceso Norte']

manual = norte[norte['Modo de pago'] == 'Manual']

telepase = norte[norte['Modo de pago'] == 'TelePASE']

manual_df = manual.iloc[:, [1,2,4,5]].pivot_table(index=['Peaje', 'Franja Horaria'], columns='Ejes de vehículo', values='Tarifa', aggfunc='first').reset_index()

telepase_df = telepase.iloc[:, [1,2,4,5]].pivot_table(index=['Peaje', 'Franja Horaria'], columns='Ejes de vehículo', values='Tarifa', aggfunc='first').reset_index()

final_df = pd.merge(telepase_df, manual_df, on=['Peaje', 'Franja Horaria'], how='inner')

final_df.to_csv(f'../02-toll-data/02-tolls&maps/norteAcceso/norteAcceso-{current_date}.csv', index=False, encoding='utf-8-sig')

