"""
Copyright 2024 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Parsing helper functions
"""

import re


def parse_json_string(text: str) -> str:
    """
    Parse dict from LLM response string
    """
    try:
        text = text.split("<json>", 1)[1].rsplit("</json>", 1)[0].strip()
    except Exception:
        text = text.strip()

    text = re.sub(r"\n\n+", ",", text)

    if not text.startswith("{") and not text.startswith("["):
        text = "{" + text
    if not text.endswith("}") and not text.endswith("]"):
        text = text + "}"

    return text.replace("}}", "}").replace("{{", "{")


def parse_response_string(text: str) -> str:
    """
    Parse response from LLM response string
    """
    try:
        text = text.split("<response>", 1)[1].rsplit("</response>", 1)[0].strip()
    except Exception:
        text = text.strip()

    try:
        text = text.split("<negative_response>", 1)[1].rsplit("</negative_response>", 1)[0].strip()
    except Exception:
        text = text.strip()

    try:
        text = text.split("<positive_response>", 1)[1].rsplit("</positive_response>", 1)[0].strip()
    except Exception:
        text = text.strip()

    try:
        text = text.split("</thinking>")[1]
    except Exception:
        text = text.strip()

    return text


def parse_email_type(text: str) -> str:
    if "Meter Reading" in text:
        return "Meter Reading"
    if "Bill Request" in text:
        return "Bill Request"
    if "Make Payment" in text:
        return "Make Payment"
    if "Switch Home" in text:
        return "Switch Home"
    if "Moving Out" in text:
        return "Moving Out"
    if "Moving In" in text:
        return "Moving In"
    return "Other"
