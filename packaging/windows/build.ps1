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
# Record trust and architecture before installer packaging. A trusted code
# signing certificate must be provisioned by the owner; never fake a signature.
$Signer = $null
$Thumb = $env:AMP_SIGN_THUMBPRINT
if ($Thumb) {
    if ($Thumb -notmatch '^[A-Fa-f0-9]{40}
Remove-Item $Report -ErrorAction SilentlyContinue
$Proc = Start-Process -FilePath (Join-Path $Bundle 'Nuxel Amp.exe') -ArgumentList @('--self-test', ('"'+$Report+'"')) -PassThru
if (-not $Proc.WaitForExit(600000)) { $Proc.Kill(); if (Test-Path $Report) { Get-Content $Report }; throw 'Desktop smoke timed out' }
if ($Proc.ExitCode -ne 0 -or -not (Test-Path $Report) -or -not ((Get-Content $Report -Raw).StartsWith('PASS:'))) { if (Test-Path $Report) { Get-Content $Report }; throw 'Frozen desktop smoke failed' }
$InnoArgs = @("/DVersion=$Version", "/DBundleDir=$Bundle", "/DOutDir=$Out")
if ($Signer) {
    # Inno's $q and $f tokens quote the tool and supply each temporary signed file.
    $InnoArgs += '/DSignedBuild'
    $InnoArgs += ('/SAmpSign=$q' + $Signer + '$q sign /sha1 ' + $Thumb + ' /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $f')
}
$InnoArgs += 'packaging/windows/nuxel-amp.iss'
Run-Checked $Iscc $InnoArgs
Sign-AmpFile (Join-Path $Out "nuxel-amp-$Version-windows-x64-setup.exe")
Run-Checked $Wix @('build','-arch','x64', '-d', "Version=$Version", '-d', "BundleDir=$Bundle", '-o', (Join-Path $Out "nuxel-amp-$Version-windows-x64.msi"), 'packaging/windows/nuxel-amp.wxs')
Sign-AmpFile (Join-Path $Out "nuxel-amp-$Version-windows-x64.msi")
Get-ChildItem $Out -File | Where-Object Extension -in '.exe','.msi' | ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(),$_.Name } | Set-Content (Join-Path $Out 'SHA256SUMS-windows.txt') -Encoding ascii
) { throw 'Invalid signing certificate thumbprint' }
    $Signer = (Get-Command signtool.exe -ErrorAction Stop).Source
    if (-not (Test-Path "Cert:\CurrentUser\My\$Thumb")) { throw 'Signing certificate missing from runner certificate store' }
}
function Sign-AmpFile([string]$Path) {
    if (-not $Signer) { return }
    if ((Get-AuthenticodeSignature -FilePath $Path).Status -eq 'Valid') { return }
    Run-Checked $Signer @('sign','/sha1',$Thumb,'/fd','SHA256','/tr','http://timestamp.digicert.com','/td','SHA256',$Path)
    Run-Checked $Signer @('verify','/pa',$Path)
}
$Binaries = Get-ChildItem $Bundle -Recurse -File | Where-Object Extension -in '.dll','.exe','.pyd'
foreach ($Binary in $Binaries) { Sign-AmpFile $Binary.FullName }
$Binaries | ForEach-Object {
    [PSCustomObject]@{File=$_.FullName.Substring($Bundle.Length+1); SHA256=(Get-FileHash $_.FullName -Algorithm SHA256).Hash; Signature=(Get-AuthenticodeSignature -FilePath $_.FullName).Status.ToString()}
} | ConvertTo-Json -Depth 3 | Set-Content (Join-Path $Out 'windows-binary-trust.json') -Encoding utf8
$SigningStatus = if ($Signer) { 'Trusted signing configured; signatures checked' } else { 'UNSIGNED DEVELOPER PREVIEW: Smart App Control may block binaries; trusted owner certificate required' }
$SigningStatus | Set-Content (Join-Path $Out 'windows-signing-status.txt')
$Report = Join-Path $Out 'windows-smoke.txt'
Remove-Item $Report -ErrorAction SilentlyContinue
$Proc = Start-Process -FilePath (Join-Path $Bundle 'Nuxel Amp.exe') -ArgumentList @('--self-test', ('"'+$Report+'"')) -PassThru
if (-not $Proc.WaitForExit(600000)) { $Proc.Kill(); if (Test-Path $Report) { Get-Content $Report }; throw 'Desktop smoke timed out' }
if ($Proc.ExitCode -ne 0 -or -not (Test-Path $Report) -or -not ((Get-Content $Report -Raw).StartsWith('PASS:'))) { if (Test-Path $Report) { Get-Content $Report }; throw 'Frozen desktop smoke failed' }
Run-Checked $Iscc @("/DVersion=$Version", "/DBundleDir=$Bundle", "/DOutDir=$Out", 'packaging/windows/nuxel-amp.iss')
Run-Checked $Wix @('build','-arch','x64', '-d', "Version=$Version", '-d', "BundleDir=$Bundle", '-o', (Join-Path $Out "nuxel-amp-$Version-windows-x64.msi"), 'packaging/windows/nuxel-amp.wxs')
Get-ChildItem $Out -File | Where-Object Extension -in '.exe','.msi' | ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(),$_.Name } | Set-Content (Join-Path $Out 'SHA256SUMS-windows.txt') -Encoding ascii
