"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ...
"""
from typing import Any, Optional

from aws_lambda_powertools.utilities.data_classes.api_gateway_proxy_event import (
    APIGatewayProxyEventV2,
    RequestContextV2,
)


class RequestContextV2WS(RequestContextV2):
    @property
    def connection_id(self) -> Optional[str]:
        """A unique ID for the connection that can be used to make a callback to the client. (WebSocket API)"""
        return self["requestContext"].get("connectionId")


class APIGatewayProxyEventV2WS(APIGatewayProxyEventV2):
    @property
    def request_context(self) -> RequestContextV2WS:
        return RequestContextV2WS(self._data)

    @property
    def json_body(self) -> Any:
        deserialized_body = super().json_body
        if "data" in deserialized_body:
            # Actual WebSocket requests store the payload in a data field while "simple" HTTP requests payload coincide
            # with the deserialized body
            return deserialized_body["data"]
        return deserialized_body
