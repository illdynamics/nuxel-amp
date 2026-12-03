# Run in the activated conda environment on Windows x64, with WiX 5+ and Inno Setup installed.
param([string]$Iscc = "ISCC.exe", [string]$Wix = "wix.exe")
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Set-Location $Root
function Run-Checked { param([string]$Program, [string[]]$Arguments) & $Program @Arguments; if ($LASTEXITCODE -ne 0) { throw "$Program failed: $LASTEXITCODE" } }
$Version = (python -c 'from nuxelamp import __version__; print(__version__)').Trim()
if ($LASTEXITCODE -ne 0) { throw 'Version read failed' }
New-Item -ItemType Directory -Force native | Out-Null
$CppWinRT=Join-Path $env:WindowsSdkDir "Include/$($env:WindowsSDKVersion.TrimEnd('\'))/cppwinrt"
Run-Checked cl.exe @("/I$CppWinRT",'/nologo','/std:c++17','/EHsc','/LD','/MT','/O2','packaging/desktop/native/windows.cpp','/link','/OUT:native/amp-media.dll','windowsapp.lib','runtimeobject.lib','user32.lib','kernel32.lib')
Run-Checked python @('-m','unittest','discover','-s','tests','-v')
Run-Checked python @('-m','PyInstaller','--noconfirm','--clean','packaging/desktop/nuxel-amp.spec')
$Bundle = (Resolve-Path 'dist/Nuxel Amp').Path
if (-not $env:CONDA_PREFIX) { throw 'CONDA_PREFIX is not set; run inside the activated conda environment' }
Run-Checked python @('packaging/desktop/pyi_gstreamer.py', $Bundle, $env:CONDA_PREFIX)
$Out = (New-Item -ItemType Directory -Force artifacts).FullName
# Sign after every bundling operation and before either installer is made.
# CI without owner credentials still builds developer artifacts, never a trusted release.
$Signer = $null
$SignArgs = @()
$Thumb = $env:AMP_SIGN_THUMBPRINT
$Provider = 'unsigned'
if ($env:AMP_SIGN_DLIB -or $env:AMP_SIGN_METADATA) {
    if ($Thumb) { throw 'Configure exactly one signing provider' }
    foreach ($p in @($env:AMP_SIGN_DLIB, $env:AMP_SIGN_METADATA, $env:AMP_SIGN_TOOL)) {
        if (-not $p -or -not (Test-Path -LiteralPath $p -PathType Leaf)) { throw 'Incomplete Artifact Signing configuration' }
    }
    $Signer = $env:AMP_SIGN_TOOL
    $SignArgs = @('sign','/fd','SHA256','/tr','http://timestamp.acs.microsoft.com','/td','SHA256','/dlib',$env:AMP_SIGN_DLIB,'/dmdf',$env:AMP_SIGN_METADATA)
    $Provider = 'azure-artifact-signing'
} elseif ($Thumb) {
    if ($Thumb -notmatch '\A[A-Fa-f0-9]{40}\z') { throw 'Invalid signing certificate thumbprint' }
    $Signer = (Get-Command signtool.exe -ErrorAction Stop).Source
    if (-not (Test-Path "Cert:\CurrentUser\My\$Thumb")) { throw 'Signing certificate missing from runner certificate store' }
    $SignArgs = @('sign','/sha1',$Thumb,'/fd','SHA256','/tr','http://timestamp.digicert.com','/td','SHA256')
    $Provider = 'certificate-store'
}
function Sign-AmpFile([string]$Path) {
    if (-not $Signer) { return }
    $sig = Get-AuthenticodeSignature -LiteralPath $Path
    # Catalog-only signatures on CI do not travel with copied DLLs.
    # Require a verifiable embedded signature, or sign the actual PE bytes.
    if ($sig.Status -ne 'Valid' -or -not $sig.TimeStamperCertificate -or $sig.SignatureType.ToString() -ne 'Authenticode') {
        Run-Checked $Signer ($SignArgs + @($Path))
    }
    Run-Checked $Signer @('verify','/pa',$Path)
    $sig = Get-AuthenticodeSignature -LiteralPath $Path
    if ($sig.Status -ne 'Valid' -or -not $sig.TimeStamperCertificate) { throw "Invalid or untimestamped signature: $Path" }
}
# Inspect every PE payload, not just the main EXE or filename suffix.
function Test-PE([string]$Path) {
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        if ($stream.Length -lt 64 -or $stream.ReadByte() -ne 77 -or $stream.ReadByte() -ne 90) { return $false }
        $reader = [System.IO.BinaryReader]::new($stream)
        $stream.Position = 60
        $offset = $reader.ReadUInt32()
        if ($offset -lt 64 -or $offset -gt ($stream.Length - 4)) { return $false }
        $stream.Position = $offset
        return ($reader.ReadUInt32() -eq 0x4550)
    }
    finally { $stream.Dispose() }
}
$Binaries = @(Get-ChildItem $Bundle -Recurse -File | Where-Object { Test-PE $_.FullName })
foreach ($required in @('harfbuzz.dll','cairo.dll','gtk-4-1.dll','Nuxel Amp.exe')) {
    if (-not ($Binaries | Where-Object Name -eq $required)) { throw "Required PE payload missing: $required" }
}
foreach ($Binary in $Binaries) { Sign-AmpFile $Binary.FullName }
$Inventory = @($Binaries | ForEach-Object {
    $sig = Get-AuthenticodeSignature -LiteralPath $_.FullName
    [PSCustomObject]@{File=$_.FullName.Substring($Bundle.Length+1); SHA256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash; Signature=$sig.Status.ToString(); Timestamped=[bool]$sig.TimeStamperCertificate; Signer=$sig.SignerCertificate.Subject}
})
ConvertTo-Json -InputObject $Inventory -Depth 3 | Set-Content (Join-Path $Out 'windows-binary-trust.json') -Encoding utf8
$SigningStatus = if ($Signer) { "Signing provider: $Provider; payload signatures verified" } else { 'UNSIGNED DEVELOPER PREVIEW: Smart App Control may block binaries; trusted owner certificate required' }
$SigningStatus | Set-Content (Join-Path $Out 'windows-signing-status.txt')
$Report = Join-Path $Out 'windows-smoke.txt'
Remove-Item $Report -ErrorAction SilentlyContinue
$Proc = Start-Process -FilePath (Join-Path $Bundle 'Nuxel Amp.exe') -ArgumentList @('--self-test', ('"'+$Report+'"')) -PassThru
if (-not $Proc.WaitForExit(600000)) { $Proc.Kill(); if (Test-Path $Report) { Get-Content $Report }; throw 'Desktop smoke timed out' }
if ($Proc.ExitCode -ne 0 -or -not (Test-Path $Report) -or -not ((Get-Content $Report -Raw).StartsWith('PASS:'))) { if (Test-Path $Report) { Get-Content $Report }; throw 'Frozen desktop smoke failed' }
$InnoArgs = @("/DVersion=$Version", "/DBundleDir=$Bundle", "/DOutDir=$Out")
if ($Signer) {
    $InnoArgs += '/DSignedBuild'
    # Quote each SignTool argument using Inno's literal quote token.
    # Signing inside Inno also covers its temporary setup executable.
    $InnoCommand = (@($Signer) + $SignArgs | ForEach-Object { '$q' + $_ + '$q' }) -join ' '
    $InnoArgs += ('/SAmpSign=' + $InnoCommand + ' $f')
}
$InnoArgs += 'packaging/windows/nuxel-amp.iss'
Run-Checked $Iscc $InnoArgs
Sign-AmpFile (Join-Path $Out "nuxel-amp-$Version-windows-x64-setup.exe")
Run-Checked $Wix @('build','-arch','x64', '-d', "Version=$Version", '-d', "BundleDir=$Bundle", '-o', (Join-Path $Out "nuxel-amp-$Version-windows-x64.msi"), 'packaging/windows/nuxel-amp.wxs')
Sign-AmpFile (Join-Path $Out "nuxel-amp-$Version-windows-x64.msi")
# Record exactly the two release installers, not Inno's cached signed uninstaller.
$Installers = @("nuxel-amp-$Version-windows-x64-setup.exe","nuxel-amp-$Version-windows-x64.msi") | ForEach-Object {
    $p = Join-Path $Out $_
    $sig = Get-AuthenticodeSignature -LiteralPath $p
    [PSCustomObject]@{File=$_; SHA256=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash; Signature=$sig.Status.ToString(); Timestamped=[bool]$sig.TimeStamperCertificate; Signer=$sig.SignerCertificate.Subject}
}
[PSCustomObject]@{Version=$Version; Provider=$Provider; Installers=@($Installers)} | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $Out 'windows-installer-trust.json') -Encoding utf8
Get-ChildItem $Out -File | Where-Object Extension -in '.exe','.msi' | ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(),$_.Name } | Set-Content (Join-Path $Out 'SHA256SUMS-windows.txt') -Encoding ascii
