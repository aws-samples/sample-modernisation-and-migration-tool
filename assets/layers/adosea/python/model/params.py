"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""

from dataclasses import asdict, dataclass
from enum import Enum


@dataclass
class BedrockParams:
    max_tokens: int
    stop_sequences: list
    temperature: float
    top_p: float
    top_k: float


class ModelSpecificParams:
    __titan_mapping__ = {
        "max_tokens": "maxTokenCount",
        "stop_sequences": "stopSequences",
        "temperature": "temperature",
        "top_p": "topP",
    }
    __anthropic_mapping__ = {
        "max_tokens": "max_tokens_to_sample",
        "stop_sequences": "stop_sequences",
        "temperature": "temperature",
        "top_p": "top_p",
        "top_k": "top_k",
    }
    __anthropic_c3_mapping__ = {
        "max_tokens": "max_tokens",
        "temperature": "temperature",
        "stop_sequences": "stop_sequences",
        "top_k": "top_k",
    }
    __anthropic_c4_5_mapping__ = {
        "max_tokens": "max_tokens",
        "temperature": "temperature",
        "stop_sequences": "stop_sequences",
        "top_k": "top_k",
    }
    __ai21_mapping__ = {
        "max_tokens": "maxTokens",
        "stop_sequences": "stopSequences",
        "temperature": "temperature",
        "top_p": "topP",
    }
    __cohere_mapping__ = {
        "max_tokens": "max_tokens",
        "stop_sequences": "stop_sequences",
        "temperature": "temperature",
        "top_p": "p",
        "top_k": "k",
    }
    __llama_mapping__ = {
        "max_tokens": "max_gen_len",
        "temperature": "temperature",
        "top_p": "top_p",
    }
    __maps__ = {
        "global.anthropic.claude-sonnet-4-5-20250929-v1:0": __anthropic_c4_5_mapping__,
        "global.anthropic.claude-opus-4-5-20251101-v1:0": __anthropic_c4_5_mapping__,
        "us.anthropic.claude-sonnet-4-20250514-v1:0": __anthropic_c4_5_mapping__,
        "anthropic.claude-3-5-sonnet-20241022-v2:0": __anthropic_c3_mapping__,
        "anthropic.claude-3-5-sonnet-20240620-v1:0": __anthropic_c3_mapping__,
        "anthropic.claude-3-sonnet-20240229-v1:0": __anthropic_c3_mapping__,
        "anthropic.claude-3-opus-20240229-v1:0": __anthropic_c3_mapping__,
        "anthropic.claude-3-haiku-20240307-v1:0": __anthropic_c3_mapping__,
        "anthropic.claude-v2:1": __anthropic_mapping__,
        "anthropic.claude-v2": __anthropic_mapping__,
        "anthropic.claude-v1": __anthropic_mapping__,
        "anthropic.claude-instant-v1": __anthropic_mapping__,
        "amazon.titan-text-express-v1": __titan_mapping__,
        "amazon.titan-text-lite-v1": __titan_mapping__,
        "ai21.j2-ultra-v1": __ai21_mapping__,
        "ai21.j2-mid-v1": __ai21_mapping__,
        "cohere.command-text-v14": __cohere_mapping__,
        "cohere.command-light-text-v14": __cohere_mapping__,
        "meta.llama2-13b-chat-v1": __llama_mapping__,
        "meta.llama2-70b-chat-v1": __llama_mapping__,
    }

    def __init__(self, params: BedrockParams, model_id: str):
        self._params = params
        self._mapping = self.__maps__[model_id]

    def to_dict(self) -> dict:
        return_dict = {}
        for elem_k, elem_val in asdict(self._params).items():
            try:
                return_dict[self._mapping[elem_k]] = elem_val
            except KeyError:
                pass
        return return_dict


##############################
#   Load params from DynamoDB
##############################

Action = Enum("Action", ["RAG", "SUMMARY"])


def get_provider(model_id: str) -> str:
    parts = model_id.split(".")
    return parts[1] if len(parts) == 3 else parts[0]


def load_model_params(action: Action, model_id: str, logger):
    """
    Load the model parameters from dynamo db table.

    Parameters
    ----------
    action : str
        Used to retrieve the Possible values: chat, qa, rag, summary
    model_id : str
        model_id. Examples: ai21.j2-grande-instruct
    logger : logging.Logger
        logger
    Returns
    -------
    dict
        model parameters (LLM parameters and prompt)
    """

    logger.info(f"MODEL_ID: {model_id}.")
    fixed_params = {
        "TEMPERATURE_DEFAULT": 0.0,
        "ANSWER_LENGTH_DEFAULT": 500,
        "DOC_LENGTH_DEFAULT": 1000,
        "STOP_WORDS": ["\n\nHuman:"],
        "TOP_K": 1,
        "TOP_P": 0,
    }
    return fixed_params
