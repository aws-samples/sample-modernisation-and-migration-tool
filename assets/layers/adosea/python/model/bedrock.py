"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""

from datetime import datetime, timezone

import boto3
import tiktoken
from requests_aws4auth import AWS4Auth

#########################
#        CONSTANTS
#########################

# https://aws.amazon.com/bedrock/pricing/
MODEL_COSTS = {
    "anthropic.claude-3-sonnet-20240229-v1:0": {
        "input_1000_tokens": 0.00300,
        "output_1000_tokens": 0.01500,
    },
    "anthropic.claude-3-haiku-20240307-v1:0": {
        "input_1000_tokens": 0.00025,
        "output_1000_tokens": 0.00125,
    },
    "anthropic.claude-v1": {
        "input_1000_tokens": 0.00800,
        "output_1000_tokens": 0.02400,
    },
    "anthropic.claude-v2": {
        "input_1000_tokens": 0.00800,
        "output_1000_tokens": 0.02400,
    },
    "anthropic.claude-v2:1": {
        "input_1000_tokens": 0.00800,
        "output_1000_tokens": 0.02400,
    },
    "anthropic.claude-instant-v1": {
        "input_1000_tokens": 0.00163,
        "output_1000_tokens": 0.00551,
    },
    "amazon.titan-text-lite-v1": {
        "input_1000_tokens": 0.0003,
        "output_1000_tokens": 0.0004,
    },
    "amazon.titan-text-express-v1": {
        "input_1000_tokens": 0.0008,
        "output_1000_tokens": 0.0016,
    },
    "ai21.j2-mid-v1": {"input_1000_tokens": 0.0125, "output_1000_tokens": 0.0125},
    "ai21.j2-ultra-v1": {"input_1000_tokens": 0.0188, "output_1000_tokens": 0.0188},
    "cohere.command-text-v14": {
        "input_1000_tokens": 0.0015,
        "output_1000_tokens": 0.0020,
    },
    "cohere.command-light-text-v14": {
        "input_1000_tokens": 0.0003,
        "output_1000_tokens": 0.0006,
    },
    "meta.llama2-13b-chat-v1": {
        "input_1000_tokens": 0.00075,
        "output_1000_tokens": 0.00100,
    },
    "meta.llama2-70b-chat-v1": {
        "input_1000_tokens": 0.00195,
        "output_1000_tokens": 0.00256,
    },
}


#########################
#        AWS Auth
#########################


def get_aws_auth():
    service = "es"
    boto3_session = boto3.Session()
    credentials = boto3_session.get_credentials()
    region = boto3_session.region_name

    return AWS4Auth(
        credentials.access_key,
        credentials.secret_key,
        region,
        service,
        session_token=credentials.token,
    )


#########################
#   BEDROCK CLIENT
#########################


def create_bedrock_client(bedrock_role_arn, bedrock_region, bedrock_config=None):
    if bedrock_role_arn != "None":
        sts_connection = boto3.client("sts")
        acct_bedrock = sts_connection.assume_role(
            RoleArn=bedrock_role_arn, RoleSessionName="cross_account_bedrock"
        )

        access_key = acct_bedrock["Credentials"]["AccessKeyId"]
        secret_key = acct_bedrock["Credentials"]["SecretAccessKey"]
        session_token = acct_bedrock["Credentials"]["SessionToken"]
        expiration = acct_bedrock["Credentials"]["Expiration"]

        # create service client using the assumed role credentials
        bedrock_client = boto3.client(
            service_name="bedrock-runtime",
            region_name=bedrock_region,
            # endpoint_url=f'https://bedrock.{bedrock_region}.amazonaws.com',
            config=bedrock_config,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            aws_session_token=session_token,
        )

    else:
        bedrock_client = boto3.client(
            service_name="bedrock-runtime",
            region_name=bedrock_region,
            config=bedrock_config,
        )

        expiration = None

    return bedrock_client, expiration


def verify_bedrock_client(expiration):
    if expiration is not None:
        now = datetime.now(timezone.utc)
        if (expiration - now).total_seconds() < 60:
            return False
    return True


#########################
#        HELPERS
#########################


def parse_json_string(text: str) -> str:
    try:
        text = text.split("{", 1)[1].rsplit("}", 1)[0].strip()
    except Exception:
        text = text.strip()

    if not text.startswith("{"):
        text = "{" + text

    if not text.endswith("}"):
        text = text + "}"

    return text


def parse_response(response: str, tag: str) -> str:
    """
    Parses and formats LLM response

    Parameters
    ----------
    response : str
        LLM answer
    tag : str
        Name of the XML tag to look for (without <>)

    Returns
    -------
    str
        Parsed LLM response
    """

    try:
        formatted_response = response.split(f"<{tag}>", maxsplit=1)[-1].rsplit(
            f"</{tag}>", maxsplit=1
        )[0]
    except Exception:
        formatted_response = response

    return formatted_response.strip()


def calculate_num_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """
    Return the number of tokens in a text string
    """
    encoding = tiktoken.get_encoding(encoding_name)
    return len(encoding.encode(text))


def calculate_bedrock_cost(
    model_id: str, num_input_tokens: int, num_output_tokens: int
) -> float:
    """
    Return the number of tokens in a text string
    """

    cost_per_1000_input_tokens = MODEL_COSTS[model_id]["input_1000_tokens"]
    cost_per_1000_output_tokens = MODEL_COSTS[model_id]["output_1000_tokens"]

    return (
        num_input_tokens / 1000 * cost_per_1000_input_tokens
        + num_output_tokens / 1000 * cost_per_1000_output_tokens
    )
