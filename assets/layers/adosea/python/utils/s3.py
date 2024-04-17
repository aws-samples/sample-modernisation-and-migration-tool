"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
import json
import logging
import os
import re
from datetime import datetime
import pandas as pd
import io
import boto3
import botocore
import requests
from botocore.config import Config

config = Config(signature_version="s3v4")

#########################
#   S3
#########################

S3_CLIENT = boto3.client("s3", config=config)
S3_RESOURCE = boto3.resource("s3")
S3_WAITER = S3_CLIENT.get_waiter("object_exists")


def file_existing_s3(bucket_name, key):
    try:
        S3_WAITER.wait(Bucket=bucket_name, Key=key, WaiterConfig={"Delay": 1, "MaxAttempts": 1})
        return True
    except:  # TODO: specify exception type  # noqa: E722
        return False


def clean_json(string):
    string = re.sub(",[ \t\r\n]*}", "}", string)
    string = re.sub(",[ \t\r\n]*\\]", "]", string)

    return string.replace("\n", "")


def read_json_from_s3(
    bucket_name: str,
    key: str,
):
    """
    Read a JSON file into memory from S3

    Parameters
    ----------
    bucket_name : str
        S3 bucket name
    key : str
        S3 object key

    Returns
    -------
    dict
        JSON data from S3 object
    """
    try:
        data = S3_RESOURCE.Object(bucket_name, key)
        file_content = data.get()["Body"].read().decode("utf-8")
        json_data = json.loads(clean_json(file_content))
    except botocore.exceptions.ClientError as err:
        if err.response["Error"]["Code"] == "NoSuchKey":
            json_data = None
            # print(f"Error reading {bucket_name}/{key}")

    return json_data


def read_csv_from_s3(
    bucket_name: str,
    key: str,
):
    """
    Read a JSON file into memory from S3

    Parameters
    ----------
    bucket_name : str
        S3 bucket name
    key : str
        S3 object key

    Returns
    -------
    dict
        csv data from S3 object
    """
    S3_RESOURCE=boto3.resource("s3")
    try:
        data = S3_RESOURCE.Object(bucket_name, key)
        file_content = data.get()["Body"].read().decode("utf-8")
        csv_data = pd.read_csv(io.StringIO(file_content))
    except botocore.exceptions.ClientError as err:
        if err.response["Error"]["Code"] == "NoSuchKey":
            csv_data = None
            print(f"Error reading {bucket_name}/{key}")
    return csv_data


def write_json_to_s3(bucket_name: str, key: str, json_data: dict):
    """
    Write a JSON object from memory to S3

    Parameters
    ----------
    bucket_name : str
        S3 bucket name
    key : str
        S3 object key
    json_data: dict
        object that will be stored as json

    """
    try:
        s3object = S3_RESOURCE.Object(bucket_name, key)
        s3object.put(Body=(bytes(json.dumps(json_data).encode("UTF-8"))))
    except botocore.exceptions.ClientError as err:
        if err.response["Error"]["Code"] == "NoSuchKey":
            json_data = None
            # print(f"Error reading {bucket_name}/{key}")

    return json_data


def write_csv_to_s3(bucket_name: str, key: str, csv_data: pd.DataFrame):
    """
    Write a data frame object from memory to S3 as csv

    Parameters
    ----------
    bucket_name : str
        S3 bucket name
    key : str
        S3 object key
    csv_data: dict
        object that will be stored as json

    """
    try:
        s3object = S3_RESOURCE.Object(bucket_name, key)
        s3object.put(Body=csv_data.to_csv())

    except botocore.exceptions.ClientError as err:
        print(f"Error writing to {bucket_name}/{key}:{err}")

def read_txt_from_s3(
    bucket_name: str,
    key: str,
):
    """
    Read a JSON file into memory from S3

    Parameters
    ----------
    bucket_name : str
        S3 bucket name
    key : str
        S3 object key

    Returns
    -------
    string content of the file
    """
    try:
        data = S3_RESOURCE.Object(bucket_name, key)
        file_content = data.get()["Body"].read().decode("utf-8")

    except botocore.exceptions.ClientError as err:
        if err.response["Error"]["Code"] == "NoSuchKey":
            file_content = None
    return file_content


def create_presigned_url(s3_path, expiration=3600):
    """
    Generate a presigned URL to share an S3 object.

    Parameters
    ----------
    s3_path : string
        Full path to the file in S3 (including bucket and key).
    expiration: int
        Time in seconds for the URL to remain valid. By default, 3600.

    Returns
    -------
    str
        Presigned URL as string. If error, returns None.
    """
    # Return the URL if it is not an S3 path
    if not s3_path.startswith("s3://"):
        return s3_path

    # Generate a presigned URL for the S3 object
    s3_bucket, s3_name = split_s3_path(s3_path)
    try:
        response = S3_CLIENT.generate_presigned_url(
            "get_object",
            Params={"Bucket": s3_bucket, "Key": s3_name},
            ExpiresIn=expiration,
        )
    except botocore.exceptions.ClientError as error:
        logging.error(error)
        return None

    # The response contains the presigned URL
    return response


def split_s3_path(s3_path: str):
    """
    Splits an S3 path into bucket and key.

    Parameters
    ----------
    s3_path : str
        S3 path (including bucket and key)

    Returns
    -------
    bucket : str
        S3 bucket
    key : str
        S3 key
    """

    # split into parts
    path_parts = s3_path.replace("s3://", "").split("/")

    # extract bucket and key
    bucket = path_parts.pop(0)
    key = "/".join(path_parts)

    return bucket, key


def download_from_s3(s3_path: str, local_path: str):
    """
    Downloads a file from S3.

    Parameters
    ----------
    s3_path : str
        S3 path (including bucket and key)
    local_path : str
        Local path to save the file
    """

    s3_bucket, s3_key = split_s3_path(s3_path)
    S3_CLIENT.download_file(s3_bucket, s3_key, local_path)


def upload_to_s3(s3_path: str, local_path: str):
    """
    Uploads a file from S3.

    Parameters
    ----------
    s3_path : str
        S3 path (including bucket and key)
    local_path : str
        Local path to the file
    """
    # get bucket and key values
    s3_bucket, s3_key = split_s3_path(s3_path)

    # set content type [enables opening file in browser]
    content_types = {
        "bmp": "image/bmp",
        "csv": "text/csv",
        "gif": "image/gif",
        "htm": "text/html",
        "html": "text/html",
        "jpeg": "image/jpeg",
        "jpg": "image/jpeg",
        "json": "application/json",
        "png": "image/png",
        "pdf": "application/pdf",
        "tif": "image/tiff",
        "tiff": "image/tiff",
        "txt": "text/plain",
    }
    file_format = s3_key.rsplit(".")[-1].lower()
    if file_format in content_types:
        ExtraArgs = {
            "ContentType": content_types[file_format],
        }
    else:
        ExtraArgs = None

    # upload the file
    S3_CLIENT.upload_file(
        local_path,
        s3_bucket,
        s3_key,
        ExtraArgs=ExtraArgs,
    )


def list_bucket_items(bucket: str, prefix=None) -> list:
    """
    List items in the S3 bucket

    Parameters
    ----------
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
    paginator = S3_CLIENT.get_paginator("list_objects_v2")
    params = {"Bucket": bucket, "Prefix": prefix}
    page_iterator = paginator.paginate(**params)

    # add file from all pages
    all_files = []
    for page in page_iterator:
        all_files.extend(page["Contents"])

    return [file for file in all_files if file["Key"][-1] != "/"]  # removing folder


def inputs_upload(
    inputs: dict,
    type: str,
    s3_path: str,
    access_token: str
) -> str:
    """
    Generate a presigned URL and upload the file to S3

    Parameters
    ----------
    inputs : dict
        Input parameters
    type : str
        Inputs type, one of ["pdf_params", "query_params"]
    access_token : str
        Access token

    Returns
    -------
    dict
        Status, message, and file name
    """

    print("I am inside the inputs_upload() function")

    ## Generating the presigned API URL
    api_url = create_presigned_url(s3_path, expiration=3600)

    FILE_NAME = f"{type}_{datetime.now().strftime('%Y-%m-%d-%H-%M-%S')}.json"
    with open(FILE_NAME, "w") as fp:
        json.dump(inputs, fp)

    params = {"file_name": FILE_NAME}

    response = requests.post(
        url=api_url + "/url",
        json=params,
        stream=False,
        headers={"Authorization": access_token},
    )
    response = json.loads(response.text)

    files = {"file": open(FILE_NAME, "rb")}

    if "post" in response:
        response = requests.post(
            url=response["post"]["url"],
            data=response["post"]["fields"],
            files=files,
        )
        os.remove(FILE_NAME)

        if response.text == "":
            return {
                "status": "success",
                "file_name": FILE_NAME,
                "message": "Successfully uploaded inputs to S3...",
            }

    if "error" in response:
        error_message = {
            "status": "error",
            "file_name": FILE_NAME,
            "message": "Error uploading inputs to S3.",
        }
        error_message["message"] += f": {response['error'].lower()}"

    return error_message
