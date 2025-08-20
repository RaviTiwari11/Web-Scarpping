import pandas as pd
from shapely.wkt import loads, dumps
from shapely.geometry import LineString
import geopandas as gpd
import numpy as np
import random
import shapely.affinity

def analyze_linestring(wkt_string):
    """
    Analyze a WKT linestring and return its properties
    """
    try:
        geometry = loads(wkt_string)
        if not isinstance(geometry, LineString):
            return {
                'length': 0,
                'points': 0,
                'size_bytes': len(wkt_string.encode('utf-8'))
            }
            
        return {
            'length': geometry.length,
            'points': len(geometry.coords),
            'size_bytes': len(wkt_string.encode('utf-8'))
        }
    except Exception as e:
        print(f"Error analyzing linestring: {e}")
        return {'length': 0, 'points': 0, 'size_bytes': 0}

def adjust_linestring_length(wkt_string, scale_factor):
    """
    Adjust the length of a linestring by scaling it
    """
    try:
        geometry = loads(wkt_string)
        if not isinstance(geometry, LineString):
            return wkt_string
            
        center = geometry.centroid
        scaled = shapely.affinity.scale(
            geometry,
            xfact=scale_factor,
            yfact=scale_factor,
            origin=center
        )
        
        return dumps(scaled)
    except Exception as e:
        print(f"Error adjusting linestring length: {e}")
        return wkt_string

def simplify_linestring(wkt_string, tolerance=0.0001):
    """
    Simplify a WKT linestring using Douglas-Peucker algorithm
    """
    try:
        geometry = loads(wkt_string)
        if not isinstance(geometry, LineString):
            return wkt_string
            
        simplified = geometry.simplify(tolerance, preserve_topology=True)
        return dumps(simplified)
    except Exception as e:
        print(f"Error simplifying linestring: {e}")
        return wkt_string

def get_sample_linestrings(df, wkt_column, n_samples=3):
    """
    Get sample linestrings from the dataframe for testing
    """
    valid_rows = df[df[wkt_column].notna()]
    
    if len(valid_rows) == 0:
        return []
    
    samples = valid_rows.sample(n=min(n_samples, len(valid_rows)))
    
    sample_list = []
    for idx, row in samples.iterrows():
        sample_dict = {
            'original_wkt': row[wkt_column],
            'row_index': idx
        }
        for col in row.index:
            if col != wkt_column:
                sample_dict[col] = row[col]
        sample_list.append(sample_dict)
    
    return sample_list

def show_linestring_changes(original_wkt, simplified_wkt):
    """
    Compare original and simplified linestrings
    """
    try:
        original = loads(original_wkt)
        simplified = loads(simplified_wkt)
        
        return {
            'original_points': len(original.coords),
            'simplified_points': len(simplified.coords),
            'original_length': original.length,
            'simplified_length': simplified.length,
            'original_size': len(original_wkt.encode('utf-8')),
            'simplified_size': len(simplified_wkt.encode('utf-8')),
            'point_reduction': len(original.coords) - len(simplified.coords),
            'size_reduction_percent': 100 * (1 - len(simplified_wkt.encode('utf-8')) / len(original_wkt.encode('utf-8')))
        }
    except Exception as e:
        print(f"Error comparing linestrings: {e}")
        return None

def test_simplification(input_file, wkt_column, id_columns=None, tolerance=0.0001, scale_factor=None, n_samples=3):
    """
    Test linestring simplification on sample data
    Now shows output column names
    """
    try:
        df = pd.read_csv(input_file)
        samples = get_sample_linestrings(df, wkt_column, n_samples)
        
        print(f"\nTesting simplification with {len(samples)} sample linestrings:")
        print("=" * 80)
        print(f"\nOutput will contain both original and simplified geometries in columns:")
        print(f"- Original geometry: '{wkt_column}'")
        print(f"- Simplified geometry: '{wkt_column}_simplified'")
        print("=" * 80)
        
        for i, sample in enumerate(samples, 1):
            print(f"\nSample {i}:")
            print("-" * 40)
            
            if id_columns:
                for col in id_columns:
                    if col in sample:
                        print(f"{col}: {sample[col]}")
            
            original_wkt = sample['original_wkt']
            
            if scale_factor is not None:
                original_wkt = adjust_linestring_length(original_wkt, scale_factor)
            
            simplified_wkt = simplify_linestring(original_wkt, tolerance)
            changes = show_linestring_changes(original_wkt, simplified_wkt)
            
            if changes:
                print("\nMetrics:")
                print(f"Points: {changes['original_points']} → {changes['simplified_points']} " 
                      f"(reduced by {changes['point_reduction']} points)")
                print(f"Length: {changes['original_length']:.6f} → {changes['simplified_length']:.6f}")
                print(f"Size: {changes['original_size']/1024:.2f}KB → {changes['simplified_size']/1024:.2f}KB " 
                      f"({changes['size_reduction_percent']:.1f}% reduction)")
                
                original_geom = loads(original_wkt)
                simplified_geom = loads(simplified_wkt)
                
                print("\nFirst 3 coordinates:")
                print("Original:", [f"({x:.6f}, {y:.6f})" for x, y in list(original_geom.coords)[:3]])
                print("Simplified:", [f"({x:.6f}, {y:.6f})" for x, y in list(simplified_geom.coords)[:3]])
            
            print("-" * 40)
            
    except Exception as e:
        print(f"Error testing simplification: {e}")

def process_csv(input_file, output_file, wkt_column, id_columns=None, tolerance=0.0001, scale_factor=None, stats_file=None):
    """
    Process a CSV file containing WKT linestrings with enhanced options
    Now preserves original WKT in output
    """
    try:
        df = pd.read_csv(input_file)
        
        if wkt_column not in df.columns:
            raise ValueError(f"Column '{wkt_column}' not found in CSV")
        
        if id_columns:
            missing_cols = [col for col in id_columns if col not in df.columns]
            if missing_cols:
                raise ValueError(f"Columns {missing_cols} not found in CSV")
        
        # Create a new column for simplified WKT
        simplified_col = f"{wkt_column}_simplified"
        df[simplified_col] = df[wkt_column]
        
        stats_data = []
        
        for idx, row in df.iterrows():
            wkt = row[wkt_column]
            original_stats = analyze_linestring(wkt)
            
            if scale_factor is not None:
                wkt = adjust_linestring_length(wkt, scale_factor)
            
            simplified = simplify_linestring(wkt, tolerance)
            df.at[idx, simplified_col] = simplified
            
            simplified_stats = analyze_linestring(simplified)
            
            stats_dict = {
                'row_index': idx,
                'original_length': original_stats['length'],
                'original_points': original_stats['points'],
                'original_size_bytes': original_stats['size_bytes'],
                'simplified_length': simplified_stats['length'],
                'simplified_points': simplified_stats['points'],
                'simplified_size_bytes': simplified_stats['size_bytes'],
                'reduction_percent': 100 * (1 - simplified_stats['size_bytes'] / original_stats['size_bytes'])
            }
            
            if id_columns:
                for col in id_columns:
                    stats_dict[col] = row[col]
            
            stats_data.append(stats_dict)
        
        # Rearrange columns to put WKT columns next to each other
        cols = df.columns.tolist()
        wkt_idx = cols.index(wkt_column)
        cols.insert(wkt_idx + 1, cols.pop(cols.index(simplified_col)))
        df = df[cols]
        
        # Save processed data
        df.to_csv(output_file, index=False)
        
        if stats_file:
            stats_df = pd.DataFrame(stats_data)
            
            if id_columns:
                cols = id_columns + [col for col in stats_df.columns if col not in id_columns]
                stats_df = stats_df[cols]
            
            stats_df.to_csv(stats_file, index=False)
            
            print("\nSummary Statistics:")
            print(f"Average size reduction: {stats_df['reduction_percent'].mean():.2f}%")
            print(f"Average points reduction: {(stats_df['original_points'] - stats_df['simplified_points']).mean():.1f} points")
            print(f"Total original size: {stats_df['original_size_bytes'].sum()/1024:.2f} KB")
            print(f"Total simplified size: {stats_df['simplified_size_bytes'].sum()/1024:.2f} KB")
            
            if 'road_name' in id_columns:
                print("\nSize reduction by road:")
                road_stats = stats_df.groupby('road_name')['reduction_percent'].agg(['mean', 'count'])
                print(road_stats)
            
    except Exception as e:
        print(f"Error processing CSV: {e}")

if __name__ == "__main__":
    # Configuration
    input_file = "input/geofence-distbarrier-germany-2024-11-12.csv"
    output_file = "output_simplified.csv"
    stats_file = "linestring_stats.csv"
    wkt_column = "WKT"
    id_columns = ['toll_loc_id', 'road_name']
    tolerance = 0.0001
    scale_factor = 0.90
    n_samples = 5
    
    # First test with samples
    print("Testing with sample data...")
    test_simplification(
        input_file=input_file,
        wkt_column=wkt_column,
        id_columns=id_columns,
        tolerance=tolerance,
        scale_factor=scale_factor,
        n_samples=n_samples
    )
    
    # Ask user if they want to proceed with full processing
    proceed = input("\nWould you like to proceed with processing the entire CSV? (yes/no): ")
    
    if proceed.lower() == 'yes':
        print("\nProcessing entire CSV...")
        process_csv(
            input_file=input_file,
            output_file=output_file,
            wkt_column=wkt_column,
            id_columns=id_columns,
            tolerance=tolerance,
            scale_factor=scale_factor,
            stats_file=stats_file
        )
        print(f"\nProcessing complete! Results saved to {output_file} and {stats_file}")
    else:
        print("\nProcessing cancelled.")