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

    # copy query
    # {'email_params': {'user_processed_data': '{"Week":{"0":"2015-12-07\\/2015-12-13","1":"2015-12-14\\/2015-12-20","2":"2015-12-21\\/2015-12-27","3":"2015-12-28\\/2016-01-03","4":"2016-01-04\\/2016-01-10","5":"2016-01-11\\/2016-01-17","6":"2016-01-18\\/2016-01-24","7":"2016-01-25\\/2016-01-31","8":"2016-02-01\\/2016-02-07","9":"2016-02-08\\/2016-02-14","10":"2016-02-15\\/2016-02-21","11":"2016-02-22\\/2016-02-28","12":"2016-02-29\\/2016-03-06","13":"2016-03-07\\/2016-03-13","14":"2016-03-14\\/2016-03-20","15":"2016-03-21\\/2016-03-27","16":"2016-03-28\\/2016-04-03","17":"2016-04-04\\/2016-04-10","18":"2016-04-11\\/2016-04-17","19":"2016-04-18\\/2016-04-24","20":"2016-04-25\\/2016-05-01","21":"2016-05-02\\/2016-05-08","22":"2016-05-09\\/2016-05-15","23":"2016-05-16\\/2016-05-22","24":"2016-05-23\\/2016-05-29","25":"2016-05-30\\/2016-06-05","26":"2016-06-06\\/2016-06-12","27":"2016-06-13\\/2016-06-19","28":"2016-06-20\\/2016-06-26","29":"2016-06-27\\/2016-07-03"},"AInfluenza":{"0":9,"1":7,"2":5,"3":6,"4":8,"5":9,"6":10,"7":13,"8":14,"9":22,"10":28,"11":35,"12":42,"13":51,"14":39,"15":34,"16":28,"17":22,"18":20,"19":16,"20":14,"21":11,"22":9,"23":8,"24":6,"25":5,"26":5,"27":4,"28":3,"29":3},"AcuteBronchitis":{"0":64,"1":63,"2":62,"3":79,"4":94,"5":74,"6":79,"7":76,"8":80,"9":78,"10":76,"11":88,"12":83,"13":100,"14":82,"15":86,"16":78,"17":70,"18":61,"19":62,"20":55,"21":58,"22":58,"23":54,"24":47,"25":46,"26":47,"27":47,"28":47,"29":48},"BodyTemperature":{"0":71,"1":65,"2":53,"3":56,"4":70,"5":66,"6":68,"7":72,"8":69,"9":72,"10":72,"11":75,"12":71,"13":73,"14":65,"15":66,"16":62,"17":68,"18":68,"19":64,"20":64,"21":58,"22":59,"23":58,"24":53,"25":50,"26":49,"27":48,"28":51,"29":49}}', 'lookback_periods': 30}, 'write_json_s3': False, 'model_params': {'model_id': 'anthropic.claude-instant-v1', 'embedding_model': 'Cohere Embed', 'weight_llm': 0.7, 'output_length': 1000, 'temperature': 0.0}}

    email_params = body["email_params"]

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
