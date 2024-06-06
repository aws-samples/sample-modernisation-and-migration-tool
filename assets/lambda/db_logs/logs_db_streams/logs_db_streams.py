"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
import json
import os
from datetime import datetime

import boto3

s3_client = boto3.client("s3")

BUCKET_NAME = os.environ["BUCKET_NAME"]
DB_TABLE = os.environ["DB_TABLE"]

S3_FOLDER_DB_LOGS = "logs/dynamodb"


def lambda_handler(event, context):
    print(event)
    now = datetime.now()
    # records = json.loads(event)
    for record in event["Records"]:
        record_id = record["eventID"]
        s3_key = f"{S3_FOLDER_DB_LOGS}/{DB_TABLE}/{now.year}/{now.month}/{now.day}/{now.strftime('%Y-%m-%d-%H-%M-%S')}-{record_id}.json"  # noqa: E501
        print(f"Saving {record_id} in {s3_key}")
        s3_client.put_object(Body=json.dumps(record), Bucket=BUCKET_NAME, Key=s3_key)
        print(f"Record {record_id} successfully saved")
    return {"statusCode": 200, "body": json.dumps("Record successfully saved")}
