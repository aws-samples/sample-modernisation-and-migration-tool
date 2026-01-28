"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ADOSEA stack
"""

from typing import Any, Dict

import aws_cdk.aws_apigateway as apigw_v1
from aws_cdk import Aws, RemovalPolicy, Stack, Tags
from aws_cdk import CfnOutput as output
from aws_cdk import aws_iam as iam
from aws_cdk import aws_kms as kms
from aws_cdk import aws_lambda as _lambda
from aws_cdk import aws_s3 as _s3
from constructs import Construct

from infra.constructs.api import AdoseaAPIConstructs
from infra.constructs.buckets import ServerAccessLogsBucket
from infra.constructs.layers import AdoseaLambdaLayers
from infra.constructs.ui import UIConstruct
from infra.config import AppConfig

DEPLOY_DEV_INDEX = False  # If True an extra Kendra for development is deployed


class AdoseaStack(Stack):
    """
    ADOSEA stack
    """

    def __init__(self, scope: Construct, stack_name: str, config: Dict[str, Any], **kwargs) -> None:  # noqa: C901
        super().__init__(scope, stack_name, **kwargs)

        ## Set architecture and Python Runtime
        architecture = config.get("architecture", "X86_64")
        python_runtime = config.get("python_runtime", "PYTHON_3_12")

        if architecture == "ARM_64":
            self._architecture = _lambda.Architecture.ARM_64
        elif architecture == "X86_64":
            self._architecture = _lambda.Architecture.X86_64
        else:
            raise RuntimeError("Select one option for system architecture among [ARM_64, X86_64]")

        if python_runtime == "PYTHON_3_10":
            self._runtime = _lambda.Runtime.PYTHON_3_10
        elif python_runtime == "PYTHON_3_9":
            self._runtime = _lambda.Runtime.PYTHON_3_9
        elif python_runtime == "PYTHON_3_11":
            self._runtime = _lambda.Runtime.PYTHON_3_11
        elif python_runtime == "PYTHON_3_12":
            self._runtime = _lambda.Runtime.PYTHON_3_12
        else:
            raise RuntimeError("Select a Python version >= PYTHON_3_9")

        ## ** Create logging bucket for server access logs **
        s3_logs_bucket = ServerAccessLogsBucket(self, f"{stack_name}-LOGS-BUCKET", stack_name=stack_name)

        ## **************** Create S3 Bucket ****************

        if config["s3"]["encryption"] == "SSE-KMS":
            if config["s3"]["kms_key_arn"] != "None":
                self.s3_kms_key = kms.Key.from_key_arn(
                    self,
                    f"{stack_name}-s3-key",
                    key_arn=config["s3"]["kms_key_arn"],
                )
            else:
                self.s3_kms_key = kms.Key(
                    self,
                    f"{stack_name}-s3-key",
                    alias=f"{stack_name}-s3-key",
                    enabled=True,
                    enable_key_rotation=True,
                    key_spec=kms.KeySpec.SYMMETRIC_DEFAULT,
                    key_usage=kms.KeyUsage.ENCRYPT_DECRYPT,
                )
            bucket_key_enabled = True
            encryption = _s3.BucketEncryption.KMS
        else:
            bucket_key_enabled = False
            encryption = _s3.BucketEncryption.S3_MANAGED
            self.s3_kms_key = None

        if config["s3"]["use_existing_bucket"]:
            self.s3_data_bucket = _s3.Bucket.from_bucket_name(
                self, id="adosea-data", bucket_name=config["s3"]["bucket_name"]
            )
        else:
            data_bucket_name = f"{stack_name.lower()}-data-{Aws.ACCOUNT_ID}"
            self.s3_data_bucket = _s3.Bucket(
                self,
                id="adosea-data",
                bucket_name=data_bucket_name,
                block_public_access=_s3.BlockPublicAccess.BLOCK_ALL,
                removal_policy=RemovalPolicy.DESTROY,
                server_access_logs_bucket=s3_logs_bucket.bucket,
                server_access_logs_prefix=f"buckets/{data_bucket_name}",
                bucket_key_enabled=bucket_key_enabled,
                encryption=encryption,
                cors=[
                    _s3.CorsRule(
                        allowed_methods=[_s3.HttpMethods.GET, _s3.HttpMethods.POST, _s3.HttpMethods.PUT, _s3.HttpMethods.DELETE, _s3.HttpMethods.HEAD],
                        allowed_origins=["http://localhost:3000", "https://*"],
                        allowed_headers=["*"],
                        max_age=3000,
                    )
                ],
            )

        ## **************** Lambda layers ****************

        self.layers = AdoseaLambdaLayers(
            self,
            f"{stack_name}-layers",
            stack_name=stack_name,
            architecture=self._architecture,
            python_runtime=self._runtime,
        )

        ## ********** Bedrock configs ***********
        bedrock_region = kwargs["env"].region
        bedrock_role_arn = None

        if "bedrock" in config:
            if "region" in config["bedrock"]:
                bedrock_region = (
                    kwargs["env"].region if config["bedrock"]["region"] == "None" else config["bedrock"]["region"]
                )
            if "cross_account" in config["bedrock"]:
                if config["bedrock"]["cross_account"]:
                    bedrock_role_arn = config["bedrock"]["cross_account_role_arn"]

        ## ********** Authentication configs ***********
        mfa_enabled = config.get("authentication", {}).get("MFA", True)
        access_token_validity = config.get("authentication", {}).get("access_token_validity", 60)

        ## **************** API Constructs  ****************
        ## ******* Enable API Gateway logging *******
        # There should be only one AWS::ApiGateway::Account resource per region per account
        cloud_watch_role = iam.Role(
            self,
            "ApiGatewayCloudWatchLoggingRole",
            assumed_by=iam.ServicePrincipal("apigateway.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AmazonAPIGatewayPushToCloudWatchLogs")
            ],
        )
        apigw_account = apigw_v1.CfnAccount(self, "ApiGatewayAccount", cloud_watch_role_arn=cloud_watch_role.role_arn)

        self.api_constructs = AdoseaAPIConstructs(
            self,
            f"{stack_name}-API",
            stack_name=stack_name,
            s3_data_bucket=self.s3_data_bucket,
            s3_kms_key=self.s3_kms_key,
            layers=self.layers,
            bedrock_region=bedrock_region,
            bedrock_role_arn=bedrock_role_arn,
            mfa_enabled=mfa_enabled,
            access_token_validity=access_token_validity,
            architecture=self._architecture,
            python_runtime=self._runtime,
        )

        self.api_constructs.node.add_dependency(apigw_account)

        ## **************** React UI ****************
        app_config = AppConfig(config, stack_name)
        if app_config.deploy_ui:
            self.ui_construct = UIConstruct(
                self,
                f"{stack_name}-UI",
                config=app_config,
                userpool_id=self.api_constructs.user_pool.user_pool_id,
                userpool_client_id=self.api_constructs.client_id,
                identity_pool_id=self.api_constructs.identity_pool.ref,
                websocket_url=self.api_constructs.ws_api_uri,
                http_api_url=self.api_constructs.api_uri,
            )

            self.cloudfront_distribution_name = output(
                self,
                id="CloudfrontDistributionName",
                value=self.ui_construct.distribution.domain_name,
            )

        ## **************** Tags ****************
        Tags.of(self).add("StackName", stack_name)
        Tags.of(self).add("Team", "GAIIC")
