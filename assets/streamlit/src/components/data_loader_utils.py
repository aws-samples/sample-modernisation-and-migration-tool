import logging
import re
import sys

import pandas as pd

LOGGER = logging.Logger("Email-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)


def give_name(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    function to give uploaded data column name if no name is found.
    the logic is if there is no alphabetical character in the first
    row of the uploaded data, we infer that no column name was present

    Parameters
    ----------
    dataframe : pd.DataFrame
        uploaded dataframe

    Returns
    -------
    pd.DataFrame
        new dataframe with new column name following this schema:
        Date | Time Series 1 | Time Series 2 | and so on...
    """
    if set(re.sub(r"[^a-zA-Z]", "", item) for item in dataframe.columns.values[1:]) == {
        ""
    }:
        ### if no alphabetical character in the column name
        ### supply new name

        col_count = len(dataframe.columns)
        col_names = ["T"] + [f"Time Series {i+1}" for i in range(col_count - 1)]
        LOGGER.log(
            logging.DEBUG,
            (f"Give the uploaded csv with following columns: {col_names}"),
        )
        named_dataframe = (
            dataframe.transpose()
            .reset_index()
            .set_axis(col_names)
            .transpose()
            .reset_index(drop=True)
        )

        return named_dataframe
    else:
        return dataframe


def detect_date_format(string_date: str) -> dict:
    """
    detect whether the string date correspond to dayfirst or yearfirst format

     Parameters
     ----------
     string_date :str
        date to be detected

     Returns
     -------
     dict
         keyword argument indicating either dayfirst or yearfirst format

    """
    day_first_regex = r"^\d{1,2}[-/. ]"
    year_first_regex = r"^\d{4}[-/. ]"
    if bool(re.match(day_first_regex, string_date)):
        return {"dayfirst": True}
    elif bool(re.match(year_first_regex, string_date)):
        return {"yearfirst": True}
    else:
        return {"yearfirst": False, "dayfirst": False}


def process_user_data(uploaded_file: str, sorted_flag: bool, dated_flag: bool) -> tuple:
    """
    function to process user's uploaded CS, including giving default column
    names, detect and format date column, format numeric columns

    Parameters
    ----------
    uploaded_file : str
        user file path

    Returns
    -------
    tuple
        valid dataframe, timeseries length, raw length, list of indices
    """
    dataframe = pd.read_csv(uploaded_file)
    dataframe = give_name(dataframe)
    raw_length = len(dataframe)

    # format timeseries columns
    if not (sorted_flag):
        LOGGER.log(logging.DEBUG, ("Sorting in reverse order..."))
        dataframe = dataframe[::-1].reset_index(drop=True)
    if not (dated_flag):
        LOGGER.log(logging.DEBUG, ("Creating default index..."))
        dataframe = dataframe.reset_index(drop=False)

    ts_cols = dataframe.columns.values[1:]
    t_col = dataframe.columns.values[0]
    dataframe[ts_cols] = dataframe[ts_cols].apply(
        pd.to_numeric, axis=1, errors="coerce"
    )
    # drop NaN rows
    valid_dataframe = dataframe.dropna(how="all", axis=0).reset_index(drop=True)
    timeseries_length = len(valid_dataframe)

    # temporal col
    valid_dataframe[t_col] = valid_dataframe[t_col].astype(str)

    return valid_dataframe, timeseries_length, raw_length, valid_dataframe[t_col].values
