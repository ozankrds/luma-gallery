param(
    [string]$Region = 'eu-central-1'
)

$ErrorActionPreference = 'Stop'
if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    throw 'AWS CLI was not found. Install it, then open a new PowerShell window.'
}

# Login remains interactive: the account owner completes it in their browser.
& aws login --profile luma-login --region $Region
if ($LASTEXITCODE -ne 0) { throw 'AWS login did not complete.' }

# Terraform can obtain temporary credentials through a standard process provider.
# The profile contains a command, not a stored password or persistent access key.
& aws configure set credential_process 'aws configure export-credentials --profile luma-login --format process' --profile luma-terraform
if ($LASTEXITCODE -ne 0) { throw 'Could not configure the Terraform credential profile.' }
& aws configure set region $Region --profile luma-terraform
if ($LASTEXITCODE -ne 0) { throw 'Could not configure the AWS region.' }

$identityJson = & aws sts get-caller-identity --profile luma-terraform --output json
if ($LASTEXITCODE -ne 0) { throw 'Could not verify the AWS identity.' }
$identity = $identityJson | ConvertFrom-Json
if ($identity.Arn -notmatch ':user/luma-bootstrap$') {
    throw 'The session is not the expected luma-bootstrap user. Sign in with that user and retry.'
}
Write-Host "Connected as luma-bootstrap in AWS account $($identity.Account)."
Write-Host 'No cloud resources have been created. Next, configure and review the budget Terraform plan.'
