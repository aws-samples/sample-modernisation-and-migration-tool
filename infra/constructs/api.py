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
from aws_cdk import aws_iam as iam
from aws_cdk import aws_kms as kms
from aws_cdk import aws_lambda as _lambda
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as _s3
from aws_cdk.aws_apigatewayv2_authorizers_alpha import HttpUserPoolAuthorizer
from aws_cdk.aws_apigatewayv2_integrations_alpha import HttpLambdaIntegration
from constructs import Construct

from infra.constructs.websocket import AdoseaWebSocketConstructs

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
        self.create_roles()
        self.create_lambda_functions()
        self.websocket_construct.add_route("generate", self.file_gen_lambda)
        self.websocket_construct.add_route("evaluate", self.run_similarity_lambda)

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
                allow_methods=[_apigw.CorsHttpMethod.GET, _apigw.CorsHttpMethod.POST, _apigw.CorsHttpMethod.OPTIONS],
                allow_origins=["*"],
                allow_headers=["Authorization", "Content-Type"],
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

        # Add /files route
        http_api.add_routes(
            path="/files",
            methods=[_apigw.HttpMethod.GET],
            integration=HttpLambdaIntegration("ListFilesIntegration", self.list_files_lambda),
            authorizer=authorizer,
        )

        # Add /presigned-url route
        http_api.add_routes(
            path="/presigned-url",
            methods=[_apigw.HttpMethod.GET],
            integration=HttpLambdaIntegration("PresignedUrlIntegration", self.presigned_url_lambda),
            authorizer=authorizer,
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
            "Cognito User Pool ID",
            description="Cognito User Pool ID",
            value=self.user_pool.user_pool_id,
        )
        CfnOutput(
            self,
            "WS API Endpoint",
            description="Websocket API Endpoint",
            value=self.ws_api_uri,
        )
        CfnOutput(
            self,
            "Identity Pool ID",
            description="Cognito Identity Pool ID",
            value=self.identity_pool.ref,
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

        # Create Identity Pool for temporary AWS credentials
        self.identity_pool = cognito.CfnIdentityPool(
            self,
            f"{self.prefix}-identity-pool",
            identity_pool_name=f"{self.prefix}-identity-pool",
            allow_unauthenticated_identities=False,
            cognito_identity_providers=[
                cognito.CfnIdentityPool.CognitoIdentityProviderProperty(
                    client_id=self.user_pool_client.user_pool_client_id,
                    provider_name=self.user_pool.user_pool_provider_name,
                )
            ],
        )

        # Create authenticated role for Identity Pool
        self.authenticated_role = iam.Role(
            self,
            f"{self.prefix}-authenticated-role",
            assumed_by=iam.FederatedPrincipal(
                "cognito-identity.amazonaws.com",
                conditions={
                    "StringEquals": {"cognito-identity.amazonaws.com:aud": self.identity_pool.ref},
                    "ForAnyValue:StringLike": {"cognito-identity.amazonaws.com:amr": "authenticated"},
                },
            ),
        )

        # Grant S3 access to authenticated users
        self.s3_data_bucket.grant_read_write(self.authenticated_role)

        # Attach roles to Identity Pool
        cognito.CfnIdentityPoolRoleAttachment(
            self,
            f"{self.prefix}-identity-pool-role-attachment",
            identity_pool_id=self.identity_pool.ref,
            roles={"authenticated": self.authenticated_role.role_arn},
        )

    ## **************** Lambda Functions ****************
    def create_lambda_functions(self):
        ## ********* RAG *********
        self.file_gen_lambda = _lambda.DockerImageFunction(
            self,
            f"{self.stack_name}-email-gen-lambda",
            architecture=self._architecture,
            code=_lambda.DockerImageCode.from_image_asset(
                "./assets",
                file="lambda/generate_file/Dockerfile",
                build_args={
                    "REQUIREMENTS_CODE": "layers/libraries/bedrock",
                    "FUNCTION_CODE": "lambda/generate_file/generate_file.py",
                },
            ),
            function_name=f"{self.stack_name}-generate-file",
            memory_size=4096,
            timeout=Duration.seconds(QUERY_BEDROCK_TIMEOUT),
            environment={
                # "TABLE_NAME": self.chat_history_table.table_name,
                "BUCKET_NAME": self.s3_data_bucket.bucket_name,
                "BEDROCK_REGION": self.bedrock_region,
                "BEDROCK_ROLE_ARN": str(self.bedrock_role_arn),
            },
            role=self.lambda_rag_role,
        )
        self.file_gen_lambda.add_alias(
            "Warm",
            provisioned_concurrent_executions=0,
            description="Alias used for Lambda provisioned concurrency",
        )

        self.run_similarity_lambda = _lambda.DockerImageFunction(
            self,
            f"{self.stack_name}-run-similarity-lambda",
            architecture=self._architecture,
            code=_lambda.DockerImageCode.from_image_asset(
                "./assets",
                file="lambda/run_similarity/Dockerfile",
                build_args={
                    "REQUIREMENTS_CODE": "layers/libraries/bedrock",
                    "FUNCTION_CODE": "lambda/run_similarity/run_similarity.py",
                },
            ),
            function_name=f"{self.stack_name}-run-similarity",
            memory_size=4096,
            timeout=Duration.seconds(QUERY_BEDROCK_TIMEOUT),
            environment={
                # "TABLE_NAME": self.chat_history_table.table_name,
                "BUCKET_NAME": self.s3_data_bucket.bucket_name,
                "BEDROCK_REGION": self.bedrock_region,
                "BEDROCK_ROLE_ARN": str(self.bedrock_role_arn),
            },
            role=self.lambda_rag_role,
        )
        self.run_similarity_lambda.add_alias(
            "Warm",
            provisioned_concurrent_executions=0,
            description="Alias used for Lambda provisioned concurrency",
        )

        ## ********* List Files Lambda *********
        self.list_files_lambda = _lambda.Function(
            self,
            f"{self.stack_name}-list-files-lambda",
            runtime=self._python_runtime,
            architecture=self._architecture,
            code=_lambda.Code.from_asset("./assets/lambda/list_files"),
            handler="list_files.lambda_handler",
            function_name=f"{self.stack_name}-list-files",
            memory_size=256,
            timeout=Duration.seconds(LIST_FILES_TIMEOUT),
            environment={"BUCKET_NAME": self.s3_data_bucket.bucket_name},
            role=self.lambda_rag_role,
        )

        ## ********* Presigned URL Lambda *********
        self.presigned_url_lambda = _lambda.Function(
            self,
            f"{self.stack_name}-presigned-url-lambda",
            runtime=self._python_runtime,
            architecture=self._architecture,
            code=_lambda.Code.from_asset("./assets/lambda/presigned_url"),
            handler="presigned_url.lambda_handler",
            function_name=f"{self.stack_name}-presigned-url",
            memory_size=256,
            timeout=Duration.seconds(PRESIGNED_URL_TIMEOUT),
            environment={"BUCKET_NAME": self.s3_data_bucket.bucket_name},
            role=self.lambda_rag_role,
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
