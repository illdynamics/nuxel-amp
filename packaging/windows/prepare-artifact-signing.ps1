# Invoked only by the protected main workflow after Azure OIDC login.
# No private keys, credentials or signing metadata are shipped in artifacts.
$ErrorActionPreference = 'Stop'
foreach ($name in @('AMP_AZURE_ENDPOINT','AMP_AZURE_ACCOUNT','AMP_AZURE_PROFILE')) {
    if (-not [Environment]::GetEnvironmentVariable($name)) { throw "Missing $name" }
}
if ($env:AMP_AZURE_ENDPOINT -notmatch '\Ahttps://[a-z0-9]+\.codesigning\.azure\.net/?\z') { throw 'Invalid Artifact Signing endpoint' }
$Tools = Join-Path $env:RUNNER_TEMP 'amp-signing-tools'
New-Item -ItemType Directory -Force $Tools | Out-Null
& nuget.exe install Microsoft.ArtifactSigning.Client -Version 1.0.151 -OutputDirectory $Tools -NonInteractive -Source 'https://api.nuget.org/v3/index.json'
if ($LASTEXITCODE -ne 0) { throw 'Artifact Signing client installation failed' }
& nuget.exe install Microsoft.Windows.SDK.BuildTools -Version 10.0.26100.4188 -OutputDirectory $Tools -NonInteractive -Source 'https://api.nuget.org/v3/index.json'
if ($LASTEXITCODE -ne 0) { throw 'Windows SDK signing tools installation failed' }
$SignTool = @(Get-ChildItem $Tools -Recurse -File -Filter signtool.exe | Where-Object { $_.Directory.Name -eq 'x64' })
$Dlib = @(Get-ChildItem $Tools -Recurse -File -Filter Azure.CodeSigning.Dlib.dll | Where-Object { $_.Directory.Name -eq 'x64' })
if ($SignTool.Count -ne 1 -or $Dlib.Count -ne 1) { throw 'Cannot uniquely locate x64 signing client' }
$Metadata = Join-Path $Tools 'metadata.json'
@{
    Endpoint=$env:AMP_AZURE_ENDPOINT
    CodeSigningAccountName=$env:AMP_AZURE_ACCOUNT
    CertificateProfileName=$env:AMP_AZURE_PROFILE
    CorrelationId=$env:GITHUB_RUN_ID
    ExcludeCredentials=@('EnvironmentCredential','WorkloadIdentityCredential','ManagedIdentityCredential','SharedTokenCacheCredential','VisualStudioCredential','VisualStudioCodeCredential','AzurePowerShellCredential','AzureDeveloperCliCredential','InteractiveBrowserCredential')
} | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $Metadata -Encoding utf8
@("AMP_SIGN_TOOL=$($SignTool[0].FullName)","AMP_SIGN_DLIB=$($Dlib[0].FullName)","AMP_SIGN_METADATA=$Metadata") | Add-Content -LiteralPath $env:GITHUB_ENV -Encoding utf8
