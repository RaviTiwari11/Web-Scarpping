'''
Script is used for getting the summarised output matrix from the barrier and system CSVs based on the C_ret values.
'''

import pandas as pd
import os
import logging

# Configuration Constants
OUTPUT_BASE_DIR = "data"
TODAY_DATE = pd.Timestamp.today().strftime('%Y-%m-%d')
SUMMARY_DIR = "summary"
TOLL_PLAZA_CSV = "toll_plazas/caselli.csv"  # Path to the toll plaza CSV file

# Logging Configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("summarize_debug.log"),
        logging.StreamHandler()
    ]
)

def combine_barrier_files(toll_plaza_data):
    logging.info("Combining barrier files.")
    barrier_files = []
    for root, dirs, files in os.walk(OUTPUT_BASE_DIR):
        for file in files:
            if file.endswith("_barrier.csv"):
                barrier_files.append(os.path.join(root, file))

    combined_data = pd.DataFrame()
    for file in barrier_files:
        logging.info(f"Reading file: {file}")
        df = pd.read_csv(file)
        
        # Extract c_ret value from file name
        c_ret_value = file.split('_')[-2]
        df['c_ret_values'] = c_ret_value

        # Ensure the columns have the same data type before merging
        df['c_ret_values'] = df['c_ret_values'].astype(str)
        df['start_c_stz'] = df['start_c_stz'].astype(str)

        toll_plaza_data['c_ret'] = toll_plaza_data['c_ret'].astype(str)
        toll_plaza_data['c_stz'] = toll_plaza_data['c_stz'].astype(str)

        # Drop rows where all euro and km columns are NaN
        euro_columns = [col for col in df.columns if '_euro' in col]
        km_columns = [col for col in df.columns if '_km' in col]
        df = df.dropna(how='all', subset=euro_columns + km_columns)
        
        combined_data = pd.concat([combined_data, df], ignore_index=True)
    
    # Add toll plaza names to combined data
    combined_data = add_toll_plaza_names(combined_data, toll_plaza_data, 'start_c_stz', 'start_plaza_name')

    if not combined_data.empty:
        combined_file = os.path.join(SUMMARY_DIR, f"{TODAY_DATE}_combined_barrier.csv")
        combined_data.to_csv(combined_file, index=False)
        logging.info(f"Combined barrier data saved to: {combined_file}")
    else:
        logging.warning("No barrier data to combine or all data was filtered out.")

def create_and_save_matrices(df: pd.DataFrame, c_ret: str, toll_plaza_data: pd.DataFrame):
    logging.info(f"Creating and saving matrices for c_ret={c_ret}")
    
    # Ensure c_ret_values and start_c_stz are strings
    df['c_ret_values'] = c_ret
    df['c_ret_values'] = df['c_ret_values'].astype(str)
    df['start_c_stz'] = df['start_c_stz'].astype(str)
    df['end_c_stz'] = df['end_c_stz'].astype(str)
    toll_plaza_data['c_ret'] = toll_plaza_data['c_ret'].astype(str)
    toll_plaza_data['c_stz'] = toll_plaza_data['c_stz'].astype(str)

    # Add toll plaza names to the result data
    df = add_toll_plaza_names(df, toll_plaza_data, 'start_c_stz', 'start_plaza_name')
    df = add_toll_plaza_names(df, toll_plaza_data, 'end_c_stz', 'end_plaza_name')

    logging.info(f"Data after adding toll plaza names: {df.head()}")

    euro_combined_matrices = pd.DataFrame()
    km_combined_matrices = pd.DataFrame()

    for class_type in ["A", "B", "3", "4", "5"]:
        logging.info(f"Creating matrices for class type: {class_type}")

        # Filter out rows with no valid data for the current class type
        euro_col = f'{class_type}_euro'
        km_col = f'{class_type}_km'
        df_filtered = df.dropna(subset=[euro_col, km_col], how='all')

        if df_filtered.empty:
            logging.info(f"No valid data for class type {class_type}. Skipping.")
            continue

        logging.info(f"Filtered data for class type {class_type}: {df_filtered.head()}")

        # Create matrix for euro values
        euro_matrix = df_filtered.pivot_table(index='start_plaza_name', columns='end_plaza_name', values=euro_col, aggfunc='mean').reset_index()
        euro_matrix.insert(0, 'Class', class_type)
        euro_combined_matrices = pd.concat([euro_combined_matrices, euro_matrix], axis=0)

        # Create matrix for km values
        km_matrix = df_filtered.pivot_table(index='start_plaza_name', columns='end_plaza_name', values=km_col, aggfunc='mean').reset_index()
        km_matrix.insert(0, 'Class', class_type)
        km_combined_matrices = pd.concat([km_combined_matrices, km_matrix], axis=0)

    logging.info(f"Euro combined matrices: {euro_combined_matrices.head()}")
    logging.info(f"KM combined matrices: {km_combined_matrices.head()}")

    # Save combined matrices
    euro_matrix_file = os.path.join(SUMMARY_DIR, f"{TODAY_DATE}_combined_euro_matrices_c_ret_{c_ret}.csv")
    euro_combined_matrices.to_csv(euro_matrix_file, index=False)
    logging.info(f"Combined euro matrices for c_ret={c_ret} saved to: {euro_matrix_file}")

    km_matrix_file = os.path.join(SUMMARY_DIR, f"{TODAY_DATE}_combined_km_matrices_c_ret_{c_ret}.csv")
    km_combined_matrices.to_csv(km_matrix_file, index=False)
    logging.info(f"Combined km matrices for c_ret={c_ret} saved to: {km_matrix_file}")

def add_toll_plaza_names(df, toll_plaza_data, c_stz_col, new_name_col):
    logging.info(f"Adding toll plaza names to {c_stz_col}.")
    
    # Ensure the data types are strings before merging
    df[c_stz_col] = df[c_stz_col].astype(str)
    toll_plaza_data['c_stz'] = toll_plaza_data['c_stz'].astype(str)
    
    # Merge to add plaza name
    df = df.merge(toll_plaza_data, how='left', left_on=['c_ret_values', c_stz_col], right_on=['c_ret', 'c_stz'])
    df.rename(columns={'freeformAddress': new_name_col}, inplace=True)
    df.drop(columns=['c_ret', 'c_stz'], inplace=True)
    
    logging.info(f"Data after merging toll plaza names: {df.head()}")
    
    return df


def summarize_results_files(toll_plaza_data):
    logging.info("Summarizing results files.")
    result_files = []
    for root, dirs, files in os.walk(OUTPUT_BASE_DIR):
        for file in files:
            if file.startswith("results_c_ret_") and file.endswith(".csv"):
                result_files.append(os.path.join(root, file))
    
    for file in result_files:
        logging.info(f"Processing file: {file}")
        df = pd.read_csv(file)
        c_ret = file.split('_')[-1].replace('.csv', '')

        # Check if euro or km columns have valid data
        euro_columns = [col for col in df.columns if '_euro' in col]
        km_columns = [col for col in df.columns if '_km' in col]

        if df[euro_columns + km_columns].dropna(how='all').empty:
            logging.info(f"No valid euro or km data for c_ret={c_ret}. Skipping matrix creation.")
            continue

        # Create and save combined matrices
        create_and_save_matrices(df, c_ret, toll_plaza_data)

def main():
    logging.info("Starting summary process.")
    if not os.path.exists(SUMMARY_DIR):
        os.makedirs(SUMMARY_DIR)

    # Load toll plaza data
    toll_plaza_data = pd.read_csv(TOLL_PLAZA_CSV)

    combine_barrier_files(toll_plaza_data)
    summarize_results_files(toll_plaza_data)
    logging.info("Summary process completed.")

if __name__ == "__main__":
    main()
