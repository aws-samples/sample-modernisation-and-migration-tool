"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
import re
import string
from functools import partial, reduce
from typing import List, Optional

EXCLUDED_CHARACTERS = ["™", "®", "©"]
LEADING_SEQUENCE = ".."
TRAILING_SEQUENCE = "..."


def remove_excluded_characters(text: str, excluded_chars: List[str]) -> str:
    pattern = f"[{''.join(excluded_chars)}]"
    return re.sub(pattern, "", text)


def remove_leading_non_alphanumeric_chars(text: str) -> str:
    pattern = f"^[{re.escape(string.punctuation)}\\s]+"
    return re.sub(pattern, "", text)


def remove_multi_consecutive_whitespaces(text: str) -> str:
    """
    For each sub-sequence of consecutive whitespace characters in the input `text` string, this function
    removes all whitespace characters but the first one.
    """
    return re.sub(r"(?<=\s)\s+", "", text)


def add_leading_sequence(text: str, seq: str, append: bool) -> str:
    if append:
        return seq + text
    return seq + text[len(seq) :]


def add_trailing_sequence(text: str, seq: str, append: bool) -> str:
    if append:
        return text + seq
    return text[: -len(seq)] + seq


def clean_text_snippet(text: str, add_dots_on_start: Optional[bool] = False, max_length: Optional[int] = None) -> str:
    """
    Clean a text snippet.

    Parameters
    ----------
    text : str
        Text snippet to be cleaned
    add_dots_on_start : bool, by default False
        Whether to add two dots in the start of the snippet
    max_length : None
        Maximum no. characters in the text snippet, by default None
    Returns
    -------
    str
        Cleaned text snippet
    """
    leading_sequence = LEADING_SEQUENCE if add_dots_on_start else ""
    return reduce(
        lambda x, f: f(x),
        [
            text,
            partial(remove_excluded_characters, excluded_chars=EXCLUDED_CHARACTERS),
            remove_leading_non_alphanumeric_chars,
            lambda x: x.rstrip(),  # Remove trailing whitespaces
            remove_multi_consecutive_whitespaces,
            lambda x: x[slice(None, max_length, None)],  # Truncate to first max_length characters
            partial(add_leading_sequence, seq=leading_sequence, append=False),
            partial(add_trailing_sequence, seq=TRAILING_SEQUENCE, append=False),
        ],
    )
