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

import aiohttp
import boto3
import streamlit as st

# constants
API_URI = os.environ.get("API_URI")
WS_API_URI = os.environ.get("WS_API_URI")
WS_SSL = (os.environ.get("WS_SSL", "True")) == "True"
BEDROCK_REGION = os.environ.get("BEDROCK_REGION")
account_id = boto3.client("sts").get_caller_identity()["Account"]
EMAIL_GEN_LAMBDA_NAME = os.environ.get("EMAIL_GEN_LAMBDA_NAME")
stack_name = "kbc-kate"
cache_bucket = f"{stack_name.lower()}-data-{account_id}"
output_prefix = "email"

DEFAULT_NEGATIVE_ANSWER_QUESTION = "Could not answer based on the provided documents. Please rephrase your question, reduce the relevance threshold, or ask another question."  # noqa: E501
DEFAULT_NEGATIVE_ANSWER_SUMMARY = "Could not summarize the document."  # noqa: E501
LOGGER = logging.Logger("Invoke-GenA-API", level=logging.DEBUG)


async def invoke_generation(  # noqa: C901
    access_token: str,
    input_code: str,
    input_coding_language: str,
    output_coding_language: str,
    instructions: str,
    few_shot_examples: str,
    action: str,
    model_id: str = "anthropic.claude-v2",
    embedding_model: str = "Cohere Embed",
    weight_llm: float = 0.7,
    output_length: int = 20000,
    temperature: float = 0.0,
) -> str:
    """
    Invoke text generation via websocket API

    Parameters
    ----------
    customer_email : str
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
    streaming_placeholder = st.empty()  # container to display streamed response while generation is running
    data = {
        "input_code": input_code,
        "input_coding_language": input_coding_language,
        "output_coding_language": output_coding_language,
        "instructions": instructions,
        "few_shot_examples": few_shot_examples,
        "model_params": {
            "model_id": model_id,
            "embedding_model": embedding_model,
            "weight_llm": weight_llm,
            "output_length": output_length,
            "temperature": temperature,
        },
        "action": action,
    }

    params = {"action": "generate", "data": data}
    headers = {"Authorization": access_token}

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
                print(f"Received message: {msg.data}")
                if msg.type == aiohttp.WSMsgType.TEXT:
                    msg_data = json.loads(msg.data)
                    if "message" in msg_data and msg_data["message"] == "Internal server error":
                        st.session_state["llm_code_response"] = "ERROR: Internal server error."
                        await ws.close()
                        print("Close Websocket")
                        break

                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                    if "type" in msg_data and msg_data["type"] == "message":
                        print(f"message response: {msg_data}")
                        if "llm_code_response" in msg_data:
                            st.session_state["llm_code_response"] = msg_data["llm_code_response"]

                        if "action" in msg_data and msg_data["action"] == "close":
                            await ws.close()
                            print("Close Websocket")
                            break
                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                elif msg.type == aiohttp.WSMsgType.ERROR:
                    break


async def run_validation(  # noqa: C901
    access_token: str,
    input_code: str,
    input_coding_language: str,
    output_coding_language: str,
    instructions: str,
    few_shot_examples: str,
    action: str,
    model_id: str = "anthropic.claude-v2",
    embedding_model: str = "Cohere Embed",
    weight_llm: float = 0.7,
    output_length: int = 20000,
    temperature: float = 0.0,
) -> str:
    """
    Invoke text generation via websocket API

    Parameters
    ----------
    customer_email : str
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
    streaming_placeholder = st.empty()  # container to display streamed response while generation is running
    data = {
        "input_code": input_code,
        "input_coding_language": input_coding_language,
        "output_coding_language": output_coding_language,
        "instructions": instructions,
        "few_shot_examples": few_shot_examples,
        "model_params": {
            "model_id": model_id,
            "embedding_model": embedding_model,
            "weight_llm": weight_llm,
            "output_length": output_length,
            "temperature": temperature,
        },
        "action": action,
    }

    params = {"action": "generate", "data": data}
    headers = {"Authorization": access_token}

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
                print(f"Received message: {msg.data}")
                if msg.type == aiohttp.WSMsgType.TEXT:
                    msg_data = json.loads(msg.data)
                    if "message" in msg_data and msg_data["message"] == "Internal server error":
                        st.session_state["llm_code_response"] = "ERROR: Internal server error."
                        await ws.close()
                        print("Close Websocket")
                        break

                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                    if "type" in msg_data and msg_data["type"] == "message":
                        print(f"message response: {msg_data}")
                        if "llm_code_response" in msg_data:
                            st.session_state["llm_code_response"] = msg_data["llm_code_response"]

                        if "action" in msg_data and msg_data["action"] == "close":
                            await ws.close()
                            print("Close Websocket")
                            break
                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                elif msg.type == aiohttp.WSMsgType.ERROR:
                    break


async def invoke_similarity(  # noqa: C901
    access_token: str,
    input_code: str,
    input_coding_language: str,
    output_coding_language: str,
    instructions: str,
    few_shot_examples: str,
    action: str,
    model_id: str = "anthropic.claude-v2",
    embedding_model: str = "Cohere Embed",
    weight_llm: float = 0.7,
    output_length: int = 20000,
    temperature: float = 0.0,
) -> str:
    """
    Invoke text generation via websocket API

    Parameters
    ----------
    customer_email : str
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
    streaming_placeholder = st.empty()  # container to display streamed response while generation is running
    data = {
        "input_code": input_code,
        "input_coding_language": input_coding_language,
        "output_coding_language": output_coding_language,
        "instructions": instructions,
        "few_shot_examples": few_shot_examples,
        "model_params": {
            "model_id": model_id,
            "embedding_model": embedding_model,
            "weight_llm": weight_llm,
            "output_length": output_length,
            "temperature": temperature,
        },
        "action": action,
    }

    params = {"action": "generate", "data": data}
    headers = {"Authorization": access_token}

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
                print(f"Received message: {msg.data}")
                if msg.type == aiohttp.WSMsgType.TEXT:
                    msg_data = json.loads(msg.data)
                    if "message" in msg_data and msg_data["message"] == "Internal server error":
                        st.session_state["llm_code_response"] = "ERROR: Internal server error."
                        await ws.close()
                        print("Close Websocket")
                        break

                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                    if "type" in msg_data and msg_data["type"] == "message":
                        print(f"message response: {msg_data}")
                        if "llm_code_response" in msg_data:
                            st.session_state["llm_code_response"] = msg_data["llm_code_response"]

                        if "action" in msg_data and msg_data["action"] == "close":
                            await ws.close()
                            print("Close Websocket")
                            break
                    if "type" in msg_data and msg_data["type"] == "stream":
                        with streaming_placeholder.container():
                            st.markdown(msg_data["answer"])

                elif msg.type == aiohttp.WSMsgType.ERROR:
                    break
