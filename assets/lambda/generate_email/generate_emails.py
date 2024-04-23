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
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain_community.chat_models import BedrockChat as Bedrock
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

# from Prompter import create_email_generation_prompt
# from model.streaming import BedrockStreamingCallback
from utils.parsing import APIGatewayProxyEventV2WS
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
MODEL_PARAMS_TABLE = dynamodb.Table(os.environ["MODEL_PARAMS_TABLE_NAME"])
BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG)

#########################
#     PROMPT TEMPLATE
#########################


def create_email_generation_prompt(email_type: str) -> PromptTemplate:
    """
    Create a prompt template for LLM
    email_type: str
        Type of email to generate

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    if email_type == "Meter Reading":
        PROMPT = """\n\nHuman: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to meter readings. I want you to generate 25 random and varied customer emails with queries related to meter readings. 

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Meter Reading Date: Date a meter reading took place, Meter Reading: Date a meter reading took place, Meter Number: Unique Identifier of the meter associated to the account']

Possible Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Address: Current Address related to the account, Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading, Multi-turn conversations: There may be multiple exchanges before an action is completed]

        \n\nAssistant:
"""  # noqa: E501
    # prompt template

    elif email_type == "Bill Requests":
        PROMPT = """Human: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to requesting copies of their usage bills. I want you to generate 25 random and varied customer emails with queries related to bill requests. The bills can be for Gas, Electricity or both.

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Bill as of Date: Bill in terms of payment due as of the date of the last invoice] 

Possible Attributes: 

[Address: Current Address related to the account, Multi-turn conversations: There may be multiple exchanges before an action is completed]
"""

    elif email_type == "Make Payments":
        PROMPT = """"Human: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to customers making a payment on their account. I want you to generate 25 random and varied customer emails with queries related to customers requesting to make a payment. The bills can be for Gas, Electricity or both.

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Amount Payable: The amount the user would like to pay towards their account/bill, Payment Method:The method of which they would like to complete the bill payment action (credit card, debit card)]

Possible Attributes: 

[Address: Current Address related to the account, Bill as of Date: Bill in terms of payment due as of the date of the last invoice,  Multi-turn conversations: There may be multiple exchanges before an action is completed, Payment details: The associated payment details for payment method they have detailed in the email]
"""
    else:
        PROMPT = """
        Human: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to customers making a payment on their account. I want you to generate 25 random and varied customer emails with queries related to customers informing British Gas of a home move.

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name, description and partner attribute separated by a colon e.g. Account Number: Unique Identifier related to the account:.

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Account Number:Unique Identifier related to the account:, Account Holder Name: Names associated with the account:, Moving out Date: The last day the user will need service at their current address:, Address: Current Address related to the account:]

Possible Attributes:

[New Address: The address the user will be moving to that will also require service: Moving in Date, Moving in Date:The first day the user will require service at their new address: New Address, Multi-turn conversations: There may be multiple exchanges before an action is completed:]

        """
    return PromptTemplate(
        template=PROMPT,
        input_variables=[],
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
    email_type = body["email_type"]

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
            # top_p=(fixed_params["TOP_P"] if fixed_params.get("TOP_P") is not None else TOP_P),
            # top_k=(fixed_params["TOP_K"] if fixed_params.get("TOP_K") is not None else TOP_K),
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
    llm = Bedrock(
        client=BEDROCK_CLIENT,
        model_id=model_id,
        model_kwargs=model_params.to_dict(),
        # streaming=True,
        # callbacks=[streaming_callback],
    )

    email_prompt = create_email_generation_prompt(email_type=email_type)
    prompt_template = PromptTemplate(
        template=email_prompt,
        input_variables=["history"],
    )

    # send to LLM
    llm_chain = LLMChain(llm=llm, prompt=prompt_template, verbose=True)

    llm_response = llm_chain({"history": customer_email})

    email_llm_answer = parse_response(llm_response["text"], tag="summary")
    LOGGER.info(f"LLM answer for time series prompt: {email_llm_answer}")
    stock_movement_event = parse_response(llm_response["text"], tag="sentence")
    LOGGER.info(f"LLM answer for time series prompt - single sentence: {stock_movement_event}")

    # update tokens counter
    num_input_tokens = calculate_num_tokens(email_prompt)
    num_output_tokens = calculate_num_tokens(email_llm_answer)
    total_cost += calculate_bedrock_cost(model_id, num_input_tokens, num_output_tokens)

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
