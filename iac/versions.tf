terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Remote state in S3 — run iac/bootstrap.sh once before first pipeline run
  backend "s3" {
    bucket = "terraform-state-554479277073"
    key    = "aws-ai-code-generator/terraform.tfstate"
    region = "us-east-1"
  }
}
