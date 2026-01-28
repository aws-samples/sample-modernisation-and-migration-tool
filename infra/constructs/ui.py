import datetime

from aws_cdk import (
    Aws,
    Duration,
    RemovalPolicy,
)
from aws_cdk import (
    aws_cloudfront as cloudfront,
)
from aws_cdk import (
    aws_cloudfront_origins as origins,
)
from aws_cdk import (
    aws_iam as iam,
)
from aws_cdk import (
    aws_s3 as s3,
)
from aws_cdk import (
    aws_s3_deployment as s3deploy,
)
from aws_cdk import (
    aws_secretsmanager as secretsmanager,
)
from constructs import Construct

from infra.config import AppConfig


class UIConstruct(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: AppConfig,
        userpool_id: str,
        userpool_client_id: str,
        identity_pool_id: str,
        websocket_url: str,
        http_api_url: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config
        self.scope = scope
        self.websocket_url = websocket_url
        self.http_api_url = http_api_url
        self.userpool_id = userpool_id
        self.userpool_client_id = userpool_client_id
        self.identity_pool_id = identity_pool_id

        self.website_bucket = self._create_website_bucket()
        self.origin_verify_secret = self._create_origin_verify_secret()
        self.distribution = self._create_cloudfront_distribution()

        self._deploy_frontend()

    def _create_website_bucket(self) -> s3.Bucket:
        # Disable auto_delete_objects when using existing role to avoid creating additional roles
        auto_delete = not bool(self.config.existing_role_arn)

        access_logs_bucket = s3.Bucket(
            self,
            f"{self.config.stack_name}-website-access-logs-bucket",
            bucket_name=f"{self.config.stack_name.lower()}-website-access-logs-bucket-{Aws.ACCOUNT_ID}",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=auto_delete,
            enforce_ssl=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
        )

        return s3.Bucket(
            self,
            f"{self.config.stack_name}-website-bucket",
            bucket_name=f"{self.config.stack_name.lower()}-website-bucket-{Aws.ACCOUNT_ID}",
            removal_policy=RemovalPolicy.DESTROY,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            auto_delete_objects=auto_delete,
            enforce_ssl=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            server_access_logs_bucket=access_logs_bucket,
        )

    def _create_origin_verify_secret(self) -> secretsmanager.Secret:
        return secretsmanager.Secret(
            self,
            f"{self.config.stack_name}-OriginVerifySecret",
            removal_policy=RemovalPolicy.DESTROY,
            description="Origin verification header value for CloudFront to API Gateway communication",
            generate_secret_string=secretsmanager.SecretStringGenerator(
                exclude_punctuation=True,
                generate_string_key="headerValue",
                secret_string_template="{}",
            ),
        )

    def _create_cloudfront_distribution(self) -> cloudfront.Distribution:
        auto_delete = not bool(self.config.existing_role_arn)

        cloudfront_access_logs_bucket = s3.Bucket(
            self,
            f"{self.config.stack_name}-cloudfront-access-logs-bucket",
            bucket_name=f"{self.config.stack_name.lower()}-cloudfront-access-logs-bucket-{Aws.ACCOUNT_ID}",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=auto_delete,
            enforce_ssl=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            object_ownership=s3.ObjectOwnership.OBJECT_WRITER,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="DeleteOldLogs",
                    enabled=True,
                    expiration=Duration.days(7),
                    abort_incomplete_multipart_upload_after=Duration.days(1),
                )
            ],
        )

        # Create Origin Access Control
        oac = cloudfront.CfnOriginAccessControl(
            self,
            f"{self.config.stack_name}-S3OAC",
            origin_access_control_config=cloudfront.CfnOriginAccessControl.OriginAccessControlConfigProperty(
                name=f"{self.config.stack_name}-S3OAC",
                origin_access_control_origin_type="s3",
                signing_behavior="always",
                signing_protocol="sigv4",
                description=f"Origin Access Control for {self.config.stack_name}",
            ),
        )

        # Create S3 origin
        s3_origin = origins.S3Origin(
            self.website_bucket,
            # origin_access_control_id=oac.attr_id,
            # origin_access_identity=None
        )

        distribution = cloudfront.Distribution(
            self,
            f"{self.config.stack_name}-Distribution",
            default_root_object="index.html",
            default_behavior=cloudfront.BehaviorOptions(
                origin=s3_origin,
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                compress=True,
            ),
            error_responses=[
                cloudfront.ErrorResponse(
                    http_status=404,
                    response_http_status=200,
                    response_page_path="/index.html",
                    ttl=Duration.seconds(0),
                ),
            ],
            enable_ipv6=False,
            enable_logging=True,
            log_bucket=cloudfront_access_logs_bucket,
        )

        # Grant CloudFront access to S3 bucket
        self.website_bucket.add_to_resource_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                principals=[iam.ServicePrincipal("cloudfront.amazonaws.com")],
                actions=["s3:GetObject"],
                resources=[f"{self.website_bucket.bucket_arn}/*"],
                conditions={
                    "StringEquals": {
                        "AWS:SourceArn": f"arn:aws:cloudfront::{self.scope.account}:distribution/{distribution.distribution_id}"  # noqa: E501
                    }
                },
            )
        )

        return distribution

    def _deploy_frontend(self):
        current_time = datetime.datetime.now().isoformat() + "Z"
        # Skip frontend deployment when using existing role to avoid creating additional roles

        aws_exports = s3deploy.Source.json_data(
            "aws-exports.json",
            {
                "region": self.scope.region,
                "Auth": {
                    "Cognito": {
                        "userPoolId": self.userpool_id,
                        "userPoolClientId": self.userpool_client_id,
                        "identityPoolId": self.identity_pool_id,
                    },
                },
                "API": {
                    "WebSocket": {
                        "endpoint": self.websocket_url,
                    },
                    "HTTP": {
                        "endpoint": self.http_api_url,
                    },
                },
                "lastUpdated": current_time,
            },
        )

        frontend_asset = s3deploy.Source.asset("ui/build")

        s3deploy.BucketDeployment(
            self,
            f"{self.config.stack_name}-UserInterfaceDeployment",
            prune=False,
            sources=[frontend_asset, aws_exports],
            destination_bucket=self.website_bucket,
            distribution=self.distribution,
            distribution_paths=["/*"],
            cache_control=[
                s3deploy.CacheControl.set_public(),
                s3deploy.CacheControl.max_age(Duration.days(1)),
            ],
        )
