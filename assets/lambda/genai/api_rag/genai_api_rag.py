"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Lambda that performs email response generation
"""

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
import pandas as pd
from aws_lambda_powertools.utilities.data_classes import event_source
from aws_lambda_powertools.utilities.typing import LambdaContext
from aws_lambda_powertools.utilities.validation import validator
from botocore.config import Config
from langchain.chains import LLMChain
from langchain.llms.bedrock import Bedrock
from langchain.prompts import PromptTemplate
from messaging.publishers.websocket import WebSocketPublisher
from messaging.service import MessageDeliveryService
from model.bedrock import (
    calculate_bedrock_cost,
    calculate_num_tokens,
    create_bedrock_client,
    parse_response,
    verify_bedrock_client,
)
from model.params import Action, BedrockParams, ModelSpecificParams, load_model_params

# from model.streaming import BedrockStreamingCallback
from utils import prompter
from utils.parsing import APIGatewayProxyEventV2WS
from utils.time_series import calculate_generic_key_stats, format_timeseries_df
from utils.validation import INPUT_EVENT_VALIDATION_SCHEMA

# from utils.exceptions import CustomCatchValueError

LOGGER = logging.Logger("Email-Generation", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)


#########################
#         PARAMS
#########################

BEDROCK_ROLE_ARN = os.environ["BEDROCK_ROLE_ARN"]
BEDROCK_REGION = os.environ["BEDROCK_REGION"]
BEDROCK_CONFIG = Config(
    connect_timeout=60, read_timeout=300, retries={"max_attempts": 10}
)

# path where we cache json response data
account_id = boto3.client("sts").get_caller_identity()["Account"]
stack_name = "kbc-kate"
cache_bucket = f"{stack_name.lower()}-data-{account_id}"
cache_prefix = "cached_data/llm_response_cache"
input_prefix = "inputs"

#########################
#         CLIENTS
#########################

dynamodb = boto3.resource("dynamodb")
MODEL_PARAMS_TABLE = dynamodb.Table(os.environ["MODEL_PARAMS_TABLE_NAME"])
BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(
    BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG
)


#########################
#        HANDLER
#########################


# ruff: noqa: C901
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
    time_start = time.time()
    total_cost = 0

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

    customer_email = body["customer_email"]

    # get fixed model params
    model_id = body["model_params"]["model_id"]
    fixed_params = load_model_params(
        action=Action.RAG,
        model_id=model_id,
        model_params_table=MODEL_PARAMS_TABLE,
        logger=LOGGER,
    )

    # load variable model params
    model_params = ModelSpecificParams(
        model_id=model_id,
        params=BedrockParams(
            max_tokens=body["model_params"]["output_length"],
            stop_sequences=fixed_params["STOP_WORDS"],
            temperature=body["model_params"]["temperature"],
            top_p=(
                fixed_params["TOP_P"]
                if fixed_params.get("TOP_P") is not None
                else TOP_P
            ),
            top_k=(
                fixed_params["TOP_K"]
                if fixed_params.get("TOP_K") is not None
                else TOP_K
            ),
        ),
    )
    LOGGER.info(f"MODEL_PARAMS: {model_params.to_dict()}")

    # define bedrock client for embedding model and llm later
    global BEDROCK_CLIENT, EXPIRATION
    if not verify_bedrock_client(EXPIRATION):
        LOGGER.info("Bedrock client expired, will refresh token.")
        BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(
            BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG
        )

    # set up LLM
    LOGGER.info("Using Bedrock LLM.")
    # LLM with the user-selected model ID
    # streaming_callback = BedrockStreamingCallback(message_service=message_service)
    llm = Bedrock(
        client=BEDROCK_CLIENT,
        model_id=model_id,
        model_kwargs=model_params.to_dict(),
        # streaming=True,
        # callbacks=[streaming_callback],
    )

    email_prompt = prompter.create_email_generation_prompt()
    prompt_template = PromptTemplate(
        template=email_prompt,
        input_variables=["history"],
    )

    # send to LLM
    llm_chain = LLMChain(llm=llm, prompt=prompt_template, verbose=True)

    llm_response = llm_chain({"history": conversation_history})

    email_llm_answer = parse_response(llm_response["text"], tag="summary")
    LOGGER.info(f"LLM answer for time series prompt: {email_llm_answer}")
    stock_movement_event = parse_response(llm_response["text"], tag="sentence")
    LOGGER.info(
        f"LLM answer for time series prompt - single sentence: {stock_movement_event}"
    )

    # update tokens counter
    num_input_tokens = calculate_num_tokens(email_prompt)
    num_output_tokens = calculate_num_tokens(email_llm_answer)
    total_cost += calculate_bedrock_cost(model_id, num_input_tokens, num_output_tokens)

    # intermediate message to the UI
    serialized_response_body = json.dumps(
        {
            "answer": f"Time series analysis summary is ready.\n\n{llm_email}",
            "type": "stream",
        }
    )
    message_service.post(payload=serialized_response_body)

    ##### 9. FINAL RESPONSE #####

    # time/token counters
    total_time = int(time.time() - time_start)  # in seconds
    stats = {
        "generation_time": total_time,
        "generation_cost": total_cost,
    }
    LOGGER.info(stats)

    # response
    serialized_response_body = json.dumps(
        {
            "email": email_llm_answer,
            "generation_stats": stats,
            "type": "message",
            "action": "close",
        }
    )
    message_service.post(payload=serialized_response_body)


@validator(inbound_schema=INPUT_EVENT_VALIDATION_SCHEMA)
@event_source(data_class=APIGatewayProxyEventV2WS)
def lambda_handler(
    event: APIGatewayProxyEventV2WS, context: LambdaContext
) -> Dict[str, Any]:
    message_service = MessageDeliveryService()
    try:
        # Event source: API Gateway
        connection_id = event.request_context.connection_id
        if connection_id:
            LOGGER.info("Received WebSocket request: enabling WebSocket support")
            endpoint_url = f"https://{event.request_context.domain_name}/{event.request_context.stage}"
            message_service.attach(
                WebSocketPublisher(
                    endpoint_url=endpoint_url, connection_id=connection_id
                )
            )
    except KeyError:
        # Event source: Direct invocation
        #   -> Payloads are assumed not to feature a request_context field
        #   -> Access to connection_id raises a KeyError
        LOGGER.info("Received request from direct invocation")
    return _lambda_handler(
        event=event, context=context, message_service=message_service
    )
