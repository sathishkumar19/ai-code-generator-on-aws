"""
One-time setup: creates the S3 bucket that stores Terraform remote state.
Run once locally before the first GitHub Actions pipeline run.

Usage:
    source .venv/bin/activate
    python scripts/bootstrap.py
"""

import sys
import boto3
from botocore.exceptions import ClientError

STATE_BUCKET = "terraform-state-554479277073"
REGION = "us-east-1"


def create_state_bucket() -> None:
    s3 = boto3.client("s3", region_name=REGION)

    try:
        if REGION == "us-east-1":
            s3.create_bucket(Bucket=STATE_BUCKET)
        else:
            s3.create_bucket(
                Bucket=STATE_BUCKET,
                CreateBucketConfiguration={"LocationConstraint": REGION},
            )
        print(f"Created bucket: {STATE_BUCKET}")
    except ClientError as exc:
        code = exc.response["Error"]["Code"]
        if code == "BucketAlreadyOwnedByYou":
            print(f"Bucket already exists (owned by you): {STATE_BUCKET}")
        else:
            print(f"Error creating bucket: {exc}", file=sys.stderr)
            sys.exit(1)

    s3.put_bucket_versioning(
        Bucket=STATE_BUCKET,
        VersioningConfiguration={"Status": "Enabled"},
    )
    print("Versioning enabled")

    s3.put_public_access_block(
        Bucket=STATE_BUCKET,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        },
    )
    print("Public access blocked")

    print(f"\n✅ Terraform state bucket ready: s3://{STATE_BUCKET}")


if __name__ == "__main__":
    create_state_bucket()
