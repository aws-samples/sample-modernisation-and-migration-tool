import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import boto3
from botocore.config import Config

def list_bucket_items(s3_client: str, bucket: str, prefix=None) -> list:
    """
    List items in the S3 bucket

    Parameters
    ----------
    s3_client: str
         S3 client
    bucket : str
        S3 bucket name
    prefix : _type_, optional
        S3 bucket prefix, by default None

    Returns
    -------
    list
        List with the file paths
    """

    # set up paginator
    paginator = s3_client.get_paginator("list_objects_v2")
    params = {"Bucket": bucket, "Prefix": prefix}
    page_iterator = paginator.paginate(**params)

    # add file from all pages
    all_files = []
    for page in page_iterator:
        all_files.extend(page["Contents"])

    return [file for file in all_files if file["Key"][-1] != "/"]  # removing folder


def read_txt_from_s3(
    s3_resource: str, 
    bucket_name: str,
    key: str,
):
    """
    Read a JSON file into memory from S3

    Parameters
    ----------
    s3_resource: str
         S3 resource name
    bucket_name : str
        S3 bucket name
    key : str
        S3 object key

    Returns
    -------
    string content of the file
    """
    try:
        data = s3_resource.Object(bucket_name, key)
        file_content = data.get()["Body"].read().decode("utf-8")

    except botocore.exceptions.ClientError as err:
        if err.response["Error"]["Code"] == "NoSuchKey":
            file_content = None
    return file_content


