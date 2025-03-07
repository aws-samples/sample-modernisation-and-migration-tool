"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ADOSEA API constructs
"""

import json

import aws_cdk.aws_apigatewayv2_alpha as _apigw
from aws_cdk import Aws, CfnOutput, Duration, RemovalPolicy
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_dynamodb as ddb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_kms as kms
from aws_cdk import aws_lambda as _lambda
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as _s3
from aws_cdk.aws_apigatewayv2_authorizers_alpha import HttpUserPoolAuthorizer
from constructs import Construct

from infra.constructs.adosea_websocket import AdoseaWebSocketConstructs

QUERY_KENDRA_TIMEOUT = 900
QUERY_BEDROCK_TIMEOUT = 900
FEEDBACK_TIMEOUT = 900
PRESIGNED_URL_TIMEOUT = 900
LIST_FILES_TIMEOUT = 900

# https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-mapping-template-reference.html#context-variable-reference
HTTP_API_SERVICE_ACCESS_LOGS_FORMATTER = {
    "requestId": "$context.requestId",
    "userAgent": "$context.identity.userAgent",
    "sourceIp": "$context.identity.sourceIp",
    "requestTime": "$context.requestTime",
    "httpMethod": "$context.httpMethod",
    "path": "$context.path",
    "status": "$context.status",
    "responseLength": "$context.responseLength",
}


class AdoseaAPIConstructs(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        stack_name,
        s3_data_bucket: _s3.Bucket,
        layers: Construct,
        bedrock_region: str,
        architecture: _lambda.Architecture,
        python_runtime: _lambda.Runtime,
        bedrock_role_arn: str = None,
        mfa_enabled: bool = True,
        access_token_validity: int = 60,
        s3_kms_key: kms.Key = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.s3_data_bucket = s3_data_bucket
        self.bedrock_region = bedrock_region
        self.bedrock_role_arn = bedrock_role_arn
        self.stack_name = stack_name
        self.layers = layers
        self._architecture = architecture
        self._python_runtime = python_runtime
        self.s3_kms_key = s3_kms_key
        self.documents_table_name = f"{stack_name}-documents"
        self.prefix = stack_name[:16]
        self.create_cognito_user_pool(mfa_enabled, access_token_validity)
        self.websocket_construct = AdoseaWebSocketConstructs(
            self,
            f"{construct_id}-ws",
            stack_name,
            layers,
            self.user_pool.user_pool_id,
            self.user_pool_client.user_pool_client_id,
            architecture=self._architecture,
            python_runtime=self._python_runtime,
        )
        self.ws_api_uri = self.websocket_construct.connect_url

        ## **************** Create resources ****************
        self.create_dynamodb()
        self.create_roles()
        self.create_lambda_functions()
        self.websocket_construct.add_route("generate", self.email_gen_lambda)
        self.websocket_construct.add_route("update", self.update_table_lambda)

        # authorizer = HttpIamAuthorizer()
        authorizer = HttpUserPoolAuthorizer(
            "BooksAuthorizer", self.user_pool, user_pool_clients=[self.user_pool_client]
        )

        # Create the HTTP API with CORS
        http_api = _apigw.HttpApi(
            self,
            f"{stack_name}-http-api",
            default_authorizer=authorizer,
            cors_preflight=_apigw.CorsPreflightOptions(
                allow_methods=[_apigw.CorsHttpMethod.POST],
                allow_origins=["*"],
                max_age=Duration.days(10),
            ),
        )

        self.api_uri = http_api.api_endpoint

        self.create_service_access_log_group(api_id=http_api.api_id)

        http_api.default_stage.node.default_child.add_property_override(
            "AccessLogSettings",
            {
                "DestinationArn": self.log_group.log_group_arn,
                "Format": json.dumps(HTTP_API_SERVICE_ACCESS_LOGS_FORMATTER),
            },
        )

        # Outputs
        CfnOutput(
            self,
            "API Endpoint",
            description="API Endpoint",
            value=http_api.api_endpoint,
        )
        CfnOutput(
            self,
            "Cognito Client ID",
            description="Cognito Client ID",
            value=self.client_id,
        )
        CfnOutput(
            self,
            "WS API Endpoint",
            description="Websocket API Endpoint",
            value=self.ws_api_uri,
        )

    def create_service_access_log_group(self, api_id: str) -> None:
        self.log_group = logs.LogGroup(
            self,
            f"{self.stack_name}-http-api-log-group",
            log_group_name=f"/adosea/apigw/{api_id}",
            removal_policy=RemovalPolicy.DESTROY,
            retention=logs.RetentionDays.TWO_WEEKS,
        )

    def create_cognito_user_pool(self, mfa_enabled: bool, access_token_validity: int):
        # Cognito User Pool
        if mfa_enabled:
            self.user_pool = cognito.UserPool(
                self,
                f"{self.prefix}-user-pool",
                user_pool_name=f"{self.prefix}-user-pool",
                auto_verify=cognito.AutoVerifiedAttrs(email=True),
                mfa=cognito.Mfa.REQUIRED,
                mfa_second_factor=cognito.MfaSecondFactor(sms=False, otp=True),
            )
        else:
            self.user_pool = cognito.UserPool(
                self,
                f"{self.prefix}-user-pool",
                user_pool_name=f"{self.prefix}-user-pool",
                auto_verify=cognito.AutoVerifiedAttrs(email=True),
            )
        self.user_pool_client = self.user_pool.add_client(
            "customer-app-client",
            user_pool_client_name=f"{self.prefix}-client",
            generate_secret=False,
            access_token_validity=Duration.minutes(access_token_validity),
            auth_flows=cognito.AuthFlow(user_password=True, user_srp=True),
        )

        self.client_id = self.user_pool_client.user_pool_client_id

    ## **************** DynamoDB ****************
    def create_dynamodb(self):
        self.required_attributes_table = ddb.Table(
            self,
            f"{self.stack_name}-required-attributes",
            table_name=f"{self.stack_name}-required-attributes",
            partition_key=ddb.Attribute(name="category", type=ddb.AttributeType.STRING),
            table_class=ddb.TableClass.STANDARD,
            billing_mode=ddb.BillingMode("PAY_PER_REQUEST"),
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        self.possible_attributes_table = ddb.Table(
            self,
            f"{self.stack_name}-possible-attributes",
            table_name=f"{self.stack_name}-possible-attributes",
            partition_key=ddb.Attribute(name="category", type=ddb.AttributeType.STRING),
            table_class=ddb.TableClass.STANDARD,
            billing_mode=ddb.BillingMode("PAY_PER_REQUEST"),
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        self.response_instructions_table = ddb.Table(
            self,
            f"{self.stack_name}-response-instructions",
            table_name=f"{self.stack_name}-response-instructions_1",
            partition_key=ddb.Attribute(name="category", type=ddb.AttributeType.STRING),
            # sort_key=ddb.Attribute(name="action", type=ddb.AttributeType.STRING),
            table_class=ddb.TableClass.STANDARD,
            billing_mode=ddb.BillingMode("PAY_PER_REQUEST"),
            removal_policy=RemovalPolicy.DESTROY,
            stream=ddb.StreamViewType.NEW_AND_OLD_IMAGES,
            point_in_time_recovery=True,
        )

        self.few_shot_example_table = ddb.Table(
            self,
            f"{self.stack_name}-few-shots",
            table_name=f"{self.stack_name}-few-shots_1",
            partition_key=ddb.Attribute(name="category", type=ddb.AttributeType.STRING),
            # sort_key=ddb.Attribute(name="version", type=ddb.AttributeType.STRING),
            table_class=ddb.TableClass.STANDARD,
            billing_mode=ddb.BillingMode("PAY_PER_REQUEST"),
            removal_policy=RemovalPolicy.DESTROY,
            stream=ddb.StreamViewType.NEW_AND_OLD_IMAGES,
            point_in_time_recovery=True,
        )

        self.guidelines_table = ddb.Table(
            self,
            f"{self.stack_name}-guidelines-1",
            table_name=f"{self.stack_name}-guidelines-1",
            partition_key=ddb.Attribute(name="category", type=ddb.AttributeType.STRING),
            # sort_key=ddb.Attribute(name="version", type=ddb.AttributeType.STRING),
            table_class=ddb.TableClass.STANDARD,
            billing_mode=ddb.BillingMode("PAY_PER_REQUEST"),
            removal_policy=RemovalPolicy.DESTROY,
            stream=ddb.StreamViewType.NEW_AND_OLD_IMAGES,
            point_in_time_recovery=True,
        )

    ## **************** Lambda Functions ****************
    def create_lambda_functions(self):
        ## ********* RAG *********
        self.email_gen_lambda = _lambda.DockerImageFunction(
            self,
            f"{self.stack_name}-email-gen-lambda",
            architecture=self._architecture,
            code=_lambda.DockerImageCode.from_image_asset(
                "./assets",
                file="lambda/generate_code/Dockerfile",
                build_args={
                    "REQUIREMENTS_CODE": "layers/libraries/bedrock",
                    "FUNCTION_CODE": "lambda/generate_code/generate_code.py",
                },
            ),
            function_name=f"{self.stack_name}-generate-email",
            memory_size=4096,
            timeout=Duration.seconds(QUERY_BEDROCK_TIMEOUT),
            environment={
                # "TABLE_NAME": self.chat_history_table.table_name,
                "BUCKET_NAME": self.s3_data_bucket.bucket_name,
                "BEDROCK_REGION": self.bedrock_region,
                "BEDROCK_ROLE_ARN": str(self.bedrock_role_arn),
                "REQUIRED_ATTRIBUTES_TABLE_NAME": self.required_attributes_table.table_name,
                "POSSIBLE_ATTRIBUTES_TABLE_NAME": self.possible_attributes_table.table_name,
                "RESPONSE_INSTRUCTIONS_TABLE_NAME": self.response_instructions_table.table_name,
                "FEW_SHOT_TABLE_NAME": self.few_shot_example_table.table_name,
                "GUIDELINES_TABLE_NAME": self.guidelines_table.table_name,
                # "MODEL_PARAMS_TABLE_NAME": self.model_params_table.table_name,
                # "RAG_PROMPT_TABLE_NAME": self.rag_prompt_table.table_name,
            },
            role=self.lambda_rag_role,
        )
        self.email_gen_lambda.add_alias(
            "Warm",
            provisioned_concurrent_executions=0,
            description="Alias used for Lambda provisioned concurrency",
        )

        self.update_table_lambda = _lambda.DockerImageFunction(
            self,
            f"{self.stack_name}-update-table-lambda",
            architecture=self._architecture,
            code=_lambda.DockerImageCode.from_image_asset(
                "./assets",
                file="lambda/update_table/Dockerfile",
                build_args={
                    "REQUIREMENTS_CODE": "layers/libraries/bedrock",
                    "FUNCTION_CODE": "lambda/update_table/update_table.py",
                },
            ),
            function_name=f"{self.stack_name}-update-table",
            memory_size=4096,
            timeout=Duration.seconds(QUERY_BEDROCK_TIMEOUT),
            environment={
                # "TABLE_NAME": self.chat_history_table.table_name,
                "BUCKET_NAME": self.s3_data_bucket.bucket_name,
                "BEDROCK_REGION": self.bedrock_region,
                "BEDROCK_ROLE_ARN": str(self.bedrock_role_arn),
                "REQUIRED_ATTRIBUTES_TABLE_NAME": self.required_attributes_table.table_name,
                "POSSIBLE_ATTRIBUTES_TABLE_NAME": self.possible_attributes_table.table_name,
                "RESPONSE_INSTRUCTIONS_TABLE_NAME": self.response_instructions_table.table_name,
                "FEW_SHOT_TABLE_NAME": self.few_shot_example_table.table_name,
                "GUIDELINES_TABLE_NAME": self.guidelines_table.table_name,
            },
            role=self.lambda_rag_role,
        )
        self.update_table_lambda.add_alias(
            "Warm",
            provisioned_concurrent_executions=0,
            description="Alias used for Lambda provisioned concurrency",
        )

        ## ********* Logs DynamoDB Streams *********
        self.logs_db_streams_lambda = _lambda.Function(
            self,
            f"{self.stack_name}-logs-db-streams-lambda",
            runtime=self._python_runtime,
            architecture=self._architecture,
            code=_lambda.Code.from_asset("./assets/lambda/db_logs/logs_db_streams"),
            handler="logs_db_streams.lambda_handler",
            function_name=f"{self.stack_name}-logs-db-streams",
            memory_size=256,
            timeout=Duration.seconds(60),
            environment={
                "BUCKET_NAME": self.s3_data_bucket.bucket_name,
                # "DB_TABLE": self.model_params_table.table_name,
            },
            role=self.logs_db_streams_role,
        )

    ## **************** IAM Permissions ****************
    def create_roles(self: str):
        ## ********* IAM Roles *********
        self.lambda_rag_role = iam.Role(
            self,
            f"{self.stack_name}-rag-role",
            role_name=f"{self.stack_name}-rag-role",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("lambda.amazonaws.com"),
            ),
        )

        self.logs_db_streams_role = iam.Role(
            self,
            f"{self.stack_name}-logs-db-streams-role",
            role_name=f"{self.stack_name}-logs-db-streams-role",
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
        self.lambda_rag_role.attach_inline_policy(cloudwatch_access_policy)

        ## ********* DynamoDB *********
        chat_history_db_docpolicy = iam.PolicyDocument(
            statements=[
                iam.PolicyStatement(
                    actions=[
                        "dynamodb:PutItem",
                        "dynamodb:GetItem",
                        "dynamodb:DeleteItem",
                        "dynamodb:UpdateItem",
                    ],
                    resources=[
                        # self.chat_history_table.table_arn,
                        self.required_attributes_table.table_arn,
                        self.possible_attributes_table.table_arn,
                        self.response_instructions_table.table_arn,
                        self.few_shot_example_table.table_arn,
                        self.guidelines_table.table_arn,
                    ],
                )
            ]
        )
        chat_history_db_policy = iam.Policy(
            self,
            f"{self.stack_name}-chat-history-db-policy",
            policy_name=f"{self.stack_name}-chat-history-db-policy",
            document=chat_history_db_docpolicy,
        )
        self.lambda_rag_role.attach_inline_policy(chat_history_db_policy)

        ## ********* Websocket Invocation *********

        ws_invoke_db_docpolicy = iam.PolicyDocument(
            statements=[
                iam.PolicyStatement(
                    actions=["execute-api:ManageConnections"],
                    # TODO region
                    resources=[
                        f"arn:aws:execute-api:{Aws.REGION}:{Aws.ACCOUNT_ID}:{self.websocket_construct.web_socket_api.api_id}/*"
                    ],
                )
            ]
        )
        ws_invoke_db_policy = iam.Policy(
            self,
            f"{self.stack_name}-ws-invoke-policy",
            policy_name=f"{self.stack_name}-ws-invoke",
            document=ws_invoke_db_docpolicy,
        )
        self.lambda_rag_role.attach_inline_policy(ws_invoke_db_policy)

        ## ********* Bedrock *********
        if self.bedrock_role_arn is None:
            bedrock_access_docpolicy = iam.PolicyDocument(
                statements=[
                    iam.PolicyStatement(
                        actions=[
                            "bedrock:*",
                        ],
                        resources=["*"],
                    )
                ]
            )

        else:
            bedrock_access_docpolicy = iam.PolicyDocument(
                statements=[
                    iam.PolicyStatement(
                        actions=[
                            "sts:AssumeRole",
                        ],
                        resources=[self.bedrock_role_arn],
                    )
                ]
            )
        bedrock_access_policy = iam.Policy(
            self,
            f"{self.stack_name}-bedrock-access-policy",
            policy_name=f"{self.stack_name}-bedrock-access-policy",
            document=bedrock_access_docpolicy,
        )
        self.lambda_rag_role.attach_inline_policy(bedrock_access_policy)

        ## ********* Textract *********
        textract_access_docpolicy = iam.PolicyDocument(
            statements=[
                iam.PolicyStatement(
                    actions=[
                        "textract:StartDocumentTextDetection",
                        "textract:StartDocumentAnalysis",
                        "textract:GetDocumentTextDetection",
                        "textract:GetDocumentAnalysis",
                        "textract:DetectDocumentText",
                        "textract:AnalyzeDocument",
                    ],
                    resources=["*"],
                )
            ]
        )
        textract_access_policy = iam.Policy(
            self,
            f"{self.stack_name}-textract-access-policy",
            policy_name=f"{self.stack_name}-textract-access-policy",
            document=textract_access_docpolicy,
        )
        self.lambda_rag_role.attach_inline_policy(textract_access_policy)

        if self.s3_kms_key:
            kms_policy = iam.Policy(
                self,
                f"{self.stack_name}-api-s3-kms-policy",
                policy_name=f"{self.stack_name}-api-s3-kms-policy",
                document=iam.PolicyDocument(
                    statements=[
                        iam.PolicyStatement(
                            actions=[
                                "kms:DescribeKey",
                                "kms:GenerateDataKey",
                                "kms:ReEncrypt",
                                "kms:Decrypt",
                                "kms:Encrypt",
                            ],
                            resources=[self.s3_kms_key.key_arn],
                        )
                    ]
                ),
            )

            self.lambda_rag_role.attach_inline_policy(kms_policy)

        ## ********* S3 *********
        self.s3_data_bucket.grant_read_write(self.lambda_rag_role)
        self.s3_data_bucket.grant_read_write(self.logs_db_streams_role)
