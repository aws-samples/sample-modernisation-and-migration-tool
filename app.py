"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
Package content:
    Entry point of the CDK application
"""

import os
from pathlib import Path

import aws_cdk as cdk
import yaml
from cdk_nag import AwsSolutionsChecks, NagSuppressions
from yaml.loader import SafeLoader

from infra.adosea_stack import AdoseaStack

with open(os.path.join(Path(__file__).parent, "config.yml"), "r") as yaml_file:
    stack_config = yaml.load(yaml_file, Loader=SafeLoader)

app = cdk.App()
env = cdk.Environment(account=os.getenv("CDK_DEFAULT_ACCOUNT"), region=os.getenv("CDK_DEFAULT_REGION"))
stack = AdoseaStack(
    scope=app,
    stack_name=stack_config["stack_name"],
    description="Code Converter Stack (uksb-935glg21v6)",
    config=stack_config,
    env=env
)

NagSuppressions.add_stack_suppressions(
    stack,
    [
        {
            "id": "AwsSolutions-APIG1",
            "reason": "False positive. Used L1 Construct Hack to enable logging for HttpApi and WebSocketStage",
        },
        {
            "id": "AwsSolutions-EC23",
            "reason": "False positive, all traffic is only allowed within the same security group.",
        },
    ],
    True,
)

if stack_config["cdk_nag"]:
    cdk.Aspects.of(app).add(AwsSolutionsChecks())

app.synth()
