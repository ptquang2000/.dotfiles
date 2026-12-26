#!/usr/bin/env pwsh
# statusline.ps1 -- Windows counterpart of statusline.sh.
#
# Claude Code pipes the session JSON on stdin; the same "Model effort | used/total"
# line goes back on stdout. ConvertFrom-Json stands in for jq, so this needs
# nothing beyond pwsh.
#
# To use it, point settings.json at this file instead:
#   "statusLine": { "type": "command",
#                   "command": "pwsh -NoProfile -Command \"& (Join-Path ([Environment]::GetFolderPath('UserProfile')) '.claude/statusline.ps1')\"" }

#Requires -Version 7.0

$ErrorActionPreference = 'SilentlyContinue'

# Shorten a model ID to a human-readable name, e.g.
#   claude-opus-5              -> Opus 5
#   claude-opus-5[1m]          -> Opus 5 [1m]
#   claude-sonnet-4-6          -> Sonnet 4.6
#   claude-haiku-4-5-20251001  -> Haiku 4.5
#   claude-3-5-sonnet-20241022 -> Sonnet 3.5
function Format-ModelName {
    param([string]$Id)

    if (-not $Id) { return '' }

    # A trailing [..] is a variant tag (context window, etc.); keep it verbatim.
    $suffix = ''
    if ($Id -match '^(.*?)\[(.+)\]$') {
        $Id = $Matches[1]
        $suffix = " [$($Matches[2])]"
    }

    $trimmed = $Id -replace '^claude-', '' -replace '-\d{8}$', ''
    $parts = @($trimmed -split '-' | Where-Object { $_ })

    # Version digits may lead (claude-3-5-sonnet) or trail (claude-sonnet-4-6).
    $words = @($parts | Where-Object { $_ -notmatch '^\d+$' })
    $nums  = @($parts | Where-Object { $_ -match '^\d+$' })

    $name = ($words | ForEach-Object {
        $_.Substring(0, 1).ToUpper() + $_.Substring(1)
    }) -join ' '

    $version = switch ($nums.Count) {
        0       { '' }
        1       { $nums[0] }
        default { "$($nums[0]).$($nums[1])" }
    }

    return (($name, $version | Where-Object { $_ }) -join ' ') + $suffix
}

$raw = [Console]::In.ReadToEnd()
if (-not $raw) { return }

$input_ = $raw | ConvertFrom-Json
if (-not $input_) { return }

$modelShort = Format-ModelName $input_.model.id

# Context: used_k/total_k
$ctxPart = ''
$totalInput = $input_.context_window.total_input_tokens
$windowSize = $input_.context_window.context_window_size
if ($totalInput -and $windowSize) {
    $ctxPart = '{0:N1}k/{1:N0}k' -f ($totalInput / 1000), ($windowSize / 1000)
    # Auto-compaction starts ~33k under the compact window: the env var, else the
    # settings autoCompactWindow, else the 400K default.
    $win = $env:CLAUDE_CODE_AUTO_COMPACT_WINDOW
    if (-not $win) {
        $settings = Join-Path ([Environment]::GetFolderPath('UserProfile')) '.claude/settings.json'
        try { $win = (Get-Content -Raw -LiteralPath $settings | ConvertFrom-Json).autoCompactWindow } catch { }
    }
    $k = 400
    if ("$win" -match '^\s*([0-9.]+)\s*([kKmM]?)\s*$') {
        $n = [double]$Matches[1]
        $k = switch ($Matches[2].ToLower()) { 'm' { $n * 1000 } 'k' { $n } default { $n / 1000 } }
        if ($k -lt 100) { $k = 400 }
    }
    if ($k -gt $windowSize / 1000) { $k = $windowSize / 1000 }
    $ctxPart += ' · compact {0:N0}k' -f ($k - 33)
}

# Assemble
# The effort level is absent when the model has none.
$out = ($modelShort, $input_.effort.level | Where-Object { $_ }) -join ' '
if ($ctxPart) { $out = if ($out) { "$out | $ctxPart" } else { $ctxPart } }

Write-Output $out
