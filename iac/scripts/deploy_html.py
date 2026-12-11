"""
Uploads the HTML guide to S3 and invalidates the CloudFront cache.

Required environment variables:
    S3_BUCKET_NAME         Target S3 bucket name
    CF_DISTRIBUTION_ID     CloudFront distribution ID

Optional environment variables:
    HTML_SOURCE   Local path to the HTML file  (default: "section4_code_generation_guide (1).html")
    HTML_DEST     S3 object key                (default: "section4_code_generation_guide.html")
    CF_URL        Printed at the end for convenience

Usage (local):
    source .venv/bin/activate
    export S3_BUCKET_NAME=aws-ai-code-generator-554479277073
    export CF_DISTRIBUTION_ID=EXAMPLEID
    python scripts/deploy_html.py

Usage (CI — env vars injected by GitHub Actions from terraform outputs):
    python scripts/deploy_html.py
"""

import os
import sys
import uuid

import boto3
from botocore.exceptions import ClientError


HTML_SOURCE = os.environ.get("HTML_SOURCE", "section4_code_generation_guide (1).html")
HTML_DEST   = os.environ.get("HTML_DEST",   "section4_code_generation_guide.html")


def upload_to_s3(bucket: str, source: str, dest: str) -> None:
    if not os.path.exists(source):
        print(f"Error: source file not found: {source}", file=sys.stderr)
        sys.exit(1)

    s3 = boto3.client("s3")
    try:
        s3.upload_file(
            source,
            bucket,
            dest,
            ExtraArgs={
                "ContentType":  "text/html",
                "CacheControl": "max-age=3600",
            },
        )
        print(f"Uploaded → s3://{bucket}/{dest}")
    except ClientError as exc:
        print(f"S3 upload failed: {exc}", file=sys.stderr)
        sys.exit(1)


def invalidate_cloudfront(distribution_id: str) -> None:
    cf = boto3.client("cloudfront")
    try:
        response = cf.create_invalidation(
            DistributionId=distribution_id,
            InvalidationBatch={
                "Paths": {"Quantity": 1, "Items": ["/*"]},
                "CallerReference": str(uuid.uuid4()),
            },
        )
        inv_id = response["Invalidation"]["Id"]
        print(f"CloudFront invalidation created: {inv_id}")
    except ClientError as exc:
        print(f"CloudFront invalidation failed: {exc}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    bucket = os.environ.get("S3_BUCKET_NAME")
    cf_id  = os.environ.get("CF_DISTRIBUTION_ID")
    cf_url = os.environ.get("CF_URL", "")

    if not bucket or not cf_id:
        print(
            "Error: S3_BUCKET_NAME and CF_DISTRIBUTION_ID must be set.",
            file=sys.stderr,
        )
        sys.exit(1)

    upload_to_s3(bucket, HTML_SOURCE, HTML_DEST)
    invalidate_cloudfront(cf_id)

    public_url = f"{cf_url}/{HTML_DEST}" if cf_url else f"s3://{bucket}/{HTML_DEST}"
    print(f"\n✅ Live at: {public_url}")


if __name__ == "__main__":
    main()
