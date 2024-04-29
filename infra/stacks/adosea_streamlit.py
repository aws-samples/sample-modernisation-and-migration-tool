"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    ADOSEA Streamlit stack
"""

import json
import os
from pathlib import Path

from aws_cdk import Aws, NestedStack, RemovalPolicy, Tags
from aws_cdk import CfnOutput as output
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_ecs as ecs
from aws_cdk import aws_elasticloadbalancingv2 as elbv2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as _s3
from aws_cdk.aws_cloudfront_origins import LoadBalancerV2Origin
from aws_cdk.aws_ecr_assets import DockerImageAsset
from constructs import Construct


class CloudWatchLogGroup(Construct):
    ALLOWED_WRITE_ACTIONS = [
        "logs:CreateLogStream",
        "logs:PutLogEvents",
    ]

    def __init__(self, scope: Construct, id: str, resource_prefix: str, log_group_name: str) -> None:
        super().__init__(scope, id)
        self.log_group = logs.LogGroup(
            self,
            "FrontEndLogGroup",
            log_group_name=log_group_name,
            removal_policy=RemovalPolicy.DESTROY,
            retention=logs.RetentionDays.TWO_WEEKS,
        )

        self._write_policies = []
        self._write_policies.append(
            iam.Policy(
                scope=self,
                id="CloudWatchLogsWritePolicy",
                policy_name=f"{resource_prefix}-logs-w-policy",
                statements=[
                    iam.PolicyStatement(
                        actions=self.ALLOWED_WRITE_ACTIONS, effect=iam.Effect.ALLOW, resources=[f"{self.arn}/*"]
                    ),
                ],
            )
        )

    def grant_write(self, role: iam.IRole) -> None:
        for policy in self._write_policies:
            role.attach_inline_policy(policy=policy)

    @property
    def arn(self) -> str:
        return self.log_group.log_group_arn


class AdoseaStreamlitStack(NestedStack):
    ALLOWED_ECR_AUTHENTICATION_ACTIONS = [
        "ecr:GetAuthorizationToken",
    ]
    ALLOWED_ECR_READ_ACTIONS = [
        "ecr:BatchCheckLayerAvailability",
        "ecr:BatchGetImage",
        "ecr:GetDownloadUrlForLayer",
    ]

    def __init__(
        self,
        scope: Construct,
        id: str,
        stack_name: str,
        s3_data_bucket: _s3.Bucket,
        s3_logs_bucket: _s3.Bucket,
        ecs_cpu: int = 512,
        ecs_memory: int = 1024,
        client_id: str = None,
        api_uri: str = None,
        ws_api_uri: str = None,
        cover_image_url: str = None,
        cover_image_login_url: str = None,
        assistant_avatar: str = "assistant",
        open_to_public_internet=False,
        ip_address_allowed: list = None,
        retriever_options: list = None,
        # enable_waf: bool = True,
        **kwargs,
    ) -> None:
        super().__init__(scope, id, **kwargs)
        # self.env = "dev"
        self.prefix = stack_name
        self.ecs_cpu = ecs_cpu
        self.ecs_memory = ecs_memory
        self.client_id = client_id
        self.api_uri = api_uri
        self.ws_api_uri = ws_api_uri
        self.cover_image_url = cover_image_url
        self.cover_image_login_url = cover_image_login_url
        self.assistant_avatar = assistant_avatar
        self.ip_address_allowed = ip_address_allowed
        self.s3_data_bucket = s3_data_bucket
        self.s3_logs_bucket = s3_logs_bucket
        # self.enable_waf = enable_waf

        self.retriever_options = retriever_options if retriever_options is not None else ["N/A"]
        self.docker_asset = self.build_docker_push_ecr()

        # Name and value of the custom header to be used for authentication
        self.custom_header_name = f"{stack_name}-{Aws.ACCOUNT_ID}-cf-header"
        self.custom_header_value = self.docker_asset.asset_hash

        self.vpc = self.create_webapp_vpc(open_to_public_internet=open_to_public_internet)

        self.cluster, self.alb, self.cloudfront = self.create_ecs_and_alb(
            open_to_public_internet=open_to_public_internet
        )

        # Add to hosted UI in Cognito Console:
        #   https://adosea.click
        #   https://adosea.click/oauth2/idpresponse

        # self.alb_dns_name = output(self, id="AlbDnsName", value=self.alb.load_balancer_dns_name)
        self.cloudfront_distribution_name = output(
            self, id="CloudfrontDistributionName", value=self.cloudfront.domain_name
        )
        ## **************** Tags ****************
        Tags.of(self).add("StackName", id)
        Tags.of(self).add("Team", "GAIIC")

    def build_docker_push_ecr(self):
        # ECR: Docker build and push to ECR
        return DockerImageAsset(
            self,
            "StreamlitImg",
            # asset_name = f"{prefix}-streamlit-img",
            directory=os.path.join(Path(__file__).parent.parent.parent, "assets/streamlit"),
        )

    def create_webapp_vpc(self, open_to_public_internet=False):
        # VPC for ALB and ECS cluster
        vpc = ec2.Vpc(
            self,
            "WebappVpc",
            ip_addresses=ec2.IpAddresses.cidr("10.0.0.0/16"),
            max_azs=2,
            vpc_name=f"{self.prefix}-stl-vpc",
            nat_gateways=1,
        )

        self.ecs_security_group = ec2.SecurityGroup(
            self,
            "SecurityGroupECS",
            vpc=vpc,
            security_group_name=f"{self.prefix}-stl-ecs-sg",
        )
        self.ecs_security_group.add_ingress_rule(
            peer=self.ecs_security_group,
            connection=ec2.Port.all_traffic(),
            description="Within Security Group",
        )

        self.alb_security_group = ec2.SecurityGroup(
            self,
            "SecurityGroupALB",
            vpc=vpc,
            security_group_name=f"{self.prefix}-stl-alb-sg",
        )
        self.alb_security_group.add_ingress_rule(
            peer=self.alb_security_group,
            connection=ec2.Port.all_traffic(),
            description="Within Security Group",
        )

        if self.ip_address_allowed:
            for ip in self.ip_address_allowed:
                if ip.startswith("pl-"):
                    _peer = ec2.Peer.prefix_list(ip)
                    # cf https://apll.tools.aws.dev/#/
                else:
                    _peer = ec2.Peer.ipv4(ip)
                    # cf https://dogfish.amazon.com/#/search?q=Unfabric&attr.scope=PublicIP
                self.alb_security_group.add_ingress_rule(
                    peer=_peer,
                    connection=ec2.Port.tcp(80),
                )

        # Change IP address to developer IP for testing
        # self.alb_security_group.add_ingress_rule(peer=ec2.Peer.ipv4("1.2.3.4/32"),
        # connection=ec2.Port.tcp(443), description = "Developer IP")

        self.ecs_security_group.add_ingress_rule(
            peer=self.alb_security_group,
            connection=ec2.Port.tcp(8501),
            description="ALB traffic",
        )

        return vpc

    def grant_ecr_read_access(self, role: iam.IRole) -> None:
        policy = iam.Policy(
            scope=self,
            id="CloudWatchEcrReadPolicy",
            policy_name=f"{self.resource_prefix}-ecr-r-policy",
            statements=[
                iam.PolicyStatement(
                    actions=self.ALLOWED_ECR_AUTHENTICATION_ACTIONS, effect=iam.Effect.ALLOW, resources=["*"]
                ),
                iam.PolicyStatement(actions=self.ALLOWED_ECR_READ_ACTIONS, effect=iam.Effect.ALLOW, resources=["*"]),
            ],
        )
        role.attach_inline_policy(policy=policy)

    def create_ecs_and_alb(self, open_to_public_internet=False):
        # ECS cluster and service definition

        cluster = ecs.Cluster(self, "Cluster", enable_fargate_capacity_providers=True, vpc=self.vpc)

        alb_suffix = "" if open_to_public_internet else "-priv"

        # ALB to connect to ECS
        load_balancer_name = f"{self.prefix}-stl{alb_suffix}"
        alb = elbv2.ApplicationLoadBalancer(
            self,
            f"{self.prefix}-alb{alb_suffix}",
            vpc=self.vpc,
            internet_facing=open_to_public_internet,
            load_balancer_name=load_balancer_name,
            security_group=self.alb_security_group,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC),
        )

        service_logs_prefix = f"load-balancers/{load_balancer_name}"
        # https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-properties-elasticloadbalancingv2-loadbalancer-loadbalancerattribute.html
        alb.node.default_child.add_property_override(
            "LoadBalancerAttributes",
            [
                {"Key": "access_logs.s3.enabled", "Value": "true"},
                {"Key": "access_logs.s3.bucket", "Value": self.s3_logs_bucket.bucket_name},
                {"Key": "access_logs.s3.prefix", "Value": service_logs_prefix},
            ],
        )

        self.resource_prefix = f"{self.prefix}-frontend-container"

        log_group = CloudWatchLogGroup(
            scope=self,
            id="StreamlitContainerLogGroup",
            resource_prefix=self.resource_prefix,
            log_group_name=f"/{self.prefix}/streamlit",
        )

        task_execution_role = iam.Role(
            self,
            "WebContainerTaskExecutionRole",
            role_name=f"{self.resource_prefix}-role",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
        )

        log_group.grant_write(role=task_execution_role)
        self.grant_ecr_read_access(role=task_execution_role)

        ecs_log_driver = ecs.LogDrivers.aws_logs(
            stream_prefix="AwsLogsLogDriver", log_group=log_group.log_group
        )  # Full log stream name: [PREFIX]/[CONTAINER-NAME]/[ECS-TASK-ID]

        fargate_task_definition = ecs.FargateTaskDefinition(
            self,
            "WebappTaskDef",
            memory_limit_mib=self.ecs_memory,
            cpu=self.ecs_cpu,
            execution_role=task_execution_role,
            task_role=task_execution_role,
        )

        fargate_task_definition.add_to_task_role_policy(
            iam.PolicyStatement(
                actions=[
                    "s3:GetBucketLocation",
                    "s3:GetObject",
                    "s3:ListBucket",
                    "s3:ListBucketMultipartUploads",
                    "s3:ListMultipartUploadParts",
                    "s3:AbortMultipartUpload",
                    "s3:CreateBucket",
                    "s3:PutObject",
                    "s3:ListObjects",
                ],
                resources=[
                    self.s3_data_bucket.bucket_arn,
                    self.s3_data_bucket.bucket_arn + "/*",
                ],
            )
        )

        fargate_task_definition.add_container(
            "StreamlitAppContainer",
            # Use an image from DockerHub
            image=ecs.ContainerImage.from_docker_image_asset(self.docker_asset),
            port_mappings=[ecs.PortMapping(container_port=8501, protocol=ecs.Protocol.TCP)],
            environment={  # "COGNITO_DOMAIN" : self.cognito_domain.domain_name,
                "CLIENT_ID": self.client_id,
                "API_URI": self.api_uri,
                "WS_API_URI": self.ws_api_uri,
                "BUCKET_NAME": self.s3_data_bucket.bucket_name,
                "COVER_IMAGE_URL": self.cover_image_url,
                "COVER_IMAGE_LOGIN_URL": self.cover_image_login_url,
                "ASSISTANT_AVATAR_URL": self.assistant_avatar,
                "SEARCH_INDEX_OPTIONS": json.dumps(self.retriever_options),
            },
            logging=ecs_log_driver,
        )

        service = ecs.FargateService(
            self,
            "StreamlitECSService",
            cluster=cluster,
            task_definition=fargate_task_definition,
            service_name=f"{self.prefix}-stl-front",
            security_groups=[self.ecs_security_group],
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
        )

        # TODO add WAF support
        # ********* WAF *********
        # Instantiate a WAF if needed
        # Add the waf to the cloudfront distribution

        """
        if self.enable_waf:
            waf = wafv2.CfnWebACL(self,
                'StreamlitWAF',
                default_action= {
                    'allow': {}
                },
                scope= 'CLOUDFRONT',
                visibility_config = {
                    'cloudWatchMetricsEnabled' : True,
                    'metricName' : 'MetricForWebACLCDK',
                    'sampledRequestsEnabled' : True,
                },
                name= f"{self.prefix}-stl-waf",
                rules= [wafv2.CfnWebACL.RuleProperty(
                    name = 'CRSRule',
                    priority= 0,
                    statement= wafv2.CfnWebACL.StatementProperty(
                        managed_rule_group_statement= {
                            'name' : 'AWSManagedRulesCommonRuleSet',
                            'vendorName':'AWS'
                    }),
                    visibility_config= {
                        'cloudWatchMetricsEnabled': True,
                        'metricName':'MetricForWebACLCDK-CRS',
                        'sampledRequestsEnabled': True,
                    },

                )]
            )
            waf_arn = waf.attr_arn
        else:
            waf_arn = None
        """

        # ********* Cloudfront distribution *********

        # Add ALB as CloudFront Origin
        origin = LoadBalancerV2Origin(
            alb,
            custom_headers={self.custom_header_name: self.custom_header_value},
            origin_shield_enabled=False,
            protocol_policy=cloudfront.OriginProtocolPolicy.HTTP_ONLY,
        )

        cloudfront_distribution = cloudfront.Distribution(
            self,
            f"{self.prefix}-cf-dist",
            comment=self.prefix,
            # web_acl_id = waf_arn,
            default_behavior=cloudfront.BehaviorOptions(
                origin=origin,
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER,
            ),
        )

        # ********* ALB Listener *********

        http_listener = alb.add_listener(
            f"{self.prefix}-http-listener{alb_suffix}",
            port=80,
            open=not (bool(self.ip_address_allowed)),
        )

        http_listener.add_targets(
            f"{self.prefix}-tg{alb_suffix}",
            target_group_name=f"{self.prefix}-tg{alb_suffix}",
            port=8501,
            priority=1,
            conditions=[elbv2.ListenerCondition.http_header(self.custom_header_name, [self.custom_header_value])],
            protocol=elbv2.ApplicationProtocol.HTTP,
            targets=[service],
        )
        # add a default action to the listener that will deny all requests that do not have the custom header
        http_listener.add_action(
            "default-action",
            action=elbv2.ListenerAction.fixed_response(
                status_code=403,
                content_type="text/plain",
                message_body="Access denied",
            ),
        )

        return cluster, alb, cloudfront_distribution
