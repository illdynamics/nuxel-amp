# Run on disposable native CI machine. Test both installers independently.
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Set-Location $Root
$Version = (python -c 'from nuxelamp import __version__; print(__version__)').Trim()
$Out = (Resolve-Path artifacts).Path
$Install = Join-Path $env:ProgramFiles 'Nuxel Amp'

function Quote-Arg([string]$Arg) {
    # Start-Process joins arguments with spaces. Keep arguments with embedded
    # spaces intact; the caller may already supply explicit quotes for paths.
    if ($Arg -match '\s' -and $Arg -notmatch '^".*"$') {
        return '"' + $Arg + '"'
    }
    return $Arg
}

function Run-Process {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $false)][string[]]$ArgumentList = @()
    )

    $quoted = @($ArgumentList | ForEach-Object { Quote-Arg $_ })
    $argLine = $quoted -join ' '
    Write-Host "##[group]Run: $FilePath $argLine"

    $p = Start-Process -FilePath $FilePath -ArgumentList $argLine -PassThru

    # Inno Setup's bootstrap process stays alive while the extracted child
    # installer runs, so waiting on the bootstrap is sufficient for the EXE.
    # msiexec also stays alive until the transaction finishes.
    if (-not $p.WaitForExit(1800000)) {
        $p.Kill()
        throw "Timed out (30 min): $FilePath"
    }
    if ($p.ExitCode -ne 0) {
        throw "Failed: $FilePath (exit code $($p.ExitCode))"
    }

    Write-Host "##[endgroup]"
}

# Verify identical payload bytes after each independent installation.
$Inventory = @(Get-Content (Join-Path $Out 'windows-binary-trust.json') -Raw | ConvertFrom-Json)
$InstallerTrust = Get-Content (Join-Path $Out 'windows-installer-trust.json') -Raw | ConvertFrom-Json
$RequireSignature = $InstallerTrust.Provider -ne 'unsigned'
$VerifiedInstalls = @()
function Verify-InstalledPayload([string]$Name) {
    foreach ($item in $Inventory) {
        $p = Join-Path $Install $item.File
        if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { throw "Missing installed binary: $p" }
        if ((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $item.SHA256) { throw "Installed binary changed: $p" }
        if ($RequireSignature) {
            $sig = Get-AuthenticodeSignature -LiteralPath $p
            if ($sig.Status -ne 'Valid' -or -not $sig.TimeStamperCertificate) { throw "Installed binary signature invalid: $p" }
        }
    }
    if ($Name -eq 'windows-exe-installed' -and $RequireSignature) {
        $sig = Get-AuthenticodeSignature -LiteralPath (Join-Path $Install 'unins000.exe')
        if ($sig.Status -ne 'Valid' -or -not $sig.TimeStamperCertificate) { throw 'Installed Inno uninstaller signature invalid' }
    }
    "$Name verified $($Inventory.Count) installed PE hashes; signed=$RequireSignature" | Set-Content (Join-Path $Out "$Name-trust.txt")
}
function Probe([string]$Name) {
    Verify-InstalledPayload $Name
    $Report = Join-Path $Out "$Name-smoke.txt"
    Remove-Item $Report -ErrorAction SilentlyContinue

    # Strip build environment so a missing bundled dependency is not masked.
    $OldPath = $env:Path
    $keys = @(
        'CONDA_PREFIX', 'CONDA_DEFAULT_ENV', 'GI_TYPELIB_PATH', 'GST_PLUGIN_PATH',
        'GST_PLUGIN_SYSTEM_PATH', 'GST_PLUGIN_PATH_1_0', 'GST_PLUGIN_SYSTEM_PATH_1_0',
        'GST_PLUGIN_SCANNER', 'PYTHONPATH', 'GTK_PATH', 'GIO_EXTRA_MODULES',
        'GST_REGISTRY', 'GST_REGISTRY_1_0', 'XDG_DATA_DIRS', 'GSETTINGS_SCHEMA_DIR'
    )
    $old = @{}
    foreach ($k in $keys) {
        $old[$k] = [Environment]::GetEnvironmentVariable($k)
        [Environment]::SetEnvironmentVariable($k, $null)
    }

    try {
        $env:Path = "$env:SystemRoot\System32;$env:SystemRoot"
        $exe = Join-Path $Install 'Nuxel Amp.exe'
        try {
            Run-Process $exe @('--self-test', ('"' + $Report + '"'))
        }
        catch {
            if (Test-Path $Report) { Get-Content $Report }
            throw
        }
        if (-not (Test-Path $Report) -or -not ((Get-Content $Report -Raw).StartsWith('PASS:'))) {
            if (Test-Path $Report) { Get-Content $Report }
            throw "Installed probe failed: $Name"
        }
    }
    finally {
        $env:Path = $OldPath
        foreach ($k in $keys) {
            [Environment]::SetEnvironmentVariable($k, $old[$k])
        }
    }
}

if (Test-Path $Install) { throw 'Use a disposable clean runner, not an existing installation' }

# EXE installer: silent per-machine install, probe, then silent uninstall.
$SetupExe = Join-Path $Out "nuxel-amp-$Version-windows-x64-setup.exe"
Run-Process $SetupExe @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-')
try { Probe 'windows-exe-installed'; $VerifiedInstalls += 'exe' } finally {
    Run-Process (Join-Path $Install 'unins000.exe') @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART')
}

# MSI installer: silent install, probe, then silent uninstall.
$Msi = Join-Path $Out "nuxel-amp-$Version-windows-x64.msi"
Run-Process msiexec.exe @('/i', ('"' + $Msi + '"'), '/qn', '/norestart')
try { Probe 'windows-msi-installed'; $VerifiedInstalls += 'msi' } finally {
    Run-Process msiexec.exe @('/x', ('"' + $Msi + '"'), '/qn', '/norestart')
}

# Emit final evidence only after both real install/launch/uninstall sequences.
[PSCustomObject]@{Version=$Version; Provider=$InstallerTrust.Provider; BinaryCount=$Inventory.Count; VerifiedInstalls=@($VerifiedInstalls); SignaturesRequired=$RequireSignature; Installers=@($InstallerTrust.Installers)} | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $Out 'windows-release-trust.json') -Encoding utf8
