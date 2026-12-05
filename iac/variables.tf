variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "us-east-1"
}

variable "aws_account_id" {
  description = "AWS account ID"
  type        = string
  default     = "554479277073"
}

variable "bucket_name" {
  description = "S3 bucket name — must be globally unique"
  type        = string
  default     = "aws-ai-code-generator-554479277073"
}

variable "html_file_name" {
  description = "HTML file served as the website index"
  type        = string
  default     = "section4_code_generation_guide.html"
}

variable "environment" {
  description = "Deployment environment tag"
  type        = string
  default     = "prod"
}
