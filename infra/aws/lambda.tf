# A durable HTTPS origin while CloudFront creation is blocked by new-account verification.
# Built React files stay in private S3; Lambda reads them using its narrowly scoped execution role.
data "archive_file" "frontend_server" {
  type             = "zip"
  source_file      = "${path.module}/../../hosting/handler.py"
  output_file_mode = "0644"
  output_path      = "${path.module}/.build/frontend-server.zip"
}

resource "aws_iam_role" "frontend" {
  name = "${var.name_prefix}-frontend-runtime"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_cloudwatch_log_group" "frontend" {
  name              = "/aws/lambda/${var.name_prefix}-frontend"
  retention_in_days = 7
}

resource "aws_iam_role_policy" "frontend" {
  name = "read-website-and-write-own-logs"
  role = aws_iam_role.frontend.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["s3:GetObject"], Resource = ["${aws_s3_bucket.frontend.arn}/*"] },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = ["${aws_cloudwatch_log_group.frontend.arn}:*"] },
    ]
  })
}

resource "aws_lambda_function" "frontend" {
  function_name    = "${var.name_prefix}-frontend"
  role             = aws_iam_role.frontend.arn
  runtime          = "python3.13"
  handler          = "handler.handler"
  filename         = data.archive_file.frontend_server.output_path
  source_code_hash = data.archive_file.frontend_server.output_base64sha256
  memory_size      = 128
  timeout          = 5
  # This new account has only 10 concurrent executions, so reserving 2 would breach
  # AWS's minimum unreserved pool of 10. The account-wide limit bounds concurrency.
  environment {
    variables = { FRONTEND_BUCKET = aws_s3_bucket.frontend.id }
  }
  depends_on = [aws_iam_role_policy.frontend]
}

resource "aws_lambda_function_url" "frontend" {
  function_name      = aws_lambda_function.frontend.function_name
  authorization_type = "NONE"
}

resource "aws_lambda_permission" "frontend_url" {
  statement_id           = "PublicWebsiteURL"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.frontend.function_name
  principal              = "*"
  function_url_auth_type = "NONE"
}

resource "aws_lambda_permission" "frontend_invoke" {
  statement_id             = "PublicWebsiteOnlyViaURL"
  action                   = "lambda:InvokeFunction"
  function_name            = aws_lambda_function.frontend.function_name
  principal                = "*"
  invoked_via_function_url = true
}

output "frontend_function_name" { value = aws_lambda_function.frontend.function_name }
