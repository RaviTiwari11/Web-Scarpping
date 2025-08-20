"""
This script processes toll data from an Excel file, creating a combinational matrix and a pivot table 
to summarize toll rates. The script performs the following steps:
1. Load data from specified Excel sheets.
2. Filter location name references based on the system type.
3. Merge toll data with location name references.
4. Create a combinational matrix from the merged data.
5. Add reverse combinations to the matrix.
6. Remove duplicate combinations.
7. Create a pivot table from the combinational matrix.
8. Save the pivot table to a new sheet in the same Excel file.

Note: Ensure that the required Excel file and sheet names are correctly specified in the code.
"""

import pandas as pd
from datetime import datetime
import logging

# Logging configuration
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_excel_data(file_path, sheet_names):
    """
    Load data from the specified Excel file and sheets.
    
    Args:
        file_path (str): Path to the Excel file.
        sheet_names (list): List of sheet names to load.
    
    Returns:
        dict: A dictionary with sheet names as keys and corresponding DataFrames as values.
    """
    try:
        xls = pd.ExcelFile(file_path)
        data_frames = {sheet: pd.read_excel(xls, sheet) for sheet in sheet_names}
        logging.info(f'Data loaded from {file_path}')
        return data_frames
    except Exception as e:
        logging.error(f'Error loading Excel data: {e}')
        raise

def filter_loc_name_reference(df, system_type):
    """
    Filter the location name reference DataFrame based on the system type.
    
    Args:
        df (pd.DataFrame): DataFrame containing location names.
        system_type (str): The system type to filter by.
    
    Returns:
        pd.DataFrame: Filtered DataFrame.
    """
    try:
        filtered_df = df[df['system_type'] == system_type]
        logging.info('Filtered location name reference')
        return filtered_df
    except Exception as e:
        logging.error(f'Error filtering location name reference: {e}')
        raise

def merge_with_reference(df, reference_df, source_col, ref_col):
    """
    Merge toll data with the reference DataFrame on start and end columns.
    
    Args:
        df (pd.DataFrame): Toll data DataFrame.
        reference_df (pd.DataFrame): Reference DataFrame.
        source_col (str): Source column name in reference DataFrame.
        ref_col (str): Reference column name in reference DataFrame.
    
    Returns:
        pd.DataFrame: Merged DataFrame.
    """
    try:
        df_merged_start = df.merge(reference_df[[source_col, ref_col]], left_on='Start', right_on=source_col, how='inner')
        df_merged = df_merged_start.merge(reference_df[[source_col, ref_col]], left_on='End', right_on=source_col, how='inner', suffixes=('_start', '_end'))
        logging.info('Merged data with reference')
        return df_merged
    except Exception as e:
        logging.error(f'Error merging data: {e}')
        raise

def create_combinational_matrix(df, start_col, end_col, classes_prefix):
    """
    Create a combinational matrix from the DataFrame.
    
    Args:
        df (pd.DataFrame): Input DataFrame.
        start_col (str): Start column name.
        end_col (str): End column name.
        classes_prefix (str): Prefix for class columns.
    
    Returns:
        pd.DataFrame: Long-form combinational matrix.
    """
    try:
        long_df = df.melt(id_vars=[start_col, end_col], var_name='class_type', value_name='value')
        long_df['class_type'] = long_df['class_type'].str.replace(classes_prefix, 'Classe ')
        long_df.dropna(inplace=True)
        logging.info('Created combinational matrix')
        return long_df
    except Exception as e:
        logging.error(f'Error creating combinational matrix: {e}')
        raise

def create_pivot_table(df, class_col, start_col, end_col):
    """
    Create a pivot table from the combinational matrix DataFrame.
    
    Args:
        df (pd.DataFrame): Combinational matrix DataFrame.
        class_col (str): Class column name.
        start_col (str): Start column name.
        end_col (str): End column name.
    
    Returns:
        pd.DataFrame: Pivot table DataFrame.
    """
    try:
        pivot_table = df.pivot_table(
            index=[class_col, start_col], 
            columns=end_col, 
            values='value', 
            aggfunc='first',
            fill_value=-1  # Fill missing combinations with -1
        ).reset_index()
        pivot_table.columns.name = None
        pivot_table = pivot_table.rename_axis(None, axis=1)
        logging.info('Created pivot table')
        return pivot_table
    except Exception as e:
        logging.error(f'Error creating pivot table: {e}')
        raise

def add_reverse_combinations(df, start_col, end_col, class_col, value_col):
    """
    Add reverse combinations to the combinational matrix.
    
    Args:
        df (pd.DataFrame): Combinational matrix DataFrame.
        start_col (str): Start column name.
        end_col (str): End column name.
        class_col (str): Class column name.
        value_col (str): Value column name.
    
    Returns:
        pd.DataFrame: DataFrame with reverse combinations added.
    """
    try:
        reverse_df = df[[start_col, end_col, class_col, value_col]].copy()
        reverse_df.columns = [end_col, start_col, class_col, value_col]
        combined_df = pd.concat([df, reverse_df])
        combined_df = combined_df.drop_duplicates(subset=[start_col, end_col, class_col])
        logging.info('Added reverse combinations')
        return combined_df
    except Exception as e:
        logging.error(f'Error adding reverse combinations: {e}')
        raise

def remove_duplicates(df, start_col, end_col, class_col):
    """
    Remove duplicate rows from the DataFrame.
    
    Args:
        df (pd.DataFrame): Input DataFrame.
        start_col (str): Start column name.
        end_col (str): End column name.
        class_col (str): Class column name.
    
    Returns:
        pd.DataFrame: DataFrame with duplicates removed.
    """
    try:
        df = df.drop_duplicates(subset=[start_col, end_col, class_col])
        logging.info('Removed duplicates')
        return df
    except Exception as e:
        logging.error(f'Error removing duplicates: {e}')
        raise

def save_to_excel_in_same_file(file_path, sheet_name, df):
    """
    Save the DataFrame to an Excel file in the same workbook.
    
    Args:
        file_path (str): Path to the Excel file.
        sheet_name (str): Sheet name to save the DataFrame.
        df (pd.DataFrame): DataFrame to save.
    """
    try:
        with pd.ExcelWriter(file_path, mode='a', engine='openpyxl', if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)
        logging.info(f'Combinational matrix saved to {file_path} in sheet {sheet_name}')
    except Exception as e:
        logging.error(f'Error saving to Excel: {e}')
        raise

def get_current_date():
    """
    Get the current date in YYYY-MM-DD format.
    
    Returns:
        str: Current date.
    """
    return datetime.now().strftime("%Y-%m-%d")

def main(file_path, loc_name_sheet, toll_data_sheets):
    """
    Main function to orchestrate loading, processing, and saving toll data.
    
    Args:
        file_path (str): Path to the Excel file.
        loc_name_sheet (str): Location name sheet name.
        toll_data_sheets (list): List of toll data sheet names.
    """
    try:
        # Load data
        sheet_names = [loc_name_sheet] + toll_data_sheets
        data_frames = load_excel_data(file_path, sheet_names)
        loc_name_reference = data_frames[loc_name_sheet]
        filtered_loc_name_reference = filter_loc_name_reference(loc_name_reference, 'system-2 ts1')
        combined_df = pd.concat([data_frames[sheet] for sheet in toll_data_sheets], ignore_index=True)
        merged_df = merge_with_reference(combined_df, filtered_loc_name_reference, 'Source_name', 'ASF_nomencleture')
        combinational_matrix = create_combinational_matrix(merged_df, 'ASF_nomencleture_start', 'ASF_nomencleture_end', 'Classe ')
        combinational_matrix_with_reverse = add_reverse_combinations(combinational_matrix, 'ASF_nomencleture_start', 'ASF_nomencleture_end', 'class_type', 'value')
        combinational_matrix_no_duplicates = remove_duplicates(combinational_matrix_with_reverse, 'ASF_nomencleture_start', 'ASF_nomencleture_end', 'class_type')
        pivot_table = create_pivot_table(combinational_matrix_no_duplicates, 'class_type', 'ASF_nomencleture_start', 'ASF_nomencleture_end')
        pivot_table = pivot_table[~pivot_table['class_type'].isin(['End', 'Start', 'Source_name_end', 'Source_name_start'])]

        # Get current date
        current_date = get_current_date()
        sheet_name = f"table-4-{current_date}"
        
        # Save to Excel in the same file
        save_to_excel_in_same_file(file_path, sheet_name, pivot_table)
    
    except Exception as e:
        logging.error(f'Error in main function: {e}')
        raise

if __name__ == "__main__":
    file_path = 'system-2-table-4-combination.xlsx'  # Replace with your actual file path
    loc_name_sheet = 'loc_name_reference'
    toll_data_sheets = ['aprr', 'manually_added', 'cofiroute']
    
    main(file_path, loc_name_sheet, toll_data_sheets)
