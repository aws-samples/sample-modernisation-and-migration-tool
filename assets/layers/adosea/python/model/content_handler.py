"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
from __future__ import annotations

import json
from typing import Dict

from langchain.llms.sagemaker_endpoint import LLMContentHandler


class DjlContentHandler(LLMContentHandler):
    """
    Reference: https://github.com/langchain-ai/langchain/issues/10012
    """

    content_type = "application/json"
    accept = "application/json"

    def transform_input(self, prompt: str, model_kwargs: Dict) -> bytes:
        """Parsing model inputs"""
        input_str = json.dumps({"inputs": [[{"role": "user", "content": prompt}]], "parameters": model_kwargs})
        return input_str.encode("utf-8")

    def transform_output(self, output: bytes) -> str:
        response_json = json.loads(output.read().decode("utf-8"))
        return response_json[0]["generation"]["content"]


class HfTgiContentHandler(LLMContentHandler):
    """
    Custom content handler for HuggingFace LLM container models
    """

    content_type = "application/json"
    accept = "application/json"

    def transform_input(self, prompt: str, model_kwargs: Dict) -> bytes:
        """Parsing model inputs"""
        input_str = json.dumps({"inputs": prompt, "parameters": model_kwargs})
        return input_str.encode("utf-8")

    def transform_output(self, output: bytes) -> str:
        """Parsing model outputs"""
        response_json = json.loads(output.read().decode("utf-8"))
        return str(response_json[0]["generated_text"])


class JumpStartContentHandler(LLMContentHandler):
    # TODO: might be deprecated
    """
    Custom content handler for JumpStart models
    """

    content_type = "application/json"
    accept = "application/json"

    def transform_input(self, prompt: str, model_kwargs: Dict) -> bytes:
        """Parsing model inputs"""
        input_str = json.dumps({"text_inputs": prompt, **model_kwargs})
        return input_str.encode("utf-8")

    def transform_output(self, output: bytes) -> str:
        """Parsing model outputs"""
        response_json = json.loads(output.read().decode("utf-8"))
        return str(response_json["generated_texts"][0])


class CohereContentHandler(LLMContentHandler):
    # TODO: might be deprecated
    """
    Custom content handler for Cohere models
    """

    content_type = "application/json"
    accept = "application/json"

    def transform_input(self, prompt: str, model_kwargs: Dict) -> bytes:
        input_str = json.dumps({"prompt": prompt, **model_kwargs})
        return input_str.encode("utf-8")

    def transform_output(self, output: bytes) -> str:
        response_json = json.loads(output.read().decode("utf-8"))
        return str(response_json["generations"][0]["text"])
