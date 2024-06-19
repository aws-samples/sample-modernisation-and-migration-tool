
import json
import logging
import os
import sys
from typing import Any, Dict

import boto3
from aws_lambda_powertools.utilities.data_classes import event_source
from aws_lambda_powertools.utilities.typing import LambdaContext
from aws_lambda_powertools.utilities.validation import validator
from botocore.config import Config
from messaging.publishers.websocket import WebSocketPublisher
from messaging.service import MessageDeliveryService
from model.bedrock import create_bedrock_client
from utils.parsing import APIGatewayProxyEventV2WS
from utils.validation import INPUT_EVENT_VALIDATION_SCHEMA

# from model.streaming import BedrockStreamingCallback

# from utils.exceptions import CustomCatchValueError

LOGGER = logging.Logger("update_table", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)
S3_BUCKET = os.environ["BUCKET_NAME"]
S3_CLIENT = boto3.client("s3")

#########################
#         PARAMS
#########################

BEDROCK_ROLE_ARN = os.environ["BEDROCK_ROLE_ARN"]
BEDROCK_REGION = os.environ["BEDROCK_REGION"]
BEDROCK_CONFIG = Config(connect_timeout=60, read_timeout=300, retries={"max_attempts": 10})

# path where we cache json response data
account_id = boto3.client("sts").get_caller_identity()["Account"]
stack_name = "centrica-emails"
cache_bucket = f"{stack_name.lower()}-data-{account_id}"
cache_prefix = "cached_data/llm_response_cache"
input_prefix = "inputs"


#########################
#         CLIENTS
#########################

dynamodb = boto3.resource("dynamodb")
POSSIBLE_ATTRIBUTES_TABLE = dynamodb.Table(os.environ["POSSIBLE_ATTRIBUTES_TABLE_NAME"])
REQUIRED_ATTRIBUTES_TABLE = dynamodb.Table(os.environ["REQUIRED_ATTRIBUTES_TABLE_NAME"])
RESPONSE_INSTRUCTIONS_TABLE = dynamodb.Table(os.environ["RESPONSE_INSTRUCTIONS_TABLE_NAME"])
FEW_SHOT_TABLE = dynamodb.Table(os.environ["FEW_SHOT_TABLE_NAME"])
BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG)

def create_values(col, key, value):
    ret_str = "{"
    for idx in range(len(col)):
        ret_str += f'"{col[idx][key]}":"{col[idx][value]}",'
    return ret_str[:-1]+"}"

def create_few_shot_values(col, key, value):
    ret_str = "Human:"
    for idx in range(len(col)):
        ret_str += f"\n<example>\n<customer_email> \n{col[idx][key]}\n </customer_email> \n Output: \n {col[idx][value]}\n</example>\n"
    return ret_str

def create_instructions(col, value):
    ret_str = ""
    for idx in range(len(col)):
        ret_str += f"{idx+1}. {col[idx][value]}\n\n"
    return ret_str

def _lambda_handler(
    event: APIGatewayProxyEventV2WS,
    context: LambdaContext,
    message_service: MessageDeliveryService,
) -> Dict[str, Any]:

    ### PREPARATIONS

    # parse event
    try:
        # Event source: API Gateway
        body = event.json_body
    except TypeError:
        # Event source: Direct invocation
        #  -> Direct invocation body is already deserialized
        #  -> Access to event.json_body raises a TypeError
        body = event.body
    LOGGER.info(f"Received body: {body}")

    # intermediate message to the UI
    serialized_response_body = json.dumps(
        {
            "answer": "Updating dynamoDB table...",
            "type": "stream",
        }
    )
    message_service.post(payload=serialized_response_body)



    POSSIBLE_ATTRIBUTES_TABLE.update_item(
        Key={
            "category": body["category"]
        },
        UpdateExpression="set #colName= :at",
        ExpressionAttributeValues={
            ":at" : create_values(body["possible_attributes"], "name", "description")
        },
        ExpressionAttributeNames={
            "#colName" : "attributes"
        },
        ReturnValues="UPDATED_NEW"
    )

    LOGGER.info(f'json string: {create_values(body["possible_attributes"], "name", "description")}')


    REQUIRED_ATTRIBUTES_TABLE.update_item(
        Key={
            "category": body["category"]
        },
        UpdateExpression="set #colName= :at",
        ExpressionAttributeValues={
            ":at" : create_values(body["required_attributes"], "name", "description")
        },
        ExpressionAttributeNames={
            "#colName" : "attributes"
        },
        ReturnValues="UPDATED_NEW"
    )

    RESPONSE_INSTRUCTIONS_TABLE.update_item(
        Key={
            "category": body["category"]
        },
        UpdateExpression="set #colName= :inst",
        ExpressionAttributeValues={
            ":inst" : create_instructions(body["instructions"],"instructions"),
        },
        ExpressionAttributeNames={
            "#colName" : "instructions"
        },
        ReturnValues="UPDATED_NEW"
    )

    FEW_SHOT_TABLE.update_item(
        Key={
            "category": body["category"]
        },
        UpdateExpression="set #colName= :ex",
        ExpressionAttributeValues={
            ":ex" : create_few_shot_values(body["few_shot_examples"], "input", "output")
        },
        ExpressionAttributeNames={
            "#colName" : "examples"
        },
        ReturnValues="UPDATED_NEW"
    )


    serialized_response_body = json.dumps(
        {
            "outcome":"SUCCESS" ,
            "type": "message"
        }
    )
    message_service.post(payload=serialized_response_body)

@validator(inbound_schema=INPUT_EVENT_VALIDATION_SCHEMA)
@event_source(data_class=APIGatewayProxyEventV2WS)
def lambda_handler(event: APIGatewayProxyEventV2WS, context: LambdaContext) -> Dict[str, Any]:
    message_service = MessageDeliveryService()
    try:
        # Event source: API Gateway
        connection_id = event.request_context.connection_id
        if connection_id:
            LOGGER.info("Received WebSocket request: enabling WebSocket support")
            endpoint_url = f"https://{event.request_context.domain_name}/{event.request_context.stage}"
            message_service.attach(WebSocketPublisher(endpoint_url=endpoint_url, connection_id=connection_id))
    except KeyError:
        # Event source: Direct invocation
        #   -> Payloads are assumed not to feature a request_context field
        #   -> Access to connection_id raises a KeyError
        LOGGER.info("Received request from direct invocation")
    return _lambda_handler(event=event, context=context, message_service=message_service)
