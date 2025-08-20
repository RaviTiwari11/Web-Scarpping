import os
import pandas as pd
from typing import Dict, List, Tuple, Any

ResultEntryType = Dict[str, Any]
ErrorEntryType = Dict[str, Any]

def save_incremental_result(result_entry: ResultEntryType, output_file: str, result_headers: List[str]) -> None:
    df = pd.DataFrame([result_entry])
    if not os.path.isfile(output_file):
        df.to_csv(output_file, index=False, header=result_headers)
    else:
        df.to_csv(output_file, mode='a', header=False, index=False)

def save_incremental_error(error_entry: ErrorEntryType, error_file: str, error_headers: List[str]) -> None:
    df = pd.DataFrame([error_entry])
    if not os.path.isfile(error_file):
        df.to_csv(error_file, index=False, header=error_headers)
    else:
        df.to_csv(error_file, mode='a', header=False, index=False)

def prepare_combinations(c_stz_values: List[int]) -> List[Tuple[int, int]]:
    from itertools import product
    return list(product(c_stz_values, repeat=2))

def prepare_combinations_with_997(c_stz_values: List[int]) -> List[Tuple[int, int]]:
    return [(997, c_stz) for c_stz in c_stz_values]
