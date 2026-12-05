output "s3_bucket_name" {
  description = "S3 bucket name (used by CI deploy stage)"
  value       = aws_s3_bucket.website.id
}

output "s3_website_url" {
  description = "Direct S3 static website URL (HTTP only)"
  value       = "http://${aws_s3_bucket_website_configuration.website.website_endpoint}"
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID (used for cache invalidation)"
  value       = aws_cloudfront_distribution.website.id
}

output "cloudfront_url" {
  description = "CloudFront HTTPS URL — use this as your public website URL"
  value       = "https://${aws_cloudfront_distribution.website.domain_name}"
}
