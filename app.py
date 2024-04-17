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
from yaml.loader import SafeLoader

from infra.adosea_stack import AdoseaStack

with open(os.path.join(Path(__file__).parent, "config.yml"), "r") as yaml_file:
    stack_config = yaml.load(yaml_file, Loader=SafeLoader)

app = cdk.App()
env = cdk.Environment(account=os.getenv("CDK_DEFAULT_ACCOUNT"), region=os.getenv("CDK_DEFAULT_REGION"))
stack = AdoseaStack(scope=app, stack_name=stack_config["stack_name"], config=stack_config, env=env)
app.synth()
