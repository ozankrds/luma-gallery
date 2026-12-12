output "frontend_bucket" {
  value = aws_s3_bucket.frontend.id
}

output "cloudfront_distribution_id" {
  value = try(aws_cloudfront_distribution.frontend[0].id, null)
}

output "frontend_url" {
  value = var.enable_cloudfront ? "https://${aws_cloudfront_distribution.frontend[0].domain_name}" : trimsuffix(aws_lambda_function_url.frontend.function_url, "/")
}
