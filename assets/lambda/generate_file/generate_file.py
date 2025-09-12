#########################
#   LIBRARIES & LOGGER
#########################

import json
import logging
import os
import sys
import time
from typing import Any, Dict

import boto3
from aws_lambda_powertools.utilities.data_classes import event_source
from aws_lambda_powertools.utilities.typing import LambdaContext
from aws_lambda_powertools.utilities.validation import validator
from botocore.config import Config
from generation_utils import clean_response
from langchain.chains import LLMChain
from langchain_aws import ChatBedrock
from messaging.publishers.websocket import WebSocketPublisher
from messaging.service import MessageDeliveryService
from model.bedrock import create_bedrock_client, verify_bedrock_client
from model.params import Action, BedrockParams, ModelSpecificParams, load_model_params, get_provider
from prompter import convert_file_prompt, update_file_prompt

# from model.streaming import BedrockStreamingCallback
from utils.parsing import APIGatewayProxyEventV2WS
from utils.validation import INPUT_EVENT_VALIDATION_SCHEMA

# from utils.exceptions import CustomCatchValueError

LOGGER = logging.Logger("Code-Generation", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)
# S3_BUCKET = os.environ["BUCKET_NAME"]
# S3_CLIENT = boto3.client("s3")
S3 = boto3.resource("s3")


#########################
#         PARAMS
#########################

BEDROCK_ROLE_ARN = os.environ["BEDROCK_ROLE_ARN"]
BEDROCK_REGION = os.environ["BEDROCK_REGION"]
BEDROCK_CONFIG = Config(connect_timeout=60, read_timeout=300, retries={"max_attempts": 10})

# path where we cache json response data
account_id = boto3.client("sts").get_caller_identity()["Account"]
stack_name = "code-converter"
cache_bucket = f"{stack_name.lower()}-data-{account_id}"
cache_prefix = "cached_data/llm_response_cache"
input_prefix = "inputs"


#########################
#         CLIENTS
#########################

BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG)

#########################
#        HANDLER
#########################


def _lambda_handler(
    event: APIGatewayProxyEventV2WS,
    context: LambdaContext,
    message_service: MessageDeliveryService,
) -> Dict[str, Any]:
    """
    Lambda handler
    """

    ### PREPARATIONS

    # counters
    time.time()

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

    input_code = body["input_code"]
    LOGGER.info(f"input_code:{input_code}")
    input_language = body["input_coding_language"]
    output_language = body["output_coding_language"]
    action = body["action"]  # could be "generate_email" or "read_meters"
    # in case of read meters, the response should be value = st.session_state["meter_images"][filename]

    # get fixed model params
    model_id = body["model_params"]["model_id"]
    fixed_params = load_model_params(
        action=Action.RAG,
        model_id=model_id,
        logger=LOGGER,
    )

    # load variable model params
    model_params = ModelSpecificParams(
        model_id=model_id,
        params=BedrockParams(
            max_tokens=body["model_params"]["output_length"],
            stop_sequences=fixed_params["STOP_WORDS"],
            temperature=body["model_params"]["temperature"],
            top_p=(fixed_params["TOP_P"] if fixed_params.get("TOP_P") is not None else 1),
            top_k=(fixed_params["TOP_K"] if fixed_params.get("TOP_K") is not None else 0),
        ),
    )
    LOGGER.info(f"MODEL_PARAMS: {model_params.to_dict()}")

    # define bedrock client for embedding model and llm later
    global BEDROCK_CLIENT, EXPIRATION
    if not verify_bedrock_client(EXPIRATION):
        LOGGER.info("Bedrock client expired, will refresh token.")
        BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG)

    # set up LLM
    LOGGER.info("Using Bedrock LLM.")
    # LLM with the user-selected model ID
    # streaming_callback = BedrockStreamingCallback(message_service=message_service)
    
    llm = ChatBedrock(
        client=BEDROCK_CLIENT,
        model_id=model_id,
        model_kwargs=model_params.to_dict(),
        provider=get_provider(model_id),
        # streaming=True,
        # callbacks=[streaming_callback],
    )

    input_variables = {
        "input_code": input_code,
        "input_language": input_language,
        "output_language": output_language,
    }

    instructions_flag = False
    few_shots_flag = False
    template_flag = False

    if body["instructions"].strip():
        instructions_flag = True
        input_variables["instructions"] = body["instructions"]

    if body["few_shot_examples"].strip():
        few_shots_flag = True
        input_variables["examples"] = body["few_shots"]

    if body.get("template", "").strip():
        template_flag = True
        input_variables["template"] = body["template"]

    if body["action"] == "update conversion":
        input_variables["error_message"] = body["error_message"]
        input_variables["original_conversion"] = body["generated_file"]

        prompt = update_file_prompt(instructions_flag=instructions_flag, few_shots_flag=few_shots_flag, template_flag=template_flag)
        llm_chain = LLMChain(llm=llm, prompt=prompt, verbose=True)

        llm_response = llm_chain(input_variables)

        LOGGER.info(f"updated response: {clean_response(llm_response['text'], '<thinking>', '</thinking>')}")

        response = clean_response(llm_response["text"], "<output>", "</output>")

    else:
        prompt = convert_file_prompt(instructions_flag=instructions_flag, few_shots_flag=few_shots_flag, template_flag=template_flag)
        llm_chain = LLMChain(llm=llm, prompt=prompt, verbose=True)

        llm_response = llm_chain(input_variables)

        LOGGER.info(f"re-run response: {clean_response(llm_response['text'], '<thinking>', '</thinking>')}")

        response = clean_response(llm_response["text"], "<output>", "</output>")

    # response
    serialized_response_body = json.dumps(
        {
            "llm_response": response,
            "type": "message",
            "action": "close",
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
