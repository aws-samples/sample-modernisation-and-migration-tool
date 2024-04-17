"""
Helpers for time series data parsing
"""

import logging
import sys
from datetime import timedelta

import pandas as pd

LOGGER = logging.Logger("User-Functions", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)


def get_dates_between(start_date, end_date) -> list:
    """
    Gets lits of dates as strings between two dates
    """
    dates = []
    current_date = start_date
    while current_date <= end_date:
        dates.append(current_date.strftime("%Y-%m-%d"))
        current_date += timedelta(days=1)
    return dates


def format_timeseries_dict(dates_list, time_series_input, key="Time Series (Daily)") -> dict:
    time_series_dict = {key: value for key, value in time_series_input[key].items() if key in dates_list}

    return time_series_dict


def filter_series(df: pd.DataFrame, dates_list: list, date_col="Date") -> pd.DataFrame:
    """
    function to filter df within chosen dates

    Parameters
    ----------
    df : pd.DataFrame
        input dataframe
    dates_list : list
        list of date trings
    date_col : str, optional
        column name to filter by, by default "Date"

    Returns
    -------
    pd.DataFrame
        filtered dataframe
    """
    df[date_col] = df[date_col].astype(str)
    df_in_window = df[df[date_col].isin(dates_list)]
    return df_in_window


def format_timeseries_df(df: pd.DataFrame) -> pd.DataFrame:
    """

    Parameters
    ----------
    df : input dataframe

    Returns
    -------
    formatted dataframe

    """

    df.columns = [col.lower().strip() for col in df.columns]

    for var in df.columns.values[1:]:
        df[var] = pd.to_numeric(df[var], errors="coerce")
    t_col = df.columns.values[0]
    df[t_col] = df[t_col].astype(str)
    return df


def user_input_func(code: str, arg: pd.DataFrame | pd.Series):
    return eval(code)(arg)


def calculate_generic_key_stats(df: pd.DataFrame, time_series_stats: list) -> str:
    """
    calculate key statistics for a generic time series

    Parameters
    ----------
    df : pd.DataFrame
        input dataframe
    time_series_stats : list
        list of function to calculate

    Returns
    -------
    str
        result of calculation, express as a string
    """
    stats_string = ""
    stats_numeric_all = {}
    t_col = df.columns.values[0]
    ts_cols = df.columns.values[1:]
    for func in time_series_stats:
        stats_numeric_vectors = {}
        mapped_name = func["name"][0]
        for ts_col in ts_cols:
            stats_numeric = user_input_func(code=func["code"][0], arg=df.set_index(t_col)[ts_col])
            prompt_placeholder = mapped_name if not (func["prompt"]) else func["prompt"][0]

            if not (hasattr(stats_numeric, "__len__")) or not (hasattr(stats_numeric, "__getitem__")):
                ## stats numeric is a scalar
                stats_string += f"- {prompt_placeholder} of {ts_col}: {stats_numeric:.2f} \n"
            else:
                ## stats numeric is a vector or matrix
                stats_string += f"- {prompt_placeholder} of {ts_col}: {pd.DataFrame(stats_numeric).to_markdown()} \n"
                stats_numeric_vectors[f"{ts_col}_{mapped_name}"] = stats_numeric.dropna()
        stats_numeric_vectors_df = pd.DataFrame(stats_numeric_vectors).reset_index(drop=False)
        stats_numeric_all[mapped_name] = stats_numeric_vectors_df.to_dict()
    # LOGGER.debug(f"key stats calculated: {stats_string}")

    return stats_numeric_all, stats_string
