"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
import csv
import io
import json
import os
from pathlib import Path

import boto3
import botocore
from boto3.dynamodb.conditions import Key
from botocore.client import Config

S3_CLIENT = boto3.client("s3")


class SQSHelper:
    @staticmethod
    def postMessage(qUrl, jsonMessage):
        client = AwsHelper().get_client("sqs")
        message = json.dumps(jsonMessage)

        return client.send_message(QueueUrl=qUrl, MessageBody=message)


class DynamoDBHelper:
    @staticmethod
    def getItems(tableName, key, value):
        items = None

        ddb = AwsHelper().get_resource("dynamodb")
        table = ddb.Table(tableName)

        if key is not None and value is not None:
            filter = Key(key).eq(value)
            queryResult = table.query(KeyConditionExpression=filter)
            if queryResult and "Items" in queryResult:
                items = queryResult["Items"]

        return items

    @staticmethod
    def insertItem(tableName, itemData):
        ddb = AwsHelper().get_resource("dynamodb")
        table = ddb.Table(tableName)

        return table.put_item(Item=itemData)

    @staticmethod
    def deleteItems(tableName, key, value, sk):
        items = DynamoDBHelper.getItems(tableName, key, value)
        if items:
            ddb = AwsHelper().get_resource("dynamodb")
            table = ddb.Table(tableName)
            for item in items:
                print("Deleting...")
                print("{} : {}".format(key, item[key]))
                print("{} : {}".format(sk, item[sk]))
                table.delete_item(Key={key: value, sk: item[sk]})
                print("Deleted...")


class AwsHelper:
    def get_client(self, name, awsRegion=None):
        config = Config(retries={"max_attempts": 6})
        if awsRegion:
            return boto3.client(name, region_name=awsRegion, config=config)
        return boto3.client(name, config=config)

    def get_resource(self, name, awsRegion=None):
        config = Config(retries={"max_attempts": 6})

        if awsRegion:
            return boto3.resource(name, region_name=awsRegion, config=config)
        return boto3.resource(name, config=config)


class S3Helper:
    @staticmethod
    def getS3BucketRegion(bucketName):
        client = boto3.client("s3")
        response = client.get_bucket_location(Bucket=bucketName)
        return response["LocationConstraint"]

    @staticmethod
    def getFileNames(bucketName, prefix, maxPages, allowedFileTypes, awsRegion=None):
        files = []

        currentPage = 1
        hasMoreContent = True
        continuationToken = None

        s3client = AwsHelper().get_client("s3", awsRegion)

        while hasMoreContent and currentPage <= maxPages:
            if continuationToken:
                listObjectsResponse = s3client.list_objects_v2(
                    Bucket=bucketName,
                    Prefix=prefix,
                    ContinuationToken=continuationToken,
                )
            else:
                listObjectsResponse = s3client.list_objects_v2(Bucket=bucketName, Prefix=prefix)

            if listObjectsResponse["IsTruncated"]:
                continuationToken = listObjectsResponse["NextContinuationToken"]
            else:
                hasMoreContent = False

            for doc in listObjectsResponse["Contents"]:
                docName = doc["Key"]
                docExt = FileHelper.getFileExtension(docName)
                docExtLower = docExt.lower()
                if docExtLower in allowedFileTypes:
                    files.append(docName)

        return files

    @staticmethod
    def writeToS3(content, bucketName, s3FileName, awsRegion=None):
        s3 = AwsHelper().get_resource("s3", awsRegion)
        object = s3.Object(bucketName, s3FileName)
        object.put(Body=content)

    @staticmethod
    def readFromS3(bucketName, s3FileName, awsRegion=None):
        s3 = AwsHelper().get_resource("s3", awsRegion)
        obj = s3.Object(bucketName, s3FileName)
        return obj.get()["Body"].read().decode("utf-8")

    @staticmethod
    def writeCSV(fieldNames, csvData, bucketName, s3FileName, awsRegion=None):
        csv_file = io.StringIO()
        # with open(fileName, 'w') as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldNames)
        writer.writeheader()

        for item in csvData:
            i = 0
            row = {}
            for value in item:
                row[fieldNames[i]] = value
                i = i + 1
            writer.writerow(row)
        S3Helper.writeToS3(csv_file.getvalue(), bucketName, s3FileName)

    @staticmethod
    def writeCSVRaw(csvData, bucketName, s3FileName):
        csv_file = io.StringIO()
        # with open(fileName, 'w') as csv_file:
        writer = csv.writer(csv_file)
        for item in csvData:
            writer.writerow(item)
        S3Helper.writeToS3(csv_file.getvalue(), bucketName, s3FileName)


class FileHelper:
    @staticmethod
    def getFileNameAndExtension(filePath):
        basename = os.path.basename(filePath)
        dn, extension = os.path.splitext(basename)
        return (dn, extension[1:])

    @staticmethod
    def getFileName(fileName):
        basename = os.path.basename(fileName)
        dn, _ = os.path.splitext(basename)
        return dn

    @staticmethod
    def getFileExtension(fileName):
        basename = os.path.basename(fileName)
        _, extension = os.path.splitext(basename)
        return extension[1:]

    @staticmethod
    def readFile(fileName):
        with open(fileName, "r") as document:
            return document.read()

    @staticmethod
    def writeToFile(fileName, content):
        with open(fileName, "w") as document:
            document.write(content)

    @staticmethod
    def writeToFileWithMode(fileName, content, mode):
        with open(fileName, mode) as document:
            document.write(content)

    @staticmethod
    def getFilesInFolder(path, fileTypes):
        for file in os.listdir(path):
            if os.path.isfile(os.path.join(path, file)):
                ext = FileHelper.getFileExtension(file)
                if ext.lower() in fileTypes:
                    yield file

    @staticmethod
    def getFileNames(path, allowedLocalFileTypes):
        files = []

        for file in FileHelper.getFilesInFolder(path, allowedLocalFileTypes):
            files.append(path + file)

        return files

    @staticmethod
    def writeCSV(fileName, fieldNames, csvData):
        with open(fileName, "w") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fieldNames)
            writer.writeheader()

            for item in csvData:
                i = 0
                row = {}
                for value in item:
                    row[fieldNames[i]] = value
                    i = i + 1
                writer.writerow(row)

    @staticmethod
    def writeCSVRaw(fileName, csvData):
        with open(fileName, "w") as csv_file:
            writer = csv.writer(csv_file)
            for item in csvData:
                writer.writerow(item)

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

    # content type [enables opening file in browser]
    CONTENT_TYPES = {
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

    # Generate a presigned URL for the S3 object
    s3_bucket, s3_name = split_s3_path(s3_path)
    file_params = {"Bucket": s3_bucket, "Key": s3_name}

    file_format = Path(s3_name).suffix[1:]
    if file_format in CONTENT_TYPES:
        file_params["ResponseContentType"] = CONTENT_TYPES[file_format]

    try:
        response = S3_CLIENT.generate_presigned_url(
            "get_object",
            Params=file_params,
            ExpiresIn=expiration,
        )
    except botocore.exceptions.ClientError as error:
        print(error)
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
