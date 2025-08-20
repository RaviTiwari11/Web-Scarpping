from app.config import set_config_variable, ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import pandas as pd
import re
import os


def transform_data_ticketsystem(
    input_file,
    entry_col,
    exit_col,
    vehicle_type,
    payment_type=None,
    rate_col=None,
    add_col=None,
):
    df = pd.read_csv(input_file)

    if isinstance(add_col, str):
        add_col = [add_col]

    base_cols = [entry_col, exit_col, vehicle_type]

    if not payment_type:
        df["payment_type"] = "cash"
        if rate_col:
            df_melted = df[
                base_cols + ["payment_type", rate_col] + (add_col if add_col else [])
            ].rename(
                columns={
                    entry_col: "entry_name",
                    exit_col: "exit_name",
                    vehicle_type: "vehicle_type",
                    "payment_type": "payment_type",
                    rate_col: "rates",
                }
            )
        else:
            df["rates"] = None
            df_melted = df[
                base_cols + ["payment_type", "rates"] + (add_col if add_col else [])
            ].rename(
                columns={
                    entry_col: "entry_name",
                    exit_col: "exit_name",
                    vehicle_type: "vehicle_type",
                    "payment_type": "payment_type",
                    "rates": "rates",
                }
            )
    elif isinstance(payment_type, str):
        if rate_col is None:
            raise ValueError(
                "rate_col should be provided when payment_type is a single column name."
            )

        df_melted = df.melt(
            id_vars=base_cols + [payment_type] + (add_col if add_col else []),
            value_vars=[rate_col],
            var_name="dummy",
            value_name="rate_values",
        )

        df_melted.rename(
            columns={
                entry_col: "entry_name",
                exit_col: "exit_name",
                vehicle_type: "vehicle_type",
                payment_type: "payment_type",
                "rate_values": "rates",
            },
            inplace=True,
        )
        df_melted.drop(columns=["dummy"], inplace=True)

    else:
        df_melted = df.melt(
            id_vars=base_cols + (add_col if add_col else []),
            value_vars=payment_type,
            var_name="payment_type",
            value_name="rates",
        )

        df_melted.rename(
            columns={
                entry_col: "entry_name",
                exit_col: "exit_name",
                vehicle_type: "vehicle_type",
            },
            inplace=True,
        )

    return df_melted


def transform_data_barrier(
    input_file,
    entry_col,
    vehicle_type,
    exit_col=None,
    payment_type=None,
    rate_col=None,
    add_col=None,
):
    if exit_col:
        return transform_data_ticketsystem(
            input_file,
            entry_col,
            exit_col,
            vehicle_type,
            payment_type,
            rate_col,
            add_col,
        )

    df = pd.read_csv(input_file)

    if isinstance(add_col, str):
        add_col = [add_col]

    base_cols = [entry_col, vehicle_type]

    if not payment_type:
        df["payment_type"] = "cash"
        if rate_col:
            df_melted = df[
                base_cols + ["payment_type", rate_col] + (add_col if add_col else [])
            ].rename(
                columns={
                    entry_col: "entry_name",
                    vehicle_type: "vehicle_type",
                    "payment_type": "payment_type",
                    rate_col: "rates",
                }
            )
        else:
            df["rates"] = None
            df_melted = df[
                base_cols + ["payment_type", "rates"] + (add_col if add_col else [])
            ].rename(
                columns={
                    entry_col: "entry_name",
                    vehicle_type: "vehicle_type",
                    "payment_type": "payment_type",
                    "rates": "rates",
                }
            )
    elif isinstance(payment_type, str):
        if rate_col is None:
            raise ValueError(
                "rate_col should be provided when payment_type is a single column name."
            )

        df_melted = df.melt(
            id_vars=base_cols + [payment_type] + (add_col if add_col else []),
            value_vars=[rate_col],
            var_name="dummy",
            value_name="rate_values",
        )

        df_melted.rename(
            columns={
                entry_col: "entry_name",
                vehicle_type: "vehicle_type",
                payment_type: "payment_type",
                "rate_values": "rates",
            },
            inplace=True,
        )
        df_melted.drop(columns=["dummy"], inplace=True)

    else:
        df_melted = df.melt(
            id_vars=base_cols + (add_col if add_col else []),
            value_vars=payment_type,
            var_name="payment_type",
            value_name="rates",
        )

        df_melted.rename(
            columns={entry_col: "entry_name", vehicle_type: "vehicle_type"},
            inplace=True,
        )

    return df_melted


def transform_data(
    input_file,
    entry_col,
    vehicle_type,
    system_type,
    exit_col=None,
    payment_type=None,
    rate_col=None,
    add_col=None,
):
    if system_type == "ticketsystem":
        return transform_data_ticketsystem(
            input_file,
            entry_col,
            exit_col,
            vehicle_type,
            payment_type,
            rate_col,
            add_col,
        )
    else:
        return transform_data_barrier(
            input_file,
            entry_col,
            vehicle_type,
            exit_col,
            payment_type,
            rate_col,
            add_col,
        )


# def second_lowest_ignore_minus_one_con1(row):
#     values_without_minus_one = [value for value in row if value != -1]
#     if len(values_without_minus_one) >= 2:
#         sorted_values = sorted(values_without_minus_one)
#         if sorted_values[0] == -1:
#             return sorted_values[1]
#         return sorted_values[0]
#     return -1

def lowest_ignore_minus_one(row):
    values_without_minus_one = [float(value) for value in row if float(value) != -1 ]
    if values_without_minus_one:
        return min(values_without_minus_one)
    return -1

def transform_to_o_d_matrix_ticketsystem(
    data_file, pay_col, vehicle_class_col, entry_col, exit_col, rate_col, add_col=None
):
    def sanitize_filename(filename):
        return re.sub(r'[\/:*?"<>|]', "_", filename)

    df = pd.read_csv(data_file)

    df.fillna(-1, inplace=True)

    locations = pd.concat([df[entry_col], df[exit_col]]).unique()

    vehicle_classes = df[vehicle_class_col].unique()
    if pay_col.strip():
        unique_payment_types = df[pay_col].unique()
    else:
        unique_payment_types = ["cash"]

    sub_groups = None
    if add_col:
        if isinstance(add_col, str):
            sub_groups = [(value,) for value in df[add_col].unique()]
        elif isinstance(add_col, list):
            sub_groups = df.groupby(add_col).size().index.tolist()
    else:
        sub_groups = [None]

    result = []
    for sub_group in sub_groups:
        if sub_group:
            if isinstance(add_col, str):
                sub_group_data = df[df[add_col] == sub_group[0]]
            else:
                sub_group_data = df
                for col, val in zip(add_col, sub_group):
                    sub_group_data = sub_group_data[sub_group_data[col] == val]
        else:
            sub_group_data = df

        all_matrix_dfs = []
        for payment_type in unique_payment_types:
            payment_data = (
                sub_group_data[sub_group_data[pay_col] == payment_type]
                if pay_col.strip()
                else sub_group_data
            )

            for vehicle_class in vehicle_classes:
                class_data = payment_data[
                    payment_data[vehicle_class_col] == vehicle_class
                ]
                pivot_df = class_data.pivot_table(
                    index=entry_col,
                    columns=exit_col,
                    values=rate_col,
                    fill_value=-1,
                    aggfunc="first",
                )
                full_matrix_df = pivot_df.reindex(
                    index=locations, columns=locations, fill_value=-1
                )
                second_lowest_values = full_matrix_df.apply(
                    lowest_ignore_minus_one, axis=1
                )
                full_matrix_df.insert(0, "-1", second_lowest_values)
                full_matrix_df["Vehicle_type"] = vehicle_class
                full_matrix_df["Payment_type"] = payment_type

                if add_col:
                    if isinstance(add_col, str):
                        full_matrix_df[add_col] = sub_group[0]
                    else:
                        for col, val in zip(add_col, sub_group):
                            full_matrix_df[col] = val

                all_matrix_dfs.append(full_matrix_df)

        final_df = pd.concat(all_matrix_dfs)
        final_df.index.name = "Toll_plaza"
        final_df.reset_index(inplace=True)

        if add_col:
            if isinstance(add_col, str):
                output_file_name = sanitize_filename(sub_group[0])

            else:
                output_file_name = "_".join(map(sanitize_filename, map(str, sub_group)))

            result.append((final_df, output_file_name))
        else:
            result.append((final_df))

    if add_col:
        return result
    else:
        return result[0]


def transform_to_o_d_matrix_barrier(
    data_file, pay_col, vehicle_class_col, entry_col, rate_col, exit_col=None
):
    df = pd.read_csv(data_file)

    df = df.sort_values(by=[pay_col, vehicle_class_col])

    if exit_col is None:
        df = df.rename(
            columns={
                entry_col: "Toll_plaza",
                vehicle_class_col: "Vehicle_type",
                pay_col: "Payment_type",
                rate_col: "-1",
            }
        )

        columns = df.columns.tolist()
        columns.insert(
            columns.index("Toll_plaza") + 1, columns.pop(columns.index("-1"))
        )
        df = df[columns]

    else:
        df = df.rename(
            columns={
                entry_col: "entry_name",
                exit_col: "exit_name",
                vehicle_class_col: "Vehicle_type",
                pay_col: "Payment_type",
                rate_col: "-1",
            }
        )

        columns = df.columns.tolist()
        columns.insert(
            columns.index("entry_name") + 2, columns.pop(columns.index("-1"))
        )
        df = df[columns]

    return df


def transform_to_o_d_matrix(
    data_file,
    pay_col,
    vehicle_class_col,
    entry_col,
    rate_col,
    system_type,
    exit_col=None,
    add_col=None,
):
    if system_type == "ticketsystem":
        return transform_to_o_d_matrix_ticketsystem(
            data_file,
            pay_col,
            vehicle_class_col,
            entry_col,
            exit_col,
            rate_col,
            add_col,
        )

    else:
        return transform_to_o_d_matrix_barrier(
            data_file, pay_col, vehicle_class_col, entry_col, rate_col, exit_col
        )
