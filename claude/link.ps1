<#
.SYNOPSIS
  link.ps1 -- link the files beside this script into ~\.claude, or into DIR.
  The Windows twin of link.sh.

    .\link.ps1                link all of them into ~\.claude
    .\link.ps1 DIR            link all of them into DIR

  settings.json is the same file on each OS: its status line runs in Git Bash
  and needs jq (packages\scoop.json has it).

  A symbolic link to a file needs Developer Mode or administrator rights. With
  neither, this prints a warning and makes no link. A dead link is replaced. A
  real file, or a link to a file that exists elsewhere, is left alone.
#>
param([string]$Dest = (Join-Path $HOME '.claude'))

$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Path $Dest -Force | Out-Null
foreach ($name in 'CLAUDE.md', 'settings.json', 'statusline.sh', 'statusline.ps1', 'stops.py') {
    $src = Join-Path $PSScriptRoot $name
    $to = Join-Path $Dest $name
    $item = Get-Item -LiteralPath $to -Force -ErrorAction SilentlyContinue
    if ($item) {
        $target = if ($item.LinkType -eq 'SymbolicLink') { [string]($item.Target | Select-Object -First 1) }
        if ($target -ieq $src) { continue }
        if (-not $target -or (Test-Path -LiteralPath $target)) {
            Write-Warning "$to is not a link to this folder; left alone"
            continue
        }
        Remove-Item -LiteralPath $to -Force
    }
    try {
        New-Item -ItemType SymbolicLink -Path $to -Value $src | Out-Null
        Write-Host "[*] linked $to -> $src"
    } catch {
        Write-Warning "no link $to (turn on Developer Mode, then run this again): $_"
    }
}
