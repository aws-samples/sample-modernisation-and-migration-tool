"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""

INPUT_EVENT_VALIDATION_SCHEMA = {
    "title": "Input event validation schema",
    "type": "object",
    "required": ["body"],
    "properties": {
        "body": {
            "$id": "#root/instance_id",
            "title": "Instance_id",
            "anyOf": [
                {
                    "type": "string",  # Use-case: Invocation through API Gateway
                    "pattern": "^.*$",
                },
                {
                    "type": "object",  # Use-case: Direct invocation
                },
            ],
        },
    },
}
