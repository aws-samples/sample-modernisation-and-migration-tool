#######################################################################################################################
# MODULES
#######################################################################################################################
import json

import boto3
import pandas as pd
import yfinance as yf
from utils import s3

#######################################################################################################################
#######################################################################################################################
# GLOBAL VARIABLES
#######################################################################################################################

# path where we cache json API data to s3
account_id = boto3.client("sts").get_caller_identity()["Account"]
stack_name = "kbc-kate"
API_cache_bucket = f"{stack_name.lower()}-data-{account_id}"
API_cache_dir = "cached_data/downloaded_data"


#######################################################################################################################
# HELPERS
#######################################################################################################################
def save_json(j, filename):
    with open(f"{filename}", "w") as outputfile:
        json.dump(j, outputfile)


#######################################################################################################################
# EXTRACT DATA
#######################################################################################################################
# SOURCE: Yahoo Finance


def get_time_series_daily(symbol: str, use_cache=True) -> pd.DataFrame:
    """
    function to download time series data from S3 bucket, or if not found, fetch directly from YahooFinance
    :param symbol: ticker name of the stock
    :type symbol: str
    :param use_cache: option to download from S3 first
    :type use_cache: bool
    :return: dataframe of timeseries
    :rtype: pd.DataFrame
    """
    daily_time_series_csv = pd.DataFrame()
    cached_file_prefix = f"{API_cache_dir}/{symbol}.csv"
    if use_cache and s3.file_existing_s3(API_cache_bucket, cached_file_prefix):
        daily_time_series_csv = s3.read_csv_from_s3(API_cache_bucket, cached_file_prefix)
        print("loaded cached version from " + API_cache_bucket + "/" + cached_file_prefix)
    else:
        daily_time_series_csv = yf.download(symbol, period="max").reset_index()
        if len(daily_time_series_csv) > 0:
            s3.write_csv_to_s3(API_cache_bucket, cached_file_prefix, daily_time_series_csv)
    return daily_time_series_csv
