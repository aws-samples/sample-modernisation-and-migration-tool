"""
Copyright 2024 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Parsing helper functions
"""

import re


def parse_json_string(text: str) -> dict:
    """
    Parse dict from LLM response string
    """
    try:
        text = text.split("<json>", 1)[1].rsplit("</json>", 1)[0].strip()
    except Exception:
        text = text.strip()

    text = re.sub(r"\n\n+", ",", text)

    print(text)

    if not text.startswith("{") and not text.startswith("["):
        text = "{" + text
    if not text.endswith("}") and not text.endswith("]"):
        text = text + "}"

    text = text.replace("}}", "}")
    text = text.replace("{{", "{")

    print(text)

    return text#ast.literal_eval(text)

def parse_response_string(text: str) -> str:
    """
    Parse response from LLM response string
    """
    try:
        text = text.split("<response>", 1)[1].rsplit("</response>", 1)[0].strip()
    except Exception:
        text = text.strip()

    #text = re.sub(r"\n\n+", ",", text)

    print(text)

    return text#ast.literal_eval(text)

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
