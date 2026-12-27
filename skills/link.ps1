<#
.SYNOPSIS
  link.ps1 -- link each skill folder beside this script (or in -From) into the
  skill folders the agent tools read. The Windows twin of link.sh.

    ~\.claude\skills\<name>   Claude Code (opencode reads it too)
    ~\.agents\skills\<name>   Codex (opencode reads it too)

    .\link.ps1                link into both
    .\link.ps1 DIR...         link into DIR... only
    .\link.ps1 -From SRC      link the skills of another repo

  A link is a junction: it needs no administrator rights or Developer Mode. A
  junction of the same name that points elsewhere is replaced. A real folder of
  the same name is left alone with a warning. A dead junction into this folder
  (a skill that was removed) is deleted.
#>
param([string[]]$Dest, [string]$From = $PSScriptRoot)

$ErrorActionPreference = 'Stop'
$here = (Resolve-Path -LiteralPath $From).ProviderPath.TrimEnd('\')
if (-not $Dest) {
    $Dest = @((Join-Path $HOME '.claude\skills'), (Join-Path $HOME '.agents\skills'))
}

function Get-LinkTarget([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if (-not $item -or -not $item.LinkType) { return $null }
    return ([string]($item.Target | Select-Object -First 1)).TrimEnd('\')
}

foreach ($d in $Dest) {
    New-Item -ItemType Directory -Path $d -Force | Out-Null
    foreach ($src in Get-ChildItem -LiteralPath $here -Directory) {
        if (-not (Test-Path -LiteralPath (Join-Path $src.FullName 'SKILL.md'))) { continue }
        $to = Join-Path $d $src.Name
        $target = Get-LinkTarget $to
        if ($target) {
            if ($target -ieq $src.FullName) { continue }
            & cmd /c rmdir "$to" | Out-Null
        } elseif (Test-Path -LiteralPath $to) {
            Write-Warning "$to is not a link; left alone"
            continue
        }
        New-Item -ItemType Junction -Path $to -Value $src.FullName | Out-Null
        Write-Host "[*] linked $to -> $($src.FullName)"
    }
    foreach ($item in Get-ChildItem -LiteralPath $d -Force -ErrorAction SilentlyContinue) {
        $target = Get-LinkTarget $item.FullName
        if (-not $target -or -not $target.StartsWith($here, [StringComparison]::OrdinalIgnoreCase)) { continue }
        if (Test-Path -LiteralPath $target) { continue }
        & cmd /c rmdir "$($item.FullName)" | Out-Null
        Write-Host "[*] removed dead link $($item.FullName)"
    }
}
