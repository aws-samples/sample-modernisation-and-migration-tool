"""
Copyright 2024 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Parsing helper functions
"""

import json
import re
import threading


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


# a more lenient number regex (modified from json.scanner.NUMBER_RE)
NUMBER_RE = re.compile(r"(-?(?:\d*))(\.\d+)?([eE][-+]?\d+)?", (re.VERBOSE | re.MULTILINE | re.DOTALL))


# we are going to be messing with the internals of `json.scanner`. As such we
# want to return it to its initial state when we're done with it, but we need to
# do so in a thread safe way.
_LOCK = threading.Lock()


def thread_safe_py_make_scanner(context, *, number_re=json.scanner.NUMBER_RE):
    with _LOCK:
        original_number_re = json.scanner.NUMBER_RE
        try:
            json.scanner.NUMBER_RE = number_re
            return json.scanner._original_py_make_scanner(context)
        finally:
            json.scanner.NUMBER_RE = original_number_re


json.scanner._original_py_make_scanner = json.scanner.py_make_scanner
json.scanner.py_make_scanner = thread_safe_py_make_scanner


class CustomJsonDecoder(json.JSONDecoder):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # overwrite the stricter scan_once implementation
        self.scan_once = json.scanner.py_make_scanner(self, number_re=NUMBER_RE)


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
    if "Bill Requests" in text:
        return "Bill Requests"
    if "Make Payment" in text:
        return "Make Payment"
    if "Switch Home" in text:
        return "Switch Home"
    if "Moving Out" in text:
        return "Moving Out"
    if "Moving In" in text:
        return "Moving In"
    return "Other"
