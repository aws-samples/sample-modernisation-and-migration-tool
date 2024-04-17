"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Definition of class `DocumentStore`
"""
import datetime
import logging
import sys
from typing import Mapping, Optional

from botocore.exceptions import ClientError

from utils.aws_helper import AwsHelper

# Logger
LOGGER = logging.Logger("Adosea-DocumentStore", level=logging.INFO)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)


class DocumentStore:
    """Store information on documents' processing to DynamoDB

    Attributes
    ----------
        __resource__: boto3.resource("dynamodb")
            boto3 resource DynamoDB (static)
        __client__: boto3.resource("dynamodb")
            boto3 client DynamoDB (static)
        _table_name: str
            name of the table where to save the documents' processing metadata

    Parameters
    ----------
        table_name: str
            set value of attribute ``
    """

    __resource__ = AwsHelper().get_resource("dynamodb")
    __client__ = AwsHelper().get_client("dynamodb")

    def __init__(self, table_name):
        self._table_name = table_name

        self.table = self.__resource__.Table(self._table_name)

    def create_document(  # pylint: disable=too-many-arguments
        self,
        document_id: str,
        exec_id: str,
        bucket_name: str,
        object_name: str,
        status: str = "DOCUMENT_DETECTED",
    ) -> Optional[Mapping]:
        """Add document to the DynamoDB table

        Parameters
        ----------
        document_id : str
            _description_
        exec_id : str
            _description_
        bucket_name : str
            name of the bucket where the object is
        object_name : str
            S3 prefix of the document object
        status : str, optional
            processing step, by default "DOCUMENT_DETECTED"

        Returns
        -------
        Optional[Mapping]
            Error message (attribute `Error`), the value is `None` in absence of error
        """
        err_message = None

        try:
            self.table.update_item(
                Key={"documentId": document_id},
                UpdateExpression="SET executionId = :executionIdValue, bucketName = :bucketNameValue, objectName = :objectNameValue, documentStatus = :documentstatusValue, documentCreatedOn = :documentCreatedOnValue",  # readyCE = :readyCEValue, readyCEM = :readyCEMValue",  # pylint: disable=line-too-long  # noqa: E501
                ExpressionAttributeValues={
                    ":executionIdValue": exec_id,
                    ":bucketNameValue": bucket_name,
                    ":objectNameValue": object_name,
                    ":documentstatusValue": status,
                    # ":readyCEValue": False,
                    # ":readyCEMValue": False,
                    ":documentCreatedOnValue": str(datetime.datetime.utcnow()),
                },
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
                LOGGER.error(err.response["Error"]["Message"])
                err_message = {"Error": "Document already exist."}
            else:
                raise

        return err_message

    def update_doc_status(self, document_id: str, status: str) -> Mapping:
        """Update processing state for a given document

        Parameters
        ----------
        document_id : str
            document identifier
        status : str
            status

        Returns
        -------
        Optional[Mapping]
            Error message (attribute `Error`), the value is `None` in absence of error
        """

        return self.table.update_item(
            Key={"documentId": document_id}, AttributeUpdates={"documentStatus": {"Value": status, "Action": "PUT"}}
        )

    def update_field(self, document_id: str, field_name: str, field_value: str) -> Mapping:
        """Update processing state for a given document

        Parameters
        ----------
        document_id : str
            document identifier
        status : str
            status

        Returns
        -------
        Optional[Mapping]
            Error message (attribute `Error`), the value is `None` in absence of error
        """

        return self.table.update_item(
            Key={"documentId": document_id}, AttributeUpdates={field_name: {"Value": field_value, "Action": "PUT"}}
        )

    def update_timestamp(self, document_id: str, field: str) -> Mapping:
        """Update value of attributes that tells when document was last synced in Kendra's index

        Parameters
        ----------
        document_id : str
            document identifier

        Returns
        -------
        Optional[Mapping]
            Error message (attribute `Error`), the value is `None` in absence of error
        """

        return self.table.update_item(
            Key={"documentId": document_id},
            AttributeUpdates={field: {"Value": str(datetime.datetime.utcnow()), "Action": "PUT"}},
        )

    def get_document(self, document_id: str) -> Mapping:
        """Get attributes for a given document

        Parameters
        ----------
        document_id : str
            document identifier

        Returns
        -------
        Mapping
            dictionary with attributes,
            it is `None` if there is no item that matches the document
        """

        response = self.table.get_item(Key={"documentId": document_id})

        if "Item" in response:
            return response["Item"]

        return None

    def delete_document(self, document_id: str) -> None:
        """Remove record associated with a specific document

        Parameters
        ----------
        document_id : str
            document to be removed
        """
        self.table.delete_item(Key={"documentId": document_id})

    def get_documents(self, next_token=None) -> Mapping:
        """Get values in the table (first 25 values only???)

        Note this function is never called

        Parameters
        ----------
        next_token : _type_, optional
            _description_, by default None

        Returns
        -------
        Mapping
            Documents, key `documents`
        """
        table = self.__resource__.Table(self._table_name)

        page_size = 25

        if next_token:
            response = table.scan(ExclusiveStartKey={"documentId": next_token}, Limit=page_size)
        else:
            response = table.scan(Limit=page_size)

        LOGGER.info(f"Response: {response}")

        data = []

        if "Items" in response:
            data = response["Items"]

        documents = {"documents": data}

        if "LastEvaluatedKey" in response:
            next_token = response["LastEvaluatedKey"]["documentId"]
            LOGGER.info(f"nexToken: {next_token}")
            documents["nextToken"] = next_token

        return documents
