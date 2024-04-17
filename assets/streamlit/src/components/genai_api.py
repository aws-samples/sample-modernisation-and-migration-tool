"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Helper functions for API calls through API Gateway and/or Websocket API
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime

import aiohttp
import boto3
import streamlit as st

from .s3_utils import S3Helper

# constants
API_URI = os.environ.get("API_URI")
WS_API_URI = os.environ.get("WS_API_URI")
WS_SSL = (os.environ.get("WS_SSL", "True")) == "True"
BEDROCK_REGION = os.environ.get("BEDROCK_REGION")
account_id = boto3.client("sts").get_caller_identity()["Account"]
stack_name = "kbc-kate"
cache_bucket = f"{stack_name.lower()}-data-{account_id}"
output_prefix = "email_params"

DEFAULT_NEGATIVE_ANSWER_QUESTION = "Could not answer based on the provided documents. Please rephrase your question, reduce the relevance threshold, or ask another question."  # noqa: E501
DEFAULT_NEGATIVE_ANSWER_SUMMARY = "Could not summarize the document."  # noqa: E501
LOGGER = logging.Logger("Invoke-GenA-API", level=logging.DEBUG)


async def invoke_generation(  # noqa: C901
    access_token: str,
    email_params: dict,
    model_id: str = "anthropic.claude-v2",
    embedding_model: str = "Cohere Embed",
    weight_llm: float = 0.7,
    output_length: int = 8000,
    temperature: float = 0.0,
    write_json_s3: bool = False,
) -> str:
    """
    Invoke text generation via websocket API

    Parameters
    ----------
    email_params : dict
        Dictionary with the selected email parameters
    model_id : int
        ID of the language model, by default "anthropic.claude-v2"
    access_token : str
        Access token
    answer_length : int, optional
        Max length of the model answer, by default 1000
    temperature : float, optional
        Model inference temperature, by default 0.0
    """
    streaming_placeholder = (
        st.empty()
    )  # container to display streamed response while generation is running
    LOGGER.log(logging.DEBUG, (f"write_json_s3={write_json_s3}"))

    if write_json_s3:
        with streaming_placeholder.container():
            st.markdown("Generating email...")
        ## write the payload to S3 instead of sending it through the WS
        try:
            LOGGER.log(
                logging.DEBUG, ("Saving email_params data to S3 for evaluation phase")
            )
            inputs = json.dumps(email_params)
            file_name = (
                f"email_params_{datetime.now().strftime('%Y-%m-%d-%H-%M-%S')}.json"
            )
            print(f"file name: {file_name}")
            S3Helper.writeToS3(
                inputs,
                cache_bucket,
                os.path.join(output_prefix, file_name),
                BEDROCK_REGION,
            )
            print(f"Saved data to file name: {file_name}")
            email_params = file_name
        except Exception as e:
            print(f"Encountered an exception: {e}")

    data = {
        "email_params": email_params,
        "write_json_s3": write_json_s3,
        "model_params": {
            "model_id": model_id,
            "embedding_model": embedding_model,
            "weight_llm": weight_llm,
            "output_length": output_length,
            "temperature": temperature,
        },
    }

    params = {"action": "rag", "data": data}
    headers = {"Authorization": access_token}

    response_type = "llm_email"
    async with aiohttp.ClientSession(trust_env=True) as session:
        print(f"Connecting to {WS_API_URI}")
        async with session.ws_connect(
            WS_API_URI,
            headers=headers,
            ssl=WS_SSL,
        ) as ws:
            print(f"Connected to: {WS_API_URI}")
            print(f"Request parameters: {params}")
            send = ws.send_json(params)
            await send
            print("Waiting for messages")
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    msg_data = json.loads(msg.data)
                    if (
                        "message" in msg_data
                        and msg_data["message"] == "Internal server error"
                    ):
                        st.session_state[response_type] = (
                            "ERROR: Internal server error."
                        )
                        await ws.close()
                        print("Close Websocket")
                        break

                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                    if "type" in msg_data and msg_data["type"] == "message":
                        st.session_state[response_type] = msg_data["answer"]
                        for var in [
                            "ts_json",
                            "ts_summary",
                            "key_stats_vectors",
                            "generation_stats",
                        ]:
                            if var in msg_data:
                                st.session_state[var] = msg_data[var]
                        if "action" in msg_data and msg_data["action"] == "close":
                            await ws.close()
                            print("Close Websocket")
                            break
                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                elif msg.type == aiohttp.WSMsgType.ERROR:
                    break
