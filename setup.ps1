#Requires -Version 5.1
$ErrorActionPreference = 'Stop'

# Native tools report failure through $LASTEXITCODE. Stop PowerShell 7.4+
# from converting their stderr output into terminating errors.
if (Get-Variable -Name 'PSNativeCommandUseErrorActionPreference' -Scope Global -ErrorAction SilentlyContinue) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$ScriptRoot = $PSScriptRoot
if (-not $ScriptRoot -and $MyInvocation.MyCommand.Path) { $ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path }

function Write-Section {
    param([string]$Message)
    Write-Host ""
    Write-Host "=== $Message ===" -ForegroundColor Cyan
}

function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user    = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = @($machine, $user) -join ';'
}

function Test-IsAdmin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Install-Scoop {
    if (Get-Command scoop -ErrorAction SilentlyContinue) {
        Write-Host "Scoop already installed at: $((Get-Command scoop).Source)"
        return
    }
    Write-Host "Installing Scoop (non-admin)..."
    $current = Get-ExecutionPolicy -Scope CurrentUser
    if ($current -notin 'RemoteSigned', 'Unrestricted', 'Bypass') {
        Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
    }
    Invoke-RestMethod -Uri https://get.scoop.sh | Invoke-Expression
    Refresh-Path
    if (-not (Get-Command scoop -ErrorAction SilentlyContinue)) {
        throw "Scoop is still not available on PATH after installation. Open a new shell and re-run."
    }
}

function Install-Git {
    if (Get-Command git -ErrorAction SilentlyContinue) {
        Write-Host "Git already available at: $((Get-Command git).Source)"
        return
    }
    Write-Host "Installing git via scoop..."
    # A fresh scoop install is out of date and would auto-run 'scoop update',
    # which needs git. Skip that update until git is on PATH.
    & scoop install git --no-update-scoop
    if ($LASTEXITCODE -ne 0) { throw "Failed to install git via scoop (exit code $LASTEXITCODE)." }
    Refresh-Path
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw "git is still not available on PATH after installation. Open a new shell and re-run."
    }
}

function Test-IsJunction {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return $false }
    $item = Get-Item -LiteralPath $Path -Force
    return [bool]($item.Attributes -band [IO.FileAttributes]::ReparsePoint)
}

function Get-JunctionTarget {
    param([string]$Path)
    $item = Get-Item -LiteralPath $Path -Force
    return ($item.Target | Select-Object -First 1)
}

function New-DotfilesJunction {
    param(
        [Parameter(Mandatory)][string]$Source,
        [Parameter(Mandatory)][string]$Target
    )

    if (-not (Test-Path -LiteralPath $Source -PathType Container)) {
        Write-Warning "Source directory does not exist, skipping: $Source"
        return
    }
    $sourceFull = (Resolve-Path -LiteralPath $Source).ProviderPath.TrimEnd('\')

    if (Test-Path -LiteralPath $Target) {
        if (Test-IsJunction -Path $Target) {
            $existing = (Get-JunctionTarget -Path $Target)
            if ($existing) { $existing = $existing.TrimEnd('\') }
            if ($existing -and ($existing -ieq $sourceFull)) {
                Write-Host "Junction already correct: $Target -> $sourceFull"
                return
            }
            Write-Host "Removing existing junction/symlink: $Target"
            & cmd /c rmdir """$Target""" | Out-Null
        } else {
            Write-Host "Removing existing directory: $Target"
            Remove-Item -LiteralPath $Target -Recurse -Force
        }
    }

    $parent = Split-Path -Parent $Target
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }

    Write-Host "Creating junction: $Target -> $sourceFull"
    New-Item -ItemType Junction -Path $Target -Value $sourceFull | Out-Null
}

function Test-InDotfilesRepo {
    param([string]$Path)
    if (-not $Path) { return $false }
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) { return $false }
    $markers = @('setup.ps1', 'packages\scoop.json')
    foreach ($m in $markers) {
        if (-not (Test-Path -LiteralPath (Join-Path $Path $m))) { return $false }
    }
    return $true
}

function Sync-Submodules {
    param([Parameter(Mandatory)][string]$RepoRoot)
    if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot '.gitmodules'))) { return }
    Write-Host "Updating git submodules (recursive)..."
    Push-Location $RepoRoot
    try {
        & git submodule update --init --recursive
        if ($LASTEXITCODE -ne 0) { throw "git submodule update failed with exit code $LASTEXITCODE." }
    } finally {
        Pop-Location
    }
}

function Get-PackageList {
    param([Parameter(Mandatory)][string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    @(Get-Content -LiteralPath $Path | Where-Object { $_ -match '\S' -and $_ -notmatch '^\s*#' })
}

function Install-CargoCrates {
    $file = Join-Path $ScriptRoot 'packages\cargo'
    if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
        Write-Warning "cargo not found; skipping crates from $file."
        return
    }
    $crates = Get-PackageList -Path $file
    if ($crates.Count -eq 0) { return }
    Write-Host "Installing cargo crates: $($crates -join ', ')"
    foreach ($crate in $crates) {
        & cargo install --locked $crate
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "cargo install failed for: $crate"
        } else {
            Write-Host "cargo: $crate installed."
        }
    }
}

function Install-NpmPackages {
    $file = Join-Path $ScriptRoot 'packages\npm.json'
    if (-not (Test-Path -LiteralPath $file)) { return }
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Write-Warning "npm not found; skipping npm packages from $file."
        return
    }
    $deps = @((Get-Content -LiteralPath $file -Raw | ConvertFrom-Json).dependencies.PSObject.Properties | ForEach-Object { $_.Name })
    if ($deps.Count -eq 0) { return }
    Write-Host "Installing npm packages: $($deps -join ', ')"
    & npm install -g @deps
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "npm install -g failed."
    } else {
        Write-Host "npm packages installed."
    }
}

function Install-PipPackages {
    $file = Join-Path $ScriptRoot 'packages\requirements.txt'
    if (-not (Get-Command pipx -ErrorAction SilentlyContinue)) {
        Write-Warning "pipx not found; skipping pip packages from $file."
        return
    }
    $pkgs = Get-PackageList -Path $file
    if ($pkgs.Count -eq 0) { return }
    Write-Host "Installing pip packages: $($pkgs -join ', ')"
    foreach ($pkg in $pkgs) {
        & pipx install $pkg
        if ($LASTEXITCODE -ne 0) {
            & pipx upgrade $pkg
            if ($LASTEXITCODE -ne 0) { Write-Warning "pipx failed for: $pkg" }
        }
    }
}

Write-Section "Install Scoop"
Install-Scoop

Write-Section "Install Git"
Install-Git

Write-Section "Update Scoop"
Refresh-Path
if (-not (Get-Command scoop -ErrorAction SilentlyContinue)) {
    throw "scoop is not available on PATH. Re-run this script in a fresh shell."
}
if (Get-Command git -ErrorAction SilentlyContinue) {
    & scoop update
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "scoop update failed with exit code $LASTEXITCODE; continuing with the existing buckets."
    }
} else {
    Write-Warning "git not available on PATH; skipping 'scoop update'."
}

Write-Section "Ensure dotfiles repository"
$RepoUrl = 'https://github.com/ptquang2000/.dotfiles.git'
$DotfilesTarget = Join-Path $env:USERPROFILE '.dotfiles'

if (Test-InDotfilesRepo -Path $ScriptRoot) {
    Write-Host "Running from inside the dotfiles repo: $ScriptRoot"
    Sync-Submodules -RepoRoot $ScriptRoot
} else {
    if ((Test-Path -LiteralPath (Join-Path $DotfilesTarget '.git')) -or (Test-InDotfilesRepo -Path $DotfilesTarget)) {
        Write-Host "Existing dotfiles clone found at: $DotfilesTarget (skipping clone)"
        Sync-Submodules -RepoRoot $DotfilesTarget
    } else {
        if (Test-Path -LiteralPath $DotfilesTarget) {
            throw "Target path exists but is not a dotfiles clone: $DotfilesTarget"
        }
        Write-Host "Cloning $RepoUrl -> $DotfilesTarget"
        & git clone --recurse-submodules $RepoUrl $DotfilesTarget
        if ($LASTEXITCODE -ne 0) { throw "git clone failed with exit code $LASTEXITCODE." }
    }

    $clonedSetup = Join-Path $DotfilesTarget 'setup.ps1'
    if (-not (Test-Path -LiteralPath $clonedSetup)) {
        throw "Cloned setup.ps1 not found at: $clonedSetup"
    }
    Write-Host "Re-invoking cloned setup.ps1 at: $clonedSetup"
    & $clonedSetup
    return
}

Write-Section "Link dotfiles"
$OcSource = Join-Path $ScriptRoot 'opencode'
$OcTarget = Join-Path $env:USERPROFILE '.config\opencode'
if ((Test-Path -LiteralPath $OcTarget) -and -not (Test-IsJunction -Path $OcTarget) -and (Test-Path -LiteralPath (Join-Path $OcTarget 'service.json'))) {
    Move-Item -LiteralPath (Join-Path $OcTarget 'service.json') -Destination (Join-Path $OcSource 'service.json') -Force
}

$documents = [Environment]::GetFolderPath('MyDocuments')
$scoop_persist = Join-Path $env:USERPROFILE 'scoop\persist'
$junctions = @(
    @{ Source = Join-Path $ScriptRoot 'opencode'; Target = $OcTarget }
    @{ Source = Join-Path $ScriptRoot 'nvim-init';  Target = Join-Path $env:LOCALAPPDATA 'nvim'	}
    @{ Source = Join-Path $ScriptRoot 'psmux';      Target = Join-Path $env:USERPROFILE  '.config\psmux'	}

    @{ Source = Join-Path $ScriptRoot 'powershell'; Target = Join-Path $documents 'Powershell' }

    @{ Source = Join-Path $ScriptRoot 'mpv';        Target = Join-Path $scoop_persist 'mpv\portable_config'	}
    @{ Source = Join-Path $ScriptRoot 'sioyek';     Target = Join-Path $scoop_persist 'sioyek' }
)
foreach ($j in $junctions) {
    New-DotfilesJunction -Source $j.Source -Target $j.Target
}

Write-Section "Link agent skills"
& (Join-Path $ScriptRoot 'skills\link.ps1')

Write-Section "Import scoop packages"
$ScoopJson = Join-Path $ScriptRoot 'packages\scoop.json'
if (-not (Test-Path -LiteralPath $ScoopJson)) {
    throw "scoop.json not found next to this script at: $ScoopJson"
}
Refresh-Path
if (-not (Get-Command scoop -ErrorAction SilentlyContinue)) {
    throw "scoop is not available on PATH. Re-run this script in a fresh shell."
}
Write-Host "Importing packages from: $ScoopJson"
scoop import $ScoopJson
if ($LASTEXITCODE -ne 0) {
    throw "scoop import failed with exit code $LASTEXITCODE."
}

Write-Section "Import winget packages"
$WingetJson = Join-Path $ScriptRoot 'packages\winget.json'
if (-not (Test-Path -LiteralPath $WingetJson)) {
    throw "winget.json not found next to this script at: $WingetJson"
}
Refresh-Path
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    throw "winget is not available on PATH. Re-run this script in a fresh shell."
}
$VsConfig = Join-Path $ScriptRoot 'packages\.vsconfig'
if (-not (Test-Path -LiteralPath $VsConfig)) {
    throw ".vsconfig not found in packages at: $VsConfig"
}
$WingetData = Get-Content -LiteralPath $WingetJson -Raw | ConvertFrom-Json
foreach ($source in $WingetData.Sources) {
    foreach ($pkg in $source.Packages) {
        if ($pkg.PackageIdentifier -eq 'Microsoft.VisualStudio.2022.Community') {
            $pkg | Add-Member -NotePropertyName InitialOverrideArguments -NotePropertyValue "--passive --wait --config `"$VsConfig`"" -Force
        }
    }
}
$WingetImport = Join-Path $env:TEMP 'dotfiles-winget-import.json'
$WingetJsonText = $WingetData | ConvertTo-Json -Depth 10
[IO.File]::WriteAllText($WingetImport, $WingetJsonText, (New-Object Text.UTF8Encoding($false)))

Write-Host "Importing packages from: $WingetJson"
winget import -i $WingetImport --accept-package-agreements --accept-source-agreements --disable-interactivity
if ($LASTEXITCODE -ne 0) {
    throw "winget import failed with exit code $LASTEXITCODE."
}

Write-Section "Install language tool packages"
Refresh-Path
Install-CargoCrates
Install-NpmPackages
Install-PipPackages

'prefs_user.config', 'keys_user.config' | ForEach-Object { New-Item -ItemType HardLink -Force -Path (Join-Path (scoop prefix sioyek) $_) -Value (Join-Path $ScriptRoot "sioyek\$_") | Out-Null }

Write-Section "Configure git credential helper for GitHub"
Refresh-Path
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    Write-Warning "gh not found on PATH; skipping 'gh auth setup-git'."
} else {
    $ghLoggedIn = $false
    try {
        & gh auth status *> $null
        $ghLoggedIn = ($LASTEXITCODE -eq 0)
    } catch {
        $ghLoggedIn = $false
    }
    if (-not $ghLoggedIn) {
        Write-Warning "gh is not logged in; skipping 'gh auth setup-git'. Run 'gh auth login' first."
    } else {
        & gh auth setup-git
        if ($LASTEXITCODE -ne 0) { throw "gh auth setup-git failed with exit code $LASTEXITCODE." }
        Write-Host "Configured git to authenticate github.com via the GitHub CLI."
    }
}

Write-Section "Disable Game DVR (ms-gamingoverlay pop-up fix)"
$gamingKeys = @(
    @{ Key = 'HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR'; Value = 'AppCaptureEnabled' }
    @{ Key = 'HKCU\System\GameConfigStore';                            Value = 'GameDVR_Enabled' }
)
foreach ($entry in $gamingKeys) {
    & reg.exe add $entry.Key /v $entry.Value /t REG_DWORD /d 0 /f | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to set $($entry.Value)=0 at $($entry.Key) with exit code $LASTEXITCODE."
    }
}
Write-Host "Disabled Game DVR to stop the 'ms-gamingoverlay' error message."

Write-Section "Set hardware clock to UTC (dual-boot fix)"
$regKey = 'HKLM\SYSTEM\CurrentControlSet\Control\TimeZoneInformation'
if (Test-IsAdmin) {
    & reg.exe add "$regKey" /v RealTimeIsUniversal /t REG_QWORD /d 1 /f | Out-Null
    $rtcExit = $LASTEXITCODE
} else {
    Write-Host "Requesting elevation to set RealTimeIsUniversal (HKLM)..."
    $p = Start-Process -FilePath 'reg.exe' -ArgumentList 'add', $regKey, '/v', 'RealTimeIsUniversal', '/t', 'REG_QWORD', '/d', '1', '/f' -Verb RunAs -Wait -PassThru
    $p.WaitForExit()
    $rtcExit = $p.ExitCode
}
if ($rtcExit -ne 0) {
    throw "Failed to set RealTimeIsUniversal with exit code $rtcExit."
}
Write-Host "Set RealTimeIsUniversal = 1 (Windows now treats the RTC as UTC)."

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
