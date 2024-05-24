
import json
import logging
import os
import sys
from typing import Any, Dict

import boto3
import docx2txt
import nltk
from aws_lambda_powertools.utilities.data_classes import event_source
from aws_lambda_powertools.utilities.typing import LambdaContext
from aws_lambda_powertools.utilities.validation import validator
from botocore.config import Config
from messaging.publishers.websocket import WebSocketPublisher
from messaging.service import MessageDeliveryService
from PIL import ImageFile
from utils.parsing import APIGatewayProxyEventV2WS
from utils.validation import INPUT_EVENT_VALIDATION_SCHEMA

# from model.streaming import BedrockStreamingCallback

# from utils.exceptions import CustomCatchValueError

LOGGER = logging.Logger("rekognition", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)
S3_BUCKET = os.environ["BUCKET_NAME"]
S3_CLIENT = boto3.client("s3")
REKOGNITION_CLIENT = boto3.client("rekognition")
NLTK_DATA = "/tmp/nltk_data"
ImageFile.LOAD_TRUNCATED_IMAGES = True

nltk.download("punkt", download_dir=NLTK_DATA)
nltk.download("averaged_perceptron_tagger", download_dir=NLTK_DATA)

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
            "answer": "Preparing to start generation...",
            "type": "stream",
        }
    )
    message_service.post(payload=serialized_response_body)

    file_name = body["file_name"]
    #file_key = f"{PREFIX_PROCESSED}/{file_name.split('/', 1)[-1].rsplit('.')[0]}.txt"

    local_file_path = f"/tmp/{file_name.split('/', 1)[-1]}"
    img_file_path = "/tmp/img/"
    S3_CLIENT.download_file(S3_BUCKET, file_name, local_file_path)

    docx2txt.process(local_file_path, img_file_path)
    image_labels = ""


    for img in os.listdir(img_file_path):
        image = open(img_file_path + img, "rb").read()

        try:
            response = REKOGNITION_CLIENT.detect_labels(Image={"Bytes": image})
            LOGGER.info(f"Response: {response}")
            {
                "statusCode": 200,
                "body": json.dumps(response)
            }
            labels = [label["Name"] for label in response["Labels"]]
            LOGGER.info(f"Labels found:{labels}")
            image_labels += " ".join(labels)
        except:
            pass

    serialized_response_body = json.dumps(
        {
            "image_labels": labels,
            "type": "message",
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
