"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
import json

model_error_422 = 'Error raised by inference endpoint: An error occurred (ModelError) when calling the InvokeEndpoint operation: Received client error (422) from primary with message "'  # noqa: E501
model_error_424 = 'Error raised by inference endpoint: An error occurred (ModelError) when calling the InvokeEndpoint operation: Received client error (424) from primary with message "'  # noqa: E501


class CustomCatchValueError(ValueError):
    def __init__(self, e):
        self.e = e

    def catch_error(self):
        err = str(self.e)
        if err.startswith(model_error_422) or err.startswith(model_error_424):
            caught_error = json.loads(err[len(model_error_422) : err.find('}"') + 1])
            error_msg = caught_error["error"]
            return {
                "statusCode": 200,
                "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"caught_error": error_msg}),
            }
        raise
