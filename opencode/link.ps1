<#
.SYNOPSIS
  link.ps1 -- make ~\.config\opencode (or DIR) a real folder that links only the
  tracked files beside this script. The Windows twin of link.sh.

    .\link.ps1 [DIR]

  If DIR is a junction to this whole folder, it becomes a real folder, and each file
  that git does not track moves into it. A real file, or a link to a file that exists
  elsewhere, is left alone. A symbolic link to a file needs Developer Mode or
  administrator rights. With neither, this prints a warning and makes no link.
#>
param([string]$Dest = (Join-Path $HOME '.config\opencode'))

$ErrorActionPreference = 'Stop'
# The top-level names with a tracked file, without these scripts.
$names = @(git -C $PSScriptRoot ls-files | ForEach-Object { ($_ -split '/')[0] } | Sort-Object -Unique | Where-Object { $_ -notlike 'link.*' })
if ($LASTEXITCODE -or -not $names) { throw "git lists no file in $PSScriptRoot" }

function Get-LinkTarget([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if ($item -and $item.LinkType) { ([string]($item.Target | Select-Object -First 1)).TrimEnd('\') }
}

$old = Get-LinkTarget $Dest
if ($old) {
    if ($old -ine $PSScriptRoot -and (Test-Path -LiteralPath $old)) {
        Write-Warning "$Dest links to $old; left alone"
        return
    }
    (Get-Item -LiteralPath $Dest -Force).Delete()   # the junction only, not what it points at
    New-Item -ItemType Directory -Path $Dest -Force | Out-Null
    foreach ($item in Get-ChildItem -LiteralPath $PSScriptRoot -Force) {
        if ($item.Name -like 'link.*' -or $names -contains $item.Name) { continue }
        Move-Item -LiteralPath $item.FullName -Destination (Join-Path $Dest $item.Name)
        Write-Host "[*] moved $($item.Name) to $Dest"
    }
}

New-Item -ItemType Directory -Path $Dest -Force | Out-Null
foreach ($name in $names) {
    $src = Join-Path $PSScriptRoot $name
    if (-not (Test-Path -LiteralPath $src)) { continue }
    $to = Join-Path $Dest $name
    $target = Get-LinkTarget $to
    if ($target -ieq $src) { continue }
    if ($target -and -not (Test-Path -LiteralPath $target)) {
        (Get-Item -LiteralPath $to -Force).Delete()
    } elseif (Test-Path -LiteralPath $to) {
        Write-Warning "$to is not a link to this folder; left alone"
        continue
    }
    try {
        $type = if (Test-Path -LiteralPath $src -PathType Container) { 'Junction' } else { 'SymbolicLink' }
        New-Item -ItemType $type -Path $to -Value $src | Out-Null
        Write-Host "[*] linked $to -> $src"
    } catch {
        Write-Warning "no link $to (turn on Developer Mode, then run this again): $_"
    }
}

# A link to a file that is no longer here goes.
foreach ($item in Get-ChildItem -LiteralPath $Dest -Force) {
    $target = Get-LinkTarget $item.FullName
    if ($target -and $target -like "$PSScriptRoot\*" -and -not (Test-Path -LiteralPath $target)) { $item.Delete() }
}
