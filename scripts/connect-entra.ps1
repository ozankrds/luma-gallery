[CmdletBinding()]
param(
    [ValidatePattern('^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')]
    [string]$TenantId
)

$ErrorActionPreference = 'Stop'
$azCommand = Get-Command az -ErrorAction SilentlyContinue
$azCandidates = @(
    $azCommand.Source,
    "$env:ProgramFiles\Microsoft SDKs\Azure\CLI2\wbin\az.cmd",
    "${env:ProgramFiles(x86)}\Microsoft SDKs\Azure\CLI2\wbin\az.cmd"
)
$azLauncher = $azCandidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
if (-not $azLauncher) {
    throw 'Azure CLI is not installed. Install the official Microsoft.AzureCLI package first.'
}

Write-Host 'Select the university/work account that owns the intended Entra directory.'
$loginArguments = @('login', '--allow-no-subscriptions', '--query', '[].{tenantId:tenantId,name:name}', '--output', 'json')
if ($TenantId) {
    $loginArguments += @('--tenant', $TenantId)
}
& $azLauncher @loginArguments
if ($LASTEXITCODE -ne 0) {
    throw 'Microsoft sign-in did not finish. Review the sign-in error before planning identity resources.'
}

Write-Host 'Directory sign-in finished. The tenant IDs above are public identifiers; never share tokens or codes.'
