"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ADOSEA WEBSOCKET API constructs
"""
import json

import aws_cdk.aws_apigatewayv2_alpha as _apigw
from aws_cdk import Aws, RemovalPolicy
from aws_cdk import aws_dynamodb as ddb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as _lambda
from aws_cdk import aws_logs as logs
from aws_cdk.aws_apigatewayv2_integrations_alpha import WebSocketLambdaIntegration
from constructs import Construct

# https://docs.aws.amazon.com/apigateway/latest/developerguide/websocket-api-logging.html
WEBSOCKET_API_SERVICE_ACCESS_LOGS_FORMATTER = {
    "requestId": "$context.requestId",
    "connectionId": "$context.connectionId",
    "userAgent": "$context.identity.userAgent",
    "sourceIp": "$context.identity.sourceIp",
    "requestTime": "$context.requestTime",
    "status": "$context.status",
}


class AdoseaWebSocketConstructs(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        stack_name,
        layers: Construct,
        userpool_id: str,
        userpool_client_id: str,
        architecture: _lambda.Architecture,
        python_runtime: _lambda.Runtime,
        **kwargs,
    ):
        super().__init__(scope, construct_id, **kwargs)

        self._architecture = architecture
        self._runtime = python_runtime

        self.stack_name = stack_name
        self.layers = layers

        self.ws_connections_table = ddb.Table(
            self,
            f"{self.stack_name}-ws-connections",
            table_name=f"{self.stack_name}-ws-connections",
            partition_key=ddb.Attribute(name="connectionId", type=ddb.AttributeType.STRING),
            table_class=ddb.TableClass.STANDARD,
            billing_mode=ddb.BillingMode("PAY_PER_REQUEST"),
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        self.ws_connection_role = iam.Role(
            self,
            f"{self.stack_name}-ws-connection-role",
            role_name=f"{self.stack_name}-ws-connection-role",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("lambda.amazonaws.com"),
            ),
        )

        ## ********* Cloudwatch *********
        cloudwatch_access_docpolicy = iam.PolicyDocument(
            statements=[
                iam.PolicyStatement(
                    actions=[
                        "logs:*",
                    ],
                    resources=["*"],
                )
            ]
        )

        cloudwatch_access_policy = iam.Policy(
            self,
            f"{self.stack_name}-cloudwatch-access-policy",
            policy_name=f"{self.stack_name}-cloudwatch-access-policy",
            document=cloudwatch_access_docpolicy,
        )

        self.ws_connection_role.attach_inline_policy(cloudwatch_access_policy)

        connection_db_docpolicy = iam.PolicyDocument(
            statements=[
                iam.PolicyStatement(
                    actions=[
                        "dynamodb:PutItem",
                        "dynamodb:GetItem",
                        "dynamodb:DeleteItem",
                        "dynamodb:Scan",
                    ],
                    resources=[
                        self.ws_connections_table.table_arn,
                    ],
                )
            ]
        )
        connection_db_policy = iam.Policy(
            self,
            f"{self.stack_name}-ws-connection-db-policy",
            policy_name=f"{self.stack_name}-ws-connection-db-policy",
            document=connection_db_docpolicy,
        )

        self.ws_connection_role.attach_inline_policy(connection_db_policy)

        ## ********* Connect *********
        self.ws_connect_lambda = _lambda.Function(
            self,
            f"{self.stack_name}-websocket-connect",
            runtime=_lambda.Runtime.NODEJS_16_X,
            architecture=self._architecture,
            code=_lambda.Code.from_asset("./assets/lambda/websocket/connect"),
            handler="app.lambda_handler",
            function_name=f"{self.stack_name}-websocket-connect",
            environment={"TABLE_NAME": self.ws_connections_table.table_name},
            role=self.ws_connection_role,
        )

        self.ws_disconnect_lambda = _lambda.Function(
            self,
            f"{self.stack_name}-websocket-disconnect",
            runtime=_lambda.Runtime.NODEJS_16_X,
            architecture=self._architecture,
            code=_lambda.Code.from_asset("./assets/lambda/websocket/disconnect"),
            handler="app.lambda_handler",
            function_name=f"{self.stack_name}-websocket-disconnect",
            environment={"TABLE_NAME": self.ws_connections_table.table_name},
            role=self.ws_connection_role,
        )

        self.ws_authenticate = _lambda.Function(
            self,
            f"{self.stack_name}-websocket-authenticate",
            runtime=self._runtime,
            architecture=self._architecture,
            code=_lambda.Code.from_asset("./assets/lambda/websocket/authenticate"),
            handler="authenticate.lambda_handler",
            function_name=f"{self.stack_name}-websocket-authenticate",
            environment={
                "USERPOOL_ID": userpool_id,
                "USERPOOL_CLIENT_ID": userpool_client_id,
            },
            role=self.ws_connection_role,
            layers=[
                self.layers.jwt,
            ],
        )

        self.web_socket_api = _apigw.WebSocketApi(self, f"{self.stack_name}-websocket-api")

        _apigw.WebSocketAuthorizer(
            self,
            "MyWebSocketAuthorizer",
            identity_source=["route.request.header.Authorization"],
            type=_apigw.WebSocketAuthorizerType.LAMBDA,
            web_socket_api=self.web_socket_api,
            # the properties below are optional
            authorizer_name="ws-authorizer",
            authorizer_uri=f"arn:aws:apigateway:{Aws.REGION}:lambda:path/2015-03-31/functions/{self.ws_authenticate.function_arn}/invocations",
        )

        stage = _apigw.WebSocketStage(
            self,
            f"{self.stack_name}-websocket-api-stage",
            web_socket_api=self.web_socket_api,
            stage_name="Prod",
            auto_deploy=True,
        )

        self.ws_sendmessage_lambda = _lambda.Function(
            self,
            f"{self.stack_name}-websocket-sendmessage",
            runtime=_lambda.Runtime.NODEJS_16_X,
            architecture=self._architecture,
            code=_lambda.Code.from_asset("./assets/lambda/websocket/sendmessage"),
            handler="app.handler",
            function_name=f"{self.stack_name}-websocket-sendmessage",
            environment={"TABLE_NAME": self.ws_connections_table.table_name},
            role=self.ws_connection_role,
        )

        # Add API Gateway management permissions
        api_management_policy = iam.PolicyDocument(
            statements=[
                iam.PolicyStatement(
                    actions=[
                        "execute-api:ManageConnections",
                    ],
                    resources=[
                        f"arn:aws:execute-api:{Aws.REGION}:{Aws.ACCOUNT_ID}:{self.web_socket_api.api_id}/*/*",
                    ],
                )
            ]
        )
        api_management_policy_obj = iam.Policy(
            self,
            f"{self.stack_name}-ws-api-management-policy",
            policy_name=f"{self.stack_name}-ws-api-management-policy",
            document=api_management_policy,
        )
        self.ws_connection_role.attach_inline_policy(api_management_policy_obj)

        self.add_route("connect", self.ws_connect_lambda)
        self.add_route("disconnect", self.ws_disconnect_lambda)
        self.add_route("sendmessage", self.ws_sendmessage_lambda)

        self.connect_url = f"{self.web_socket_api.api_endpoint}/Prod"

        self.create_service_access_log_group(api_id=self.web_socket_api.api_id)

        stage.node.default_child.add_property_override(
            "AccessLogSettings",
            {
                "DestinationArn": self.log_group.log_group_arn,
                "Format": json.dumps(WEBSOCKET_API_SERVICE_ACCESS_LOGS_FORMATTER),
            },
        )

    def add_route(self, name, lambda_function):
        self.web_socket_api.add_route(
            name, integration=WebSocketLambdaIntegration(f"{name}Integration", lambda_function)
        )

    def create_service_access_log_group(self, api_id: str) -> None:
        self.log_group = logs.LogGroup(
            self,
            f"{self.stack_name}-ws-api-log-group",
            log_group_name=f"/adosea/apigw/{api_id}",
            removal_policy=RemovalPolicy.DESTROY,
            retention=logs.RetentionDays.TWO_WEEKS,
        )
