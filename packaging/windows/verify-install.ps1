# Run on disposable native CI machine. Test both installers independently.
$ErrorActionPreference='Stop'
$Root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Set-Location $Root
$Version=(python -c 'from nuxelamp import __version__;print(__version__)').Trim()
$Out=(Resolve-Path artifacts).Path
$Install=Join-Path $env:ProgramFiles 'Nuxel Amp'
function Run-Process($File,$Args) {
    # The onedir bundle is very large (full GTK4 + GStreamer plugin sets), so a
    # silent per-machine install can take several minutes on a shared runner;
    # allow 30 minutes before declaring a timeout.
    $p=Start-Process -FilePath $File -ArgumentList $Args -PassThru
    if (-not $p.WaitForExit(1800000)) { $p.Kill(); throw "Timed out: $File" }
    if ($p.ExitCode -ne 0) { throw "Failed: $File ($($p.ExitCode))" }
}
function Probe($Name) {
    $Report=Join-Path $Out "$Name-smoke.txt"
    Remove-Item $Report -ErrorAction SilentlyContinue
    # Strip build environment so a missing bundled dependency is not masked.
    $OldPath=$env:Path
    $keys=@('CONDA_PREFIX','CONDA_DEFAULT_ENV','GI_TYPELIB_PATH','GST_PLUGIN_PATH','GST_PLUGIN_SYSTEM_PATH','GST_PLUGIN_PATH_1_0','GST_PLUGIN_SYSTEM_PATH_1_0','GST_PLUGIN_SCANNER','PYTHONPATH','GTK_PATH','GIO_EXTRA_MODULES','GST_REGISTRY','GST_REGISTRY_1_0','XDG_DATA_DIRS','GSETTINGS_SCHEMA_DIR')
    $old=@{}
    foreach($k in $keys){$old[$k]=[Environment]::GetEnvironmentVariable($k);[Environment]::SetEnvironmentVariable($k,$null)}
    try {
        $env:Path="$env:SystemRoot\System32;$env:SystemRoot"
        Run-Process (Join-Path $Install 'Nuxel Amp.exe') @('--self-test', ('"'+$Report+'"'))
        if (-not (Test-Path $Report) -or -not ((Get-Content $Report -Raw).StartsWith('PASS:'))) { throw "Installed probe failed: $Name" }
    } finally { $env:Path=$OldPath; foreach($k in $keys){[Environment]::SetEnvironmentVariable($k,$old[$k])} }
}
if(Test-Path $Install){throw 'Use a disposable clean runner, not an existing installation'}
Run-Process (Join-Path $Out "nuxel-amp-$Version-windows-x64-setup.exe") @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-')
try { Probe 'windows-exe-installed' } finally { Run-Process (Join-Path $Install 'unins000.exe') @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART') }
$Msi=Join-Path $Out "nuxel-amp-$Version-windows-x64.msi"
Run-Process msiexec.exe @('/i', ('"'+$Msi+'"'), '/qn','/norestart')
try { Probe 'windows-msi-installed' } finally { Run-Process msiexec.exe @('/x', ('"'+$Msi+'"'), '/qn','/norestart') }
