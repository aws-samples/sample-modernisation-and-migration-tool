"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
from hashlib import blake2b

from utils.s3 import split_s3_path


def generate_doc_hash(document_key: str, prefix_level: int = 1) -> str:
    """
    Generate hash from the document key
    """
    hash_val = blake2b(digest_size=16)
    hash_val.update("/".join(document_key.split("/")[prefix_level:]).encode("UTF-8"))
    h_as_str = hash_val.hexdigest()
    return f"{h_as_str[0:8]}-{h_as_str[8:16]}-{h_as_str[16:24]}-{h_as_str[24:32]}"


def generate_doc_hash_from_s3_url(s3_path: str, prefix_level: int = 1) -> str:
    """
    Generate hash from the document s3 path
    """
    bucket, key = split_s3_path(s3_path)
    return generate_doc_hash(document_key=key, prefix_level=prefix_level)
