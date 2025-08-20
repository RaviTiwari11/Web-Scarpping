import pandas as pd
import numpy as np
from typing import List, Dict, Set, Tuple
import logging
from pathlib import Path
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('matrix_generator.log'),
        logging.StreamHandler()
    ]
)

def create_toll_matrix(df: pd.DataFrame, vehicle_class: str, c_ret: int) -> Tuple[pd.DataFrame, dict]:
    """
    Create a toll matrix for a specific vehicle class and c_ret value.
    Fill lower triangular matrix with values from upper triangular.
    """
    # Filter data for specific vehicle class and c_ret
    toll_col = f'toll_class_{vehicle_class}'
    filtered_df = df[df['c_ret'] == c_ret].copy()
    
    # Get unique stations and their descriptions
    stations_start = filtered_df[['start_station', 'start_description']].drop_duplicates()
    stations_end = filtered_df[['end_station', 'end_description']].drop_duplicates()
    
    # Combine and get unique stations
    stations_start.columns = ['station', 'description']
    stations_end.columns = ['station', 'description']
    all_stations = pd.concat([stations_start, stations_end]).drop_duplicates()
    all_stations = all_stations.sort_values('station')
    
    # Create station to description mapping
    station_descriptions = dict(zip(all_stations['station'], all_stations['description']))
    
    # Get stations list
    stations = sorted(all_stations['station'].unique())
    
    # Create empty matrix filled with -1
    matrix = pd.DataFrame(-1, 
                         index=stations,
                         columns=stations,
                         dtype=float)
    
    # Fill matrix with toll values (upper triangular)
    for _, row in filtered_df.iterrows():
        if row['end_station'] != 997:  # Handle normal station-to-station
            start, end = row['start_station'], row['end_station']
            matrix.at[start, end] = row[toll_col]
    
    # Fill lower triangular with values from upper triangular
    for i in stations:
        for j in stations:
            if i > j:  # Lower triangular
                matrix.at[i, j] = matrix.at[j, i]
    
    # Handle 997 combinations for diagonal
    station_997_data = filtered_df[filtered_df['end_station'] == 997]
    for _, row in station_997_data.iterrows():
        station = row['start_station']
        if station in matrix.index:
            matrix.at[station, station] = row[toll_col]
    
    matrix.index.name = 'id'
    return matrix, station_descriptions

def check_bidirectional_combinations(df: pd.DataFrame, vehicle_class: str, c_ret: int) -> pd.DataFrame:
    """
    Check and return missing combinations (only A->B where A < B).
    """
    toll_col = f'toll_class_{vehicle_class}'
    filtered_df = df[df['c_ret'] == c_ret].copy()
    
    missing_combinations = []
    
    # Get all unique stations
    all_stations = sorted(set(filtered_df['start_station'].unique()) | 
                        set(filtered_df['end_station'].unique()))
    
    # Generate all possible combinations (only A->B where A < B)
    for i, start_station in enumerate(all_stations):
        for end_station in all_stations[i+1:]:  # Only check stations after current one
            # Skip if end_station is 997 (997 can only be end station)
            if end_station == 997:
                continue
                
            # Check if this combination exists
            combination_exists = filtered_df[
                (filtered_df['start_station'] == start_station) & 
                (filtered_df['end_station'] == end_station)
            ].shape[0] > 0
            
            if not combination_exists:
                missing_combinations.append({
                    'start_station': start_station,
                    'end_station': end_station,
                    'missing_direction': f'{start_station}->{end_station}',
                    'existing_toll': None
                })
    
    return pd.DataFrame(missing_combinations)

def apply_excel_formatting(worksheet):
    """Apply formatting to the Excel worksheet."""
    header_font = Font(bold=True)
    center_alignment = Alignment(horizontal='center', vertical='center')
    red_fill = PatternFill(start_color='FFCCCB', end_color='FFCCCB', fill_type='solid')
    
    max_row = worksheet.max_row
    max_col = worksheet.max_column
    
    for row in range(1, max_row + 1):
        for col in range(1, max_col + 1):
            cell = worksheet.cell(row=row, column=col)
            cell.alignment = center_alignment
            
            if row <= 2:
                cell.font = header_font
            
            if cell.value == -1:
                cell.fill = red_fill
    
    # Adjust column widths
    for col in range(1, max_col + 1):
        max_length = 0
        for row in range(1, max_row + 1):
            cell = worksheet.cell(row=row, column=col)
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        worksheet.column_dimensions[get_column_letter(col)].width = adjusted_width

def create_excel_files(input_file: str, output_dir: str):
    """Generate separate Excel files for each c_ret value."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    df = pd.read_csv(input_file)
    logging.info(f"Loaded {len(df)} records from {input_file}")
    
    vehicle_classes = ['A', 'B', '3', '4', '5']
    c_ret_values = sorted(df['c_ret'].unique())
    
    for c_ret in c_ret_values:
        output_file = f"{output_dir}/toll_matrices_cret_{c_ret}.xlsx"
        logging.info(f"\nGenerating Excel file for c_ret {c_ret}: {output_file}")
        
        # Check if we have any data for this c_ret value
        c_ret_data = df[df['c_ret'] == c_ret]
        if c_ret_data.empty:
            logging.warning(f"No data found for c_ret {c_ret}, skipping...")
            continue
        
        sheets_created = False  # Track if any sheets were created
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            for vehicle_class in vehicle_classes:
                try:
                    logging.info(f"Processing vehicle class {vehicle_class}")
                    
                    toll_col = f'toll_class_{vehicle_class}'
                    if toll_col not in df.columns:
                        logging.warning(f"Column {toll_col} not found in data")
                        continue
                    
                    # Check if we have any data for this vehicle class
                    if df[df['c_ret'] == c_ret][toll_col].notna().sum() == 0:
                        logging.warning(f"No data found for vehicle class {vehicle_class}, skipping...")
                        continue
                    
                    # Create matrix and get descriptions
                    matrix, descriptions = create_toll_matrix(df, vehicle_class, c_ret)
                    
                    if matrix.empty:
                        logging.warning(f"Empty matrix generated for vehicle class {vehicle_class}, skipping...")
                        continue
                    
                    # Create main matrix sheet
                    sheet_name = f"Class_{vehicle_class}"
                    
                    # Write the header rows
                    header_df = pd.DataFrame({
                        'id': ['id_description'],
                        **{str(col): [descriptions.get(col, '')] for col in matrix.columns}
                    })
                    header_df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Write the matrix starting from row 2
                    matrix_with_desc = matrix.copy()
                    matrix_with_desc.insert(0, 'description', [descriptions.get(idx, '') for idx in matrix.index])
                    matrix_with_desc.to_excel(writer, sheet_name=sheet_name, startrow=2, index=True)
                    
                    # Apply formatting to main matrix
                    writer.sheets[sheet_name].sheet_view.zoomScale = 100
                    apply_excel_formatting(writer.sheets[sheet_name])
                    
                    # Create missing combinations sheet if there are any
                    missing_combinations = check_bidirectional_combinations(df, vehicle_class, c_ret)
                    if not missing_combinations.empty:
                        missing_sheet_name = f"Missing_{vehicle_class}"
                        
                        # Add descriptions to missing combinations
                        missing_combinations['start_description'] = missing_combinations['start_station'].map(descriptions)
                        missing_combinations['end_description'] = missing_combinations['end_station'].map(descriptions)
                        
                        # Reorder columns for better readability
                        columns_order = ['start_station', 'start_description', 
                                       'end_station', 'end_description',
                                       'missing_direction']
                        
                        missing_combinations[columns_order].to_excel(
                            writer, 
                            sheet_name=missing_sheet_name,
                            index=False
                        )
                        
                        # Apply formatting to missing combinations sheet
                        apply_excel_formatting(writer.sheets[missing_sheet_name])
                    
                    sheets_created = True
                    logging.info(f"Completed matrix for vehicle class {vehicle_class}")
                    
                except Exception as e:
                    logging.error(f"Error processing vehicle class {vehicle_class}: {e}")
            
            # If no sheets were created, create a dummy sheet with explanation
            if not sheets_created:
                df_empty = pd.DataFrame({'Message': ['No valid toll data found for this c_ret value']})
                df_empty.to_excel(writer, sheet_name='No_Data', index=False)
                logging.warning(f"No valid data found for c_ret {c_ret}, created empty sheet")
        
        logging.info(f"Completed Excel file for c_ret {c_ret}")

def main():
    """Main function to generate toll matrices."""
    input_file = "toll_rates_data.csv"
    output_dir = "toll_matrices"
    
    try:
        create_excel_files(input_file, output_dir)
        logging.info("Matrix generation completed successfully!")
    except Exception as e:
        logging.error(f"Matrix generation failed: {e}")
        raise

if __name__ == "__main__":
    main()