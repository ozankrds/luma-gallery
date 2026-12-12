locals {
  # This repository was created after GitHub's 2026-07-15 immutable-subject rollout.
  oidc_repository   = "${split("/", var.repository)[0]}@${var.repository_owner_id}/${split("/", var.repository)[1]}@${var.repository_id}"
  frontend_bucket   = "arn:aws:s3:::luma-gallery-${var.aws_account_id}-frontend"
  frontend_role     = "arn:aws:iam::${var.aws_account_id}:role/luma-gallery-frontend-runtime"
  frontend_function = "arn:aws:lambda:eu-central-1:${var.aws_account_id}:function:luma-gallery-frontend"
}

resource "aws_iam_openid_connect_provider" "github" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

resource "aws_iam_role" "github" {
  for_each = toset(["plan", "deploy"])
  name     = "luma-gallery-github-${each.value}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRoleWithWebIdentity"
      Principal = { Federated = aws_iam_openid_connect_provider.github.arn }
      Condition = { StringEquals = {
        "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        "token.actions.githubusercontent.com:sub" = each.value == "deploy" ? "repo:${local.oidc_repository}:ref:refs/heads/main" : "repo:${local.oidc_repository}:pull_request"
      } }
    }]
  })
}

resource "aws_iam_role_policy" "read" {
  for_each = aws_iam_role.github
  name     = "read-luma-frontend"
  role     = each.value.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["s3:Get*", "s3:ListBucket", "s3:ListBucketVersions"], Resource = [local.frontend_bucket] },
      { Effect = "Allow", Action = ["s3:GetObject"], Resource = ["${local.frontend_bucket}/*"] },
      { Effect = "Allow", Action = ["lambda:Get*", "lambda:ListTags", "lambda:ListVersionsByFunction"], Resource = [local.frontend_function] },
      { Effect = "Allow", Action = ["iam:GetRole", "iam:GetRolePolicy", "iam:ListRolePolicies", "iam:ListAttachedRolePolicies"], Resource = [local.frontend_role] },
      { Effect = "Allow", Action = ["cloudfront:Get*", "cloudfront:ListTagsForResource", "logs:DescribeLogGroups", "logs:ListTagsForResource"], Resource = ["*"] },
    ]
  })
}

resource "aws_iam_role_policy" "deploy" {
  name = "deploy-luma-frontend"
  role = aws_iam_role.github["deploy"].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["s3:CreateBucket", "s3:DeleteBucket", "s3:PutBucket*", "s3:DeleteBucketPolicy", "s3:PutEncryptionConfiguration", "s3:PutLifecycleConfiguration"], Resource = [local.frontend_bucket] },
      { Effect = "Allow", Action = ["s3:PutObject", "s3:DeleteObject", "s3:ListBucketVersions", "s3:DeleteObjectVersion"], Resource = [local.frontend_bucket, "${local.frontend_bucket}/*"] },
      { Effect = "Allow", Action = ["lambda:CreateFunction", "lambda:UpdateFunctionCode", "lambda:UpdateFunctionConfiguration", "lambda:DeleteFunction", "lambda:TagResource", "lambda:UntagResource", "lambda:CreateFunctionUrlConfig", "lambda:UpdateFunctionUrlConfig", "lambda:DeleteFunctionUrlConfig", "lambda:AddPermission", "lambda:RemovePermission"], Resource = [local.frontend_function] },
      { Effect = "Allow", Action = ["iam:PassRole"], Resource = [local.frontend_role], Condition = { StringEquals = { "iam:PassedToService" = "lambda.amazonaws.com" } } },
      { Effect = "Allow", Action = ["logs:CreateLogGroup", "logs:DeleteLogGroup", "logs:PutRetentionPolicy", "logs:TagResource", "logs:UntagResource"], Resource = ["arn:aws:logs:eu-central-1:${var.aws_account_id}:log-group:/aws/lambda/luma-gallery-frontend", "arn:aws:logs:eu-central-1:${var.aws_account_id}:log-group:/aws/lambda/luma-gallery-frontend:*"] },
    ]
  })
}

output "aws_plan_role" { value = aws_iam_role.github["plan"].arn }
output "aws_deploy_role" { value = aws_iam_role.github["deploy"].arn }
